import os
from fastapi import HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.exc import IntegrityError
from fastapi import FastAPI
from sqlalchemy import create_engine, text
from database import engine
from datetime import date, datetime, time
from typing import Literal
from pydantic import BaseModel, Field, model_validator, field_validator

app = FastAPI(title="Conference Management API")

app_engine = (
    engine
    if os.getenv("DATABASE_URL")
    else create_engine(
        engine.url.set(database="conference_management_test"),
        pool_pre_ping=True
    )
)

class UserCreate(BaseModel):
    given_name: str = Field(min_length=1, max_length=100)
    surname: str = Field(min_length=1, max_length=100)
    email: EmailStr
    affiliation: str = Field(min_length=1, max_length=100)
    country: str = Field(min_length=1, max_length=100)
    phone_number: str = Field(min_length=1, max_length=100)

class AuthorCreate(BaseModel):
    orcid: str | None = Field(default=None, max_length=19)
    research_areas: list[str] = Field(min_length=1)

class ReviewerCreate(BaseModel):
    years_experience: int = Field(ge=0)
    expertise_areas: list[str] = Field(min_length=1)

class UserWithRolesCreate(UserCreate):
    author: AuthorCreate | None = None
    reviewer: ReviewerCreate | None = None

    @model_validator(mode="after")
    def validate_roles(self):
        if self.author is None and self.reviewer is None:
            raise ValueError(
                "A user must be an Author, Reviewer or Both"
            )
        return self

class PaperAuthorCreate(BaseModel):
    author_id: int = Field(gt=0)
    author_position: int = Field(gt=0)
    is_corresponding: bool

class PaperVersionCreate(BaseModel):
    version_no: int = Field(gt=0)
    file_location: str = Field(min_length=1)
    uploaded_at: datetime
    change_note: str | None = None

class PaperCreate(BaseModel):
    track_id: int = Field(gt=0)
    title: str = Field(min_length=1, max_length=200)
    abstract: str = Field(min_length=1)
    submission_date: date

    status: Literal[
        "submitted",
        "under review",
        "accepted",
        "rejected",
        "withdrawn"
    ]

    session_id: int | None = Field(default=None, gt=0)

    authors: list[PaperAuthorCreate] = Field(min_length=1)
    keywords: list[str] = Field(min_length=1)
    versions: list[PaperVersionCreate] = Field(min_length=1)

    @field_validator("keywords")
    @classmethod
    def validate_keywords(cls, value):
        keywords = [keyword.strip() for keyword in value]

        if any(not keyword for keyword in keywords):
            raise ValueError("Keywords cannot be empty")

        if len({keyword.casefold() for keyword in keywords}) != len(keywords):
            raise ValueError("Keywords must be unique")

        return keywords

    @model_validator(mode="after")
    def validate_paper(self):
        if not self.title.strip() or not self.abstract.strip():
            raise ValueError("Title and abstract cannot be blank")

        author_ids = [a.author_id for a in self.authors]
        positions = [a.author_position for a in self.authors]
        version_numbers = [v.version_no for v in self.versions]

        if len(set(author_ids)) != len(author_ids):
            raise ValueError("Author IDs must be unique")

        if len(set(positions)) != len(positions):
            raise ValueError("Author positions must be unique")

        corresponding_count = sum(
            a.is_corresponding for a in self.authors
        )

        if corresponding_count != 1:
            raise ValueError("Exactly one corresponding author is required")

        if len(set(version_numbers)) != len(version_numbers):
            raise ValueError("Version numbers must be unique")

        if any(not v.file_location.strip() for v in self.versions):
            raise ValueError("File locations cannot be blank")

        if self.session_id is not None and self.status != "accepted":
            raise ValueError("Only accepted papers can have a session")

        return self
    
class ReviewCreate(BaseModel):
    paper_id: int = Field(gt=0)
    reviewer_id: int = Field(gt=0)
    overall_score: int = Field(ge=1, le=5)

    recommendation: Literal["accept", "reject"]

    comments_for_authors: str = Field(min_length=1)
    confidential_comments: str | None = None
    review_submission_date: date

    @field_validator("comments_for_authors")
    @classmethod
    def validate_comments(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Comments cannot be empty")

        return value

class SessionCreate(BaseModel):
    conference_id: int = Field(gt=0)
    title: str = Field(min_length=1, max_length=100)
    session_date: date
    start_time: time
    end_time: time
    room_label: str = Field(min_length=1, max_length=50)
    chair_id: int = Field(gt=0)

    @field_validator("title", "room_label")
    @classmethod
    def validate_text(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Value cannot be empty")

        return value

    @model_validator(mode="after")
    def validate_times(self):
        if self.end_time <= self.start_time:
            raise ValueError(
                "End time must be later than start time"
            )

        return self

def validate_review_assignment(conn, paper_id, reviewer_id):
    conference_id = conn.execute(
        text("""
            SELECT t.conference_id
            FROM paper p
            JOIN track t ON p.track_id = t.track_id
            WHERE p.paper_id = :paper_id
        """),
        {"paper_id": paper_id}
    ).scalar_one_or_none()

    if conference_id is None:
        raise HTTPException(
            status_code=404,
            detail="Paper not found"
        )

    reviewer = conn.execute(
        text("""
            SELECT reviewer_id
            FROM reviewer
            WHERE reviewer_id = :reviewer_id
        """),
        {"reviewer_id": reviewer_id}
    ).scalar_one_or_none()

    if reviewer is None:
        raise HTTPException(
            status_code=404,
            detail="Reviewer not found"
        )

    is_author = conn.execute(
        text("""
            SELECT 1
            FROM paper_author
            WHERE paper_id = :paper_id
              AND author_id = :reviewer_id
        """),
        {
            "paper_id": paper_id,
            "reviewer_id": reviewer_id
        }
    ).scalar_one_or_none()

    if is_author is not None:
        raise HTTPException(
            status_code=409,
            detail="A reviewer cannot review their own paper"
        )

    in_pool = conn.execute(
        text("""
            SELECT 1
            FROM conference_reviewer
            WHERE conference_id = :conference_id
              AND reviewer_id = :reviewer_id
        """),
        {
            "conference_id": conference_id,
            "reviewer_id": reviewer_id
        }
    ).scalar_one_or_none()

    if in_pool is None:
        raise HTTPException(
            status_code=400,
            detail="Reviewer is not in the conference reviewer pool"
        )

def validate_session(conn, session):
    conference = conn.execute(
        text("""
            SELECT conference_id
            FROM conference
            WHERE conference_id = :conference_id
        """),
        {"conference_id": session.conference_id}
    ).scalar_one_or_none()

    if conference is None:
        raise HTTPException(
            status_code=404,
            detail="Conference not found"
        )

    chair_in_pool = conn.execute(
        text("""
            SELECT 1
            FROM conference_reviewer
            WHERE conference_id = :conference_id
              AND reviewer_id = :chair_id
        """),
        {
            "conference_id": session.conference_id,
            "chair_id": session.chair_id
        }
    ).scalar_one_or_none()

    if chair_in_pool is None:
        raise HTTPException(
            status_code=400,
            detail="Chair must belong to the conference reviewer pool"
        )

@app.get("/")
def home():
    return {"message:" "Conference Management API is running"}

@app.get("/users")
def get_users():
    with app_engine.connect() as conn:
        result = conn.execute(
            text("""
                SELECT *
                FROM app_user
                ORDER BY user_id
            """)
        ).mappings().all()

        return [dict(row) for row in result]

@app.post("/users", status_code=201)
def create_user(user: UserWithRolesCreate):
    insert_user_query = text("""
        INSERT INTO app_user (
            given_name, surname, email,
            affiliation, country, phone_number
        )
        VALUES (
            :given_name, :surname, :email,
            :affiliation, :country, :phone_number
        )
        RETURNING user_id
    """)

    try:
        with app_engine.begin() as conn:
            user_data = user.model_dump(
                exclude={"author", "reviewer"}
            )

            user_id = conn.execute(
                insert_user_query,
                user_data
            ).scalar_one()

            if user.author is not None:
                conn.execute(
                    text("""
                        INSERT INTO author (author_id, orcid)
                        VALUES (:user_id, :orcid)
                    """),
                    {
                        "user_id": user_id,
                        "orcid": user.author.orcid
                    }
                )

                for area in user.author.research_areas:
                    conn.execute(
                        text("""
                            INSERT INTO author_research_area
                                (author_id, area_label)
                            VALUES (:user_id, :area)
                        """),
                        {
                            "user_id": user_id,
                            "area": area
                        }
                    )

            if user.reviewer is not None:
                conn.execute(
                    text("""
                        INSERT INTO reviewer
                            (reviewer_id, years_experience)
                        VALUES (:user_id, :years)
                    """),
                    {
                        "user_id": user_id,
                        "years": user.reviewer.years_experience
                    }
                )

                for area in user.reviewer.expertise_areas:
                    conn.execute(
                        text("""
                            INSERT INTO reviewer_expertise
                                (reviewer_id, area_label)
                            VALUES (:user_id, :area)
                        """),
                        {
                            "user_id": user_id,
                            "area": area
                        }
                    )

        return {
            "message": "User and profiles created successfully",
            "user_id": user_id
        }

    except IntegrityError as exc:
        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise HTTPException(
                status_code=409,
                detail="Duplicate email or profile entry"
            )

        raise HTTPException(
            status_code=400,
            detail="Database constraint violation"
        )

@app.get("/users/{user_id}")
def get_user(user_id: int):
    params = {"user_id": user_id}

    with app_engine.connect() as conn:
        user = conn.execute(
            text("""
                SELECT *
                FROM app_user
                WHERE user_id = :user_id
            """),
            params
        ).mappings().one_or_none()

        if user is None:
            raise HTTPException(
                status_code=404,
                detail="User not found"
            )

        author = conn.execute(
            text("""
                SELECT orcid
                FROM author
                WHERE author_id = :user_id
            """),
            params
        ).mappings().one_or_none()

        reviewer = conn.execute(
            text("""
                SELECT years_experience
                FROM reviewer
                WHERE reviewer_id = :user_id
            """),
            params
        ).mappings().one_or_none()

        result = dict(user)

        if author is not None:
            areas = conn.execute(
                text("""
                    SELECT area_label
                    FROM author_research_area
                    WHERE author_id = :user_id
                    ORDER BY area_label
                """),
                params
            ).scalars().all()

            result["author"] = {
                "orcid": author["orcid"],
                "research_areas": areas
            }
        else:
            result["author"] = None

        if reviewer is not None:
            areas = conn.execute(
                text("""
                    SELECT area_label
                    FROM reviewer_expertise
                    WHERE reviewer_id = :user_id
                    ORDER BY area_label
                """),
                params
            ).scalars().all()

            result["reviewer"] = {
                "years_experience": reviewer["years_experience"],
                "expertise_areas": areas
            }
        else:
            result["reviewer"] = None

        return result

@app.put("/users/{user_id}")
def update_user(user_id: int, user: UserWithRolesCreate):
    params = user.model_dump(
        exclude={"author", "reviewer"}
    )
    params["user_id"] = user_id

    try:
        with app_engine.begin() as conn:
            updated = conn.execute(
                text("""
                    UPDATE app_user
                    SET given_name = :given_name,
                        surname = :surname,
                        email = :email,
                        affiliation = :affiliation,
                        country = :country,
                        phone_number = :phone_number
                    WHERE user_id = :user_id
                    RETURNING user_id
                """),
                params
            ).scalar_one_or_none()

            if updated is None:
                raise HTTPException(
                    status_code=404,
                    detail="User not found"
                )

            role_params = {"user_id": user_id}

            if user.author is not None:
                conn.execute(
                    text("""
                        INSERT INTO author (author_id, orcid)
                        VALUES (:user_id, :orcid)
                        ON CONFLICT (author_id)
                        DO UPDATE SET orcid = EXCLUDED.orcid
                    """),
                    {
                        "user_id": user_id,
                        "orcid": user.author.orcid
                    }
                )

                conn.execute(
                    text("""
                        DELETE FROM author_research_area
                        WHERE author_id = :user_id
                    """),
                    role_params
                )

                for area in user.author.research_areas:
                    conn.execute(
                        text("""
                            INSERT INTO author_research_area
                                (author_id, area_label)
                            VALUES (:user_id, :area)
                        """),
                        {"user_id": user_id, "area": area}
                    )
            else:
                conn.execute(
                    text("""
                        DELETE FROM author_research_area
                        WHERE author_id = :user_id
                    """),
                    role_params
                )
                conn.execute(
                    text("""
                        DELETE FROM author
                        WHERE author_id = :user_id
                    """),
                    role_params
                )

            if user.reviewer is not None:
                conn.execute(
                    text("""
                        INSERT INTO reviewer
                            (reviewer_id, years_experience)
                        VALUES (:user_id, :years)
                        ON CONFLICT (reviewer_id)
                        DO UPDATE SET
                            years_experience = EXCLUDED.years_experience
                    """),
                    {
                        "user_id": user_id,
                        "years": user.reviewer.years_experience
                    }
                )

                conn.execute(
                    text("""
                        DELETE FROM reviewer_expertise
                        WHERE reviewer_id = :user_id
                    """),
                    role_params
                )

                for area in user.reviewer.expertise_areas:
                    conn.execute(
                        text("""
                            INSERT INTO reviewer_expertise
                                (reviewer_id, area_label)
                            VALUES (:user_id, :area)
                        """),
                        {"user_id": user_id, "area": area}
                    )
            else:
                conn.execute(
                    text("""
                        DELETE FROM reviewer_expertise
                        WHERE reviewer_id = :user_id
                    """),
                    role_params
                )
                conn.execute(
                    text("""
                        DELETE FROM reviewer
                        WHERE reviewer_id = :user_id
                    """),
                    role_params
                )

        return {
            "message": "User and profiles updated successfully",
            "user_id": user_id
        }

    except IntegrityError as exc:
        code = getattr(exc.orig, "sqlstate", None)

        if code == "23505":
            raise HTTPException(
                status_code=409,
                detail="Duplicate email or profile label"
            )

        if code == "23503":
            raise HTTPException(
                status_code=409,
                detail="Cannot remove a role that is referenced by other records"
            )

        raise HTTPException(
            status_code=400,
            detail="Database constraint violation"
        )

@app.delete("/users/{user_id}")
def delete_user(user_id: int):
    params = {"user_id": user_id}

    try:
        with app_engine.begin() as conn:
            existing = conn.execute(
                text("""
                    SELECT user_id
                    FROM app_user
                    WHERE user_id = :user_id
                    FOR UPDATE
                """),
                params
            ).scalar_one_or_none()

            if existing is None:
                raise HTTPException(
                    status_code=404,
                    detail="User not found"
                )

            conn.execute(
                text("""
                    DELETE FROM author_research_area
                    WHERE author_id = :user_id
                """),
                params
            )

            conn.execute(
                text("""
                    DELETE FROM reviewer_expertise
                    WHERE reviewer_id = :user_id
                """),
                params
            )

            conn.execute(
                text("""
                    DELETE FROM author
                    WHERE author_id = :user_id
                """),
                params
            )

            conn.execute(
                text("""
                    DELETE FROM reviewer
                    WHERE reviewer_id = :user_id
                """),
                params
            )

            conn.execute(
                text("""
                    DELETE FROM app_user
                    WHERE user_id = :user_id
                """),
                params
            )

        return {
            "message": "User deleted successfully",
            "user_id": user_id
        }

    except IntegrityError as exc:
        if getattr(exc.orig, "sqlstate", None) == "23503":
            raise HTTPException(
                status_code=409,
                detail="Cannot delete user because related records exist"
            )

        raise HTTPException(
            status_code=400,
            detail="Database constraint violation"
        )

@app.get("/papers")
def get_papers():
    select_query = text("""
        SELECT
            p.paper_id,
            p.title,
            p.status,
            p.submission_date,
            p.track_id,
            t.name AS track_name,
            c.acronym AS conference,
            p.session_id,
            s.title AS session_title
        FROM paper p
        JOIN track t
            ON p.track_id = t.track_id
        JOIN conference c
            ON t.conference_id = c.conference_id
        LEFT JOIN conference_session s
            ON p.session_id = s.session_id
        ORDER BY p.paper_id
    """)

    with app_engine.connect() as conn:
        result = conn.execute(
            select_query
        ).mappings().all()

        return [dict(row) for row in result]

@app.get("/papers/{paper_id}")
def get_paper(paper_id: int):
    params = {"paper_id": paper_id}

    with app_engine.connect() as conn:
        paper = conn.execute(
            text("""
                SELECT *
                FROM paper
                WHERE paper_id = :paper_id
            """),
            params
        ).mappings().one_or_none()

        if paper is None:
            raise HTTPException(
                status_code=404,
                detail="Paper not found"
            )

        authors = conn.execute(
            text("""
                SELECT
                    pa.author_id,
                    u.given_name,
                    u.surname,
                    u.email,
                    pa.author_position,
                    pa.is_corresponding
                FROM paper_author pa
                JOIN app_user u
                    ON pa.author_id = u.user_id
                WHERE pa.paper_id = :paper_id
                ORDER BY pa.author_position
            """),
            params
        ).mappings().all()

        keywords = conn.execute(
            text("""
                SELECT keyword
                FROM paper_keyword
                WHERE paper_id = :paper_id
                ORDER BY keyword
            """),
            params
        ).scalars().all()

        versions = conn.execute(
            text("""
                SELECT
                    version_no,
                    file_location,
                    uploaded_at,
                    change_note
                FROM paper_version
                WHERE paper_id = :paper_id
                ORDER BY version_no DESC
            """),
            params
        ).mappings().all()

        result = dict(paper)

        result["authors"] = [
            dict(row) for row in authors
        ]

        result["keywords"] = keywords

        result["versions"] = [
            dict(row) for row in versions
        ]

        return result

@app.post("/papers", status_code=201)
def create_paper(paper: PaperCreate):
    insert_paper_query = text("""
        INSERT INTO paper (
            track_id,
            title,
            abstract,
            submission_date,
            status,
            session_id
        )
        VALUES (
            :track_id,
            :title,
            :abstract,
            :submission_date,
            :status,
            :session_id
        )
        RETURNING paper_id
    """)

    try:
        with app_engine.begin() as conn:

            track_conference = conn.execute(
                text("""
                    SELECT conference_id
                    FROM track
                    WHERE track_id = :track_id
                """),
                {"track_id": paper.track_id}
            ).scalar_one_or_none()

            if track_conference is None:
                raise HTTPException(
                    status_code=404,
                    detail="Track not found"
                )

            if paper.session_id is not None:
                session_conference = conn.execute(
                    text("""
                        SELECT conference_id
                        FROM conference_session
                        WHERE session_id = :session_id
                    """),
                    {"session_id": paper.session_id}
                ).scalar_one_or_none()

                if session_conference is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Session not found"
                    )

                if track_conference != session_conference:
                    raise HTTPException(
                        status_code=400,
                        detail="Track and session must belong to the same conference"
                    )

            paper_data = paper.model_dump(
                exclude={"authors", "keywords", "versions"}
            )

            paper_id = conn.execute(
                insert_paper_query,
                paper_data
            ).scalar_one()

            for author in paper.authors:
                conn.execute(
                    text("""
                        INSERT INTO paper_author (
                            paper_id,
                            author_id,
                            author_position,
                            is_corresponding
                        )
                        VALUES (
                            :paper_id,
                            :author_id,
                            :author_position,
                            :is_corresponding
                        )
                    """),
                    {
                        "paper_id": paper_id,
                        **author.model_dump()
                    }
                )

            for keyword in paper.keywords:
                conn.execute(
                    text("""
                        INSERT INTO paper_keyword (
                            paper_id,
                            keyword
                        )
                        VALUES (
                            :paper_id,
                            :keyword
                        )
                    """),
                    {
                        "paper_id": paper_id,
                        "keyword": keyword
                    }
                )

            for version in paper.versions:
                conn.execute(
                    text("""
                        INSERT INTO paper_version (
                            paper_id,
                            version_no,
                            file_location,
                            uploaded_at,
                            change_note
                        )
                        VALUES (
                            :paper_id,
                            :version_no,
                            :file_location,
                            :uploaded_at,
                            :change_note
                        )
                    """),
                    {
                        "paper_id": paper_id,
                        **version.model_dump()
                    }
                )

        return {
            "message": "Paper created successfully",
            "paper_id": paper_id
        }

    except IntegrityError as exc:
        code = getattr(exc.orig, "sqlstate", None)

        if code == "23503":
            raise HTTPException(
                status_code=400,
                detail="Referenced author, track or session does not exist"
            )

        if code == "23505":
            raise HTTPException(
                status_code=409,
                detail="Duplicate paper-related record"
            )

        raise HTTPException(
            status_code=400,
            detail="Database constraint violation"
        )

@app.put("/papers/{paper_id}")
def update_paper(paper_id: int, paper: PaperCreate):
    params = paper.model_dump(
        exclude={"authors", "keywords", "versions"}
    )
    params["paper_id"] = paper_id

    try:
        with app_engine.begin() as conn:
            existing = conn.execute(
                text("""
                    SELECT paper_id
                    FROM paper
                    WHERE paper_id = :paper_id
                    FOR UPDATE
                """),
                {"paper_id": paper_id}
            ).scalar_one_or_none()

            if existing is None:
                raise HTTPException(
                    status_code=404,
                    detail="Paper not found"
                )

            track_conference = conn.execute(
                text("""
                    SELECT conference_id
                    FROM track
                    WHERE track_id = :track_id
                """),
                {"track_id": paper.track_id}
            ).scalar_one_or_none()

            if track_conference is None:
                raise HTTPException(
                    status_code=404,
                    detail="Track not found"
                )

            if paper.session_id is not None:
                session_conference = conn.execute(
                    text("""
                        SELECT conference_id
                        FROM conference_session
                        WHERE session_id = :session_id
                    """),
                    {"session_id": paper.session_id}
                ).scalar_one_or_none()

                if session_conference is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Session not found"
                    )

                if session_conference != track_conference:
                    raise HTTPException(
                        status_code=400,
                        detail="Track and session must belong to the same conference"
                    )

            reviewers = conn.execute(
                text("""
                    SELECT reviewer_id
                    FROM review
                    WHERE paper_id = :paper_id
                """),
                {"paper_id": paper_id}
            ).scalars().all()

            author_ids = {
                author.author_id for author in paper.authors
            }

            if author_ids.intersection(reviewers):
                raise HTTPException(
                    status_code=409,
                    detail="A reviewer cannot become an author of a paper they reviewed"
                )

            conn.execute(
                text("""
                    UPDATE paper
                    SET
                        track_id = :track_id,
                        title = :title,
                        abstract = :abstract,
                        submission_date = :submission_date,
                        status = :status,
                        session_id = :session_id
                    WHERE paper_id = :paper_id
                """),
                params
            )

            conn.execute(
                text("""
                    DELETE FROM paper_author
                    WHERE paper_id = :paper_id
                """),
                {"paper_id": paper_id}
            )

            for author in paper.authors:
                conn.execute(
                    text("""
                        INSERT INTO paper_author (
                            paper_id,
                            author_id,
                            author_position,
                            is_corresponding
                        )
                        VALUES (
                            :paper_id,
                            :author_id,
                            :author_position,
                            :is_corresponding
                        )
                    """),
                    {
                        "paper_id": paper_id,
                        **author.model_dump()
                    }
                )

            conn.execute(
                text("""
                    DELETE FROM paper_keyword
                    WHERE paper_id = :paper_id
                """),
                {"paper_id": paper_id}
            )

            for keyword in paper.keywords:
                conn.execute(
                    text("""
                        INSERT INTO paper_keyword (
                            paper_id,
                            keyword
                        )
                        VALUES (:paper_id, :keyword)
                    """),
                    {
                        "paper_id": paper_id,
                        "keyword": keyword
                    }
                )

            conn.execute(
                text("""
                    DELETE FROM paper_version
                    WHERE paper_id = :paper_id
                """),
                {"paper_id": paper_id}
            )

            for version in paper.versions:
                conn.execute(
                    text("""
                        INSERT INTO paper_version (
                            paper_id,
                            version_no,
                            file_location,
                            uploaded_at,
                            change_note
                        )
                        VALUES (
                            :paper_id,
                            :version_no,
                            :file_location,
                            :uploaded_at,
                            :change_note
                        )
                    """),
                    {
                        "paper_id": paper_id,
                        **version.model_dump()
                    }
                )

        return {
            "message": "Paper updated successfully",
            "paper_id": paper_id
        }

    except IntegrityError as exc:
        code = getattr(exc.orig, "sqlstate", None)

        if code == "23503":
            raise HTTPException(
                status_code=400,
                detail="Referenced record does not exist"
            )

        if code == "23505":
            raise HTTPException(
                status_code=409,
                detail="Duplicate paper-related record"
            )

        raise HTTPException(
            status_code=400,
            detail="Database constraint violation"
        )

@app.delete("/papers/{paper_id}")
def delete_paper(paper_id: int):
    delete_query = text("""
        DELETE FROM paper
        WHERE paper_id = :paper_id
        RETURNING paper_id, title
    """)

    with app_engine.begin() as conn:
        result = conn.execute(
            delete_query,
            {"paper_id": paper_id}
        ).mappings().one_or_none()

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Paper not found"
            )

        deleted_paper = dict(result)

    return {
        "message": "Paper deleted successfully",
        "deleted_paper": deleted_paper
    }

@app.get("/reviews")
def get_reviews():
    select_query = text("""
        SELECT
            r.review_id,
            r.paper_id,
            p.title AS paper_title,
            r.reviewer_id,
            u.given_name || ' ' || u.surname AS reviewer_name,
            r.overall_score,
            r.recommendation,
            r.comments_for_authors,
            r.confidential_comments,
            r.review_submission_date
        FROM review r
        JOIN paper p
            ON r.paper_id = p.paper_id
        JOIN app_user u
            ON r.reviewer_id = u.user_id
        ORDER BY r.review_id
    """)

    with app_engine.connect() as conn:
        result = conn.execute(
            select_query
        ).mappings().all()

        return [dict(row) for row in result]

@app.get("/reviews/{review_id}")
def get_review(review_id: int):
    select_query = text("""
        SELECT *
        FROM review
        WHERE review_id = :review_id
    """)

    with app_engine.connect() as conn:
        result = conn.execute(
            select_query,
            {"review_id": review_id}
        ).mappings().one_or_none()

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Review not found"
            )

        return dict(result)

@app.post("/reviews", status_code=201)
def create_review(review: ReviewCreate):
    insert_query = text("""
        INSERT INTO review (
            paper_id,
            reviewer_id,
            overall_score,
            recommendation,
            comments_for_authors,
            confidential_comments,
            review_submission_date
        )
        VALUES (
            :paper_id,
            :reviewer_id,
            :overall_score,
            :recommendation,
            :comments_for_authors,
            :confidential_comments,
            :review_submission_date
        )
        RETURNING *
    """)

    try:
        with app_engine.begin() as conn:
            validate_review_assignment(
                conn,
                review.paper_id,
                review.reviewer_id
            )

            result = conn.execute(
                insert_query,
                review.model_dump()
            ).mappings().one()

            created_review = dict(result)

        return created_review

    except IntegrityError as exc:
        code = getattr(exc.orig, "sqlstate", None)

        if code == "23505":
            raise HTTPException(
                status_code=409,
                detail="Reviewer has already reviewed this paper"
            )

        if code == "23503":
            raise HTTPException(
                status_code=400,
                detail="Referenced paper or reviewer does not exist"
            )

        raise HTTPException(
            status_code=400,
            detail="Review violates a database constraint"
        )

@app.put("/reviews/{review_id}")
def update_review(review_id: int, review: ReviewCreate):
    update_query = text("""
        UPDATE review
        SET
            paper_id = :paper_id,
            reviewer_id = :reviewer_id,
            overall_score = :overall_score,
            recommendation = :recommendation,
            comments_for_authors = :comments_for_authors,
            confidential_comments = :confidential_comments,
            review_submission_date = :review_submission_date
        WHERE review_id = :review_id
        RETURNING *
    """)

    params = review.model_dump()
    params["review_id"] = review_id

    try:
        with app_engine.begin() as conn:
            existing = conn.execute(
                text("""
                    SELECT review_id
                    FROM review
                    WHERE review_id = :review_id
                    FOR UPDATE
                """),
                {"review_id": review_id}
            ).scalar_one_or_none()

            if existing is None:
                raise HTTPException(
                    status_code=404,
                    detail="Review not found"
                )

            validate_review_assignment(
                conn,
                review.paper_id,
                review.reviewer_id
            )

            result = conn.execute(
                update_query,
                params
            ).mappings().one()

            updated_review = dict(result)

        return updated_review

    except IntegrityError as exc:
        code = getattr(exc.orig, "sqlstate", None)

        if code == "23505":
            raise HTTPException(
                status_code=409,
                detail="Reviewer has already reviewed this paper"
            )

        if code == "23503":
            raise HTTPException(
                status_code=400,
                detail="Referenced paper or reviewer does not exist"
            )

        raise HTTPException(
            status_code=400,
            detail="Review violates a database constraint"
        )

@app.delete("/reviews/{review_id}")
def delete_review(review_id: int):
    delete_query = text("""
        DELETE FROM review
        WHERE review_id = :review_id
        RETURNING review_id
    """)

    with app_engine.begin() as conn:
        result = conn.execute(
            delete_query,
            {"review_id": review_id}
        ).scalar_one_or_none()

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Review not found"
            )

    return {
        "message": "Review deleted successfully",
        "review_id": review_id
    }

@app.get("/sessions")
def get_sessions():
    select_query = text("""
        SELECT
            s.session_id,
            s.conference_id,
            c.acronym,
            s.title,
            s.session_date,
            s.start_time,
            s.end_time,
            s.room_label,
            s.chair_id,
            u.given_name || ' ' || u.surname AS chair_name,
            (
                SELECT COUNT(*)
                FROM paper p
                WHERE p.session_id = s.session_id
            ) AS paper_count
        FROM conference_session s
        JOIN conference c
            ON s.conference_id = c.conference_id
        JOIN app_user u
            ON s.chair_id = u.user_id
        ORDER BY s.session_id
    """)

    with app_engine.connect() as conn:
        result = conn.execute(
            select_query
        ).mappings().all()

        return [dict(row) for row in result]

@app.get("/sessions/{session_id}")
def get_session(session_id: int):
    params = {"session_id": session_id}

    with app_engine.connect() as conn:
        session = conn.execute(
            text("""
                SELECT
                    s.*,
                    c.acronym,
                    u.given_name || ' ' || u.surname AS chair_name
                FROM conference_session s
                JOIN conference c
                    ON s.conference_id = c.conference_id
                JOIN app_user u
                    ON s.chair_id = u.user_id
                WHERE s.session_id = :session_id
            """),
            params
        ).mappings().one_or_none()

        if session is None:
            raise HTTPException(
                status_code=404,
                detail="Session not found"
            )

        papers = conn.execute(
            text("""
                SELECT paper_id, title, status
                FROM paper
                WHERE session_id = :session_id
                ORDER BY paper_id
            """),
            params
        ).mappings().all()

        result = dict(session)
        result["papers"] = [
            dict(row) for row in papers
        ]

        return result

@app.post("/sessions", status_code=201)
def create_session(session: SessionCreate):
    insert_query = text("""
        INSERT INTO conference_session (
            conference_id,
            title,
            session_date,
            start_time,
            end_time,
            room_label,
            chair_id
        )
        VALUES (
            :conference_id,
            :title,
            :session_date,
            :start_time,
            :end_time,
            :room_label,
            :chair_id
        )
        RETURNING *
    """)

    try:
        with app_engine.begin() as conn:
            validate_session(conn, session)

            result = conn.execute(
                insert_query,
                session.model_dump()
            ).mappings().one()

            created_session = dict(result)

        return created_session

    except IntegrityError:
        raise HTTPException(
            status_code=400,
            detail="Session violates a database constraint"
        )

@app.put("/sessions/{session_id}")
def update_session(session_id: int, session: SessionCreate):
    update_query = text("""
        UPDATE conference_session
        SET
            conference_id = :conference_id,
            title = :title,
            session_date = :session_date,
            start_time = :start_time,
            end_time = :end_time,
            room_label = :room_label,
            chair_id = :chair_id
        WHERE session_id = :session_id
        RETURNING *
    """)

    params = session.model_dump()
    params["session_id"] = session_id

    try:
        with app_engine.begin() as conn:
            existing = conn.execute(
                text("""
                    SELECT session_id
                    FROM conference_session
                    WHERE session_id = :session_id
                    FOR UPDATE
                """),
                {"session_id": session_id}
            ).scalar_one_or_none()

            if existing is None:
                raise HTTPException(
                    status_code=404,
                    detail="Session not found"
                )

            validate_session(conn, session)

            invalid_paper = conn.execute(
                text("""
                    SELECT p.paper_id
                    FROM paper p
                    JOIN track t
                        ON p.track_id = t.track_id
                    WHERE p.session_id = :session_id
                      AND (
                          t.conference_id != :conference_id
                          OR p.status != 'accepted'
                      )
                    LIMIT 1
                """),
                {
                    "session_id": session_id,
                    "conference_id": session.conference_id
                }
            ).scalar_one_or_none()

            if invalid_paper is not None:
                raise HTTPException(
                    status_code=409,
                    detail=(
                        "Session update would invalidate "
                        "an assigned paper"
                    )
                )

            result = conn.execute(
                update_query,
                params
            ).mappings().one()

            updated_session = dict(result)

        return updated_session

    except IntegrityError:
        raise HTTPException(
            status_code=400,
            detail="Session violates a database constraint"
        )

@app.delete("/sessions/{session_id}")
def delete_session(session_id: int):
    params = {"session_id": session_id}

    try:
        with app_engine.begin() as conn:
            existing = conn.execute(
                text("""
                    SELECT session_id
                    FROM conference_session
                    WHERE session_id = :session_id
                    FOR UPDATE
                """),
                params
            ).scalar_one_or_none()

            if existing is None:
                raise HTTPException(
                    status_code=404,
                    detail="Session not found"
                )

            paper_count = conn.execute(
                text("""
                    SELECT COUNT(*)
                    FROM paper
                    WHERE session_id = :session_id
                """),
                params
            ).scalar_one()

            if paper_count > 0:
                raise HTTPException(
                    status_code=409,
                    detail="Cannot delete a session with assigned papers"
                )

            conn.execute(
                text("""
                    DELETE FROM conference_session
                    WHERE session_id = :session_id
                """),
                params
            )

        return {
            "message": "Session deleted successfully",
            "session_id": session_id
        }

    except IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Session is still referenced by other records"
        )
