import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL, make_url

load_dotenv()

query_url = os.getenv("QUERIES_DATABASE_URL")

if query_url:
    if query_url == os.getenv("DATABASE_URL"):
        raise RuntimeError(
            "Part 2 must not use the main application database"
        )

    db_url = make_url(query_url)

    if db_url.drivername in ("postgres", "postgresql"):
        db_url = db_url.set(
            drivername="postgresql+psycopg"
        )

else:
    db_url = URL.create(
        drivername="postgresql+psycopg",
        username="postgres",
        password=os.environ["DB_PASSWORD"],
        host="localhost",
        port=5432,
        database="conference_management_test"
    )

test_engine = create_engine(
    db_url,
    pool_pre_ping=True,
    connect_args={"connect_timeout": 10}
)

def task_3_1():
    print("\n- TASK 3.1: -")

    email = "arman.armanov@example.com"
    new_phone = "+77773414141"

    select_query = text("""
        SELECT user_id, given_name, surname, email, phone_number
        FROM app_user
        WHERE email = :email
    """)

    update_query = text("""
        UPDATE app_user
        SET phone_number = :new_phone
        WHERE email = :email
    """)

    with test_engine.connect() as conn:
        transaction = conn.begin()

        try:
            before = conn.execute(
                select_query,
                {"email": email}
            ).mappings().one()

            print("\nBefore update:")
            print(dict(before))

            print("\nSQL statement:")
            print(update_query.text.strip())

            result = conn.execute(
                update_query,
                {
                    "new_phone": new_phone,
                    "email": email
                }
            )

            print("\nRows updated:", result.rowcount)

            after = conn.execute(
                select_query,
                {"email": email}
            ).mappings().one()

            print("\nAfter update:")
            print(dict(after))

        finally:
            transaction.rollback()
            print("\nTransaction rolled back.")

    with test_engine.connect() as conn:
        restored = conn.execute(
            select_query,
            {"email": email}
        ).mappings().one()

        print("\nAfter rollback:")
        print(dict(restored))

def task_3_2():
    print("\n- TASK 3.2: -")

    select_query = text("""
        SELECT conference_id, acronym, city, review_deadline
        FROM conference
        ORDER BY conference_id
    """)

    update_query = text("""
        UPDATE conference
        SET review_deadline = review_deadline +
            CASE
                WHEN city = :target_city THEN :astana_days
                ELSE :other_days
            END
    """)

    params = {
        "target_city": "Astana",
        "astana_days": 7,
        "other_days": 3
    }

    with test_engine.connect() as conn:
        transaction = conn.begin()

        try:
            before = conn.execute(
                select_query
            ).mappings().all()

            print("\nBefore update:")
            for row in before:
                print(dict(row))

            print("\nSQL statement:")
            print(update_query.text.strip())
            print("PARAMETERS:", params)

            result = conn.execute(
                update_query,
                params
            )

            print("\nRows updated:", result.rowcount)

            after = conn.execute(
                select_query
            ).mappings().all()

            print("\nAfter update:")
            for row in after:
                print(dict(row))

        finally:
            transaction.rollback()
            print("\nTransaction rolled back.")

    with test_engine.connect() as conn:
        restored = conn.execute(
            select_query
        ).mappings().all()

        print("\nAfter rollback:")
        for row in restored:
            print(dict(row))

def task_4_1():
    print("\n- TASK 4.1: -")

    email = "amina.aminova@example.com"
    status = "withdrawn"

    params = {
        "email": email,
        "status": status
    }

    select_query = text("""
        SELECT p.paper_id, p.title, p.status
        FROM paper p
        JOIN paper_author pa ON p.paper_id = pa.paper_id
        JOIN app_user u ON pa.author_id = u.user_id
        WHERE p.status = :status
          AND pa.is_corresponding = TRUE
          AND u.email = :email
        ORDER BY p.paper_id
    """)

    delete_query = text("""
        DELETE FROM paper p
        WHERE p.status = :status
          AND EXISTS (
              SELECT 1
              FROM paper_author pa
              JOIN app_user u ON pa.author_id = u.user_id
              WHERE pa.paper_id = p.paper_id
                AND pa.is_corresponding = TRUE
                AND u.email = :email
          )
        RETURNING p.paper_id, p.title
    """)

    count_query = text("""
        SELECT
            (SELECT COUNT(*) FROM paper) AS papers,
            (SELECT COUNT(*) FROM paper_author) AS authorships,
            (SELECT COUNT(*) FROM paper_keyword) AS keywords,
            (SELECT COUNT(*) FROM paper_version) AS versions,
            (SELECT COUNT(*) FROM review) AS reviews
    """)

    with test_engine.connect() as conn:
        transaction = conn.begin()

        try:
            before = conn.execute(
                select_query,
                params
            ).mappings().all()

            print("\nBefore delete:")
            for row in before:
                print(dict(row))

            counts_before = conn.execute(
                count_query
            ).mappings().one()

            print("\nTable counts before:")
            print(dict(counts_before))

            print("\nSQL statement:")
            print(delete_query.text.strip())
            print("PARAMETERS:", params)

            result = conn.execute(
                delete_query,
                params
            )

            deleted = result.mappings().all()

            print("\nRows deleted:", len(deleted))
            for row in deleted:
                print(dict(row))

            after = conn.execute(
                select_query,
                params
            ).mappings().all()

            print("\nAfter delete:")
            for row in after:
                print(dict(row))

            counts_after = conn.execute(
                count_query
            ).mappings().one()

            print("\nTable counts after:")
            print(dict(counts_after))

        finally:
            transaction.rollback()
            print("\nTransaction rolled back.")

    with test_engine.connect() as conn:
        restored = conn.execute(
            select_query,
            params
        ).mappings().all()

        print("\nAfter rollback:")
        for row in restored:
            print(dict(row))

def task_4_2():
    print("\n- TASK 4.2: -")

    city = "Astana"

    params = {
        "city": city
    }

    select_query = text("""
        SELECT
            s.session_id,
            s.title,
            c.city,
            COUNT(p.paper_id) AS paper_count
        FROM conference_session s
        JOIN conference c
            ON s.conference_id = c.conference_id
        LEFT JOIN paper p
            ON p.session_id = s.session_id
        GROUP BY s.session_id, s.title, c.city
        ORDER BY s.session_id
    """)

    delete_query = text("""
        DELETE FROM conference_session s
        WHERE EXISTS (
            SELECT 1
            FROM conference c
            WHERE c.conference_id = s.conference_id
              AND c.city = :city
        )
        AND NOT EXISTS (
            SELECT 1
            FROM paper p
            WHERE p.session_id = s.session_id
        )
        RETURNING s.session_id, s.title
    """)

    with test_engine.connect() as conn:
        transaction = conn.begin()

        try:
            before = conn.execute(
                select_query
            ).mappings().all()

            print("\nBefore delete:")
            for row in before:
                print(dict(row))

            print("\nSQL statement:")
            print(delete_query.text.strip())
            print("PARAMETERS:", params)

            result = conn.execute(
                delete_query,
                params
            )

            deleted = result.mappings().all()

            print("\nRows deleted:", len(deleted))
            for row in deleted:
                print(dict(row))

            after = conn.execute(
                select_query
            ).mappings().all()

            print("\nAfter delete:")
            for row in after:
                print(dict(row))

        finally:
            transaction.rollback()
            print("\nTransaction rolled back.")

    with test_engine.connect() as conn:
        restored = conn.execute(
            select_query
        ).mappings().all()

        print("\nAfter rollback:")
        for row in restored:
            print(dict(row))

def task_5_1():
    print("\n- TASK 5.1: -")

    select_query = text("""
        SELECT
            p.paper_id,
            p.title,
            u.given_name || ' ' || u.surname AS corresponding_author,
            u.email,
            t.name AS track_name,
            c.conference_id,
            c.acronym
        FROM paper p
        JOIN paper_author pa
            ON p.paper_id = pa.paper_id
        JOIN app_user u
            ON pa.author_id = u.user_id
        JOIN track t
            ON p.track_id = t.track_id
        JOIN conference c
            ON t.conference_id = c.conference_id
        WHERE p.status = :status
          AND pa.is_corresponding = TRUE
        ORDER BY p.paper_id
    """)

    params = {
        "status": "accepted"
    }

    with test_engine.connect() as conn:
        print("\nSQL statement:")
        print(select_query.text.strip())
        print("PARAMETERS:", params)

        result = conn.execute(
            select_query,
            params
        ).mappings().all()

        print("\nResult:")
        for row in result:
            print(dict(row))

        print("\nTotal rows:", len(result))

def task_5_2():
    print("\n- TASK 5.2: -")

    phrase = "machine learning"

    select_query = text("""
        SELECT paper_id, title
        FROM paper
        WHERE abstract ILIKE :phrase
        ORDER BY paper_id
    """)

    params = {
        "phrase": f"%{phrase}%"
    }

    with test_engine.connect() as conn:
        print("\nSQL statement:")
        print(select_query.text.strip())
        print("PARAMETERS:", params)

        result = conn.execute(
            select_query,
            params
        ).mappings().all()

        print("\nResult:")
        for row in result:
            print(dict(row))

        print("\nTotal rows:", len(result))

def task_5_3():
    print("\n- TASK 5.3: -")

    paper_id = 1

    select_query = text("""
        SELECT
            paper_id,
            version_no,
            file_location,
            uploaded_at
        FROM paper_version
        WHERE paper_id = :paper_id
        ORDER BY version_no DESC
    """)

    params = {
        "paper_id": paper_id
    }

    with test_engine.connect() as conn:
        print("\nSQL statement:")
        print(select_query.text.strip())
        print("PARAMETERS:", params)

        result = conn.execute(
            select_query,
            params
        ).mappings().all()

        print("\nResult:")
        for row in result:
            print(dict(row))

        print("\nTotal rows:", len(result))

def task_5_4():
    print("\n- TASK 5.4: -")

    conference_id = 1
    expertise = "Databases"
    min_years = 3

    select_query = text("""
        SELECT DISTINCT
            r.reviewer_id,
            u.given_name || ' ' || u.surname AS full_name,
            u.email
        FROM reviewer r
        JOIN app_user u
            ON r.reviewer_id = u.user_id
        JOIN conference_reviewer cr
            ON r.reviewer_id = cr.reviewer_id
        JOIN reviewer_expertise re
            ON r.reviewer_id = re.reviewer_id
        WHERE cr.conference_id = :conference_id
          AND re.area_label = :expertise
          AND r.years_experience >= :min_years
        ORDER BY r.reviewer_id
    """)

    params = {
        "conference_id": conference_id,
        "expertise": expertise,
        "min_years": min_years
    }

    with test_engine.connect() as conn:
        print("\nSQL statement:")
        print(select_query.text.strip())
        print("PARAMETERS:", params)

        result = conn.execute(
            select_query,
            params
        ).mappings().all()

        print("\nResult:")
        for row in result:
            print(dict(row))

        print("\nTotal rows:", len(result))

def task_6_1():
    print("\n- TASK 6.1: -")

    select_query = text("""
        SELECT
            t.track_id,
            t.name,
            t.conference_id,
            COUNT(DISTINCT p.paper_id) AS paper_count,
            COUNT(DISTINCT pa.author_id) AS author_count
        FROM track t
        LEFT JOIN paper p
            ON t.track_id = p.track_id
        LEFT JOIN paper_author pa
            ON p.paper_id = pa.paper_id
        GROUP BY t.track_id, t.name, t.conference_id
        ORDER BY t.track_id
    """)

    with test_engine.connect() as conn:
        print("\nSQL statement:")
        print(select_query.text.strip())

        result = conn.execute(
            select_query
        ).mappings().all()

        print("\nResult:")
        for row in result:
            print(dict(row))

        print("\nTotal rows:", len(result))

def task_6_2():
    print("\n- TASK 6.2: -")

    select_query = text("""
        SELECT
            r.reviewer_id,
            u.given_name || ' ' || u.surname AS full_name,
            COUNT(rv.review_id) AS review_count,
            ROUND(AVG(rv.overall_score), 2) AS average_score
        FROM reviewer r
        JOIN app_user u
            ON r.reviewer_id = u.user_id
        LEFT JOIN review rv
            ON r.reviewer_id = rv.reviewer_id
        GROUP BY r.reviewer_id, u.given_name, u.surname
        ORDER BY r.reviewer_id
    """)

    with test_engine.connect() as conn:
        print("\nSQL statement:")
        print(select_query.text.strip())

        result = conn.execute(
            select_query
        ).mappings().all()

        print("\nResult:")
        for row in result:
            print(dict(row))

        print("\nTotal rows:", len(result))

def task_6_3():
    print("\n- TASK 6.3: -")

    select_query = text("""
        SELECT
            c.conference_id,
            c.acronym,
            COUNT(DISTINCT p.paper_id) AS total_papers,
            COUNT(DISTINCT p.paper_id)
                FILTER (WHERE p.status = :status) AS accepted_papers,
            ROUND(AVG(r.overall_score), 2) AS average_review_score
        FROM conference c
        LEFT JOIN track t
            ON c.conference_id = t.conference_id
        LEFT JOIN paper p
            ON t.track_id = p.track_id
        LEFT JOIN review r
            ON p.paper_id = r.paper_id
        GROUP BY c.conference_id, c.acronym
        ORDER BY c.conference_id
    """)

    params = {
        "status": "accepted"
    }

    with test_engine.connect() as conn:
        print("\nSQL statement:")
        print(select_query.text.strip())
        print("PARAMETERS:", params)

        result = conn.execute(
            select_query,
            params
        ).mappings().all()

        print("\nResult:")
        for row in result:
            print(dict(row))

        print("\nTotal rows:", len(result))

def task_6_4():
    print("\n- TASK 6.4: -")

    select_query = text("""
        WITH review_counts AS (
            SELECT
                r.reviewer_id,
                u.given_name || ' ' || u.surname AS full_name,
                COUNT(rv.review_id) AS review_count
            FROM reviewer r
            JOIN app_user u
                ON r.reviewer_id = u.user_id
            LEFT JOIN review rv
                ON r.reviewer_id = rv.reviewer_id
            GROUP BY r.reviewer_id, u.given_name, u.surname
        ),
        overall_average AS (
            SELECT
                AVG(review_count) AS avg_review_count
            FROM review_counts
        )
        SELECT
            rc.reviewer_id,
            rc.full_name,
            rc.review_count,
            ROUND(oa.avg_review_count, 2) AS overall_average
        FROM review_counts rc
        CROSS JOIN overall_average oa
        WHERE rc.review_count > oa.avg_review_count
        ORDER BY rc.review_count DESC, rc.reviewer_id
    """)

    with test_engine.connect() as conn:
        print("\nSQL statement:")
        print(select_query.text.strip())

        result = conn.execute(
            select_query
        ).mappings().all()

        print("\nResult:")
        for row in result:
            print(dict(row))

        print("\nTotal rows:", len(result))


def task_7():
    print("\n- TASK 7: -")

    select_query = text("""
        WITH paper_counts AS (
            SELECT
                c.conference_id,
                c.acronym,
                COUNT(p.paper_id)
                    FILTER (WHERE p.status = :accepted_status)
                    AS accepted_count,
                COUNT(p.paper_id)
                    FILTER (WHERE p.status = :rejected_status)
                    AS rejected_count
            FROM conference c
            LEFT JOIN track t
                ON c.conference_id = t.conference_id
            LEFT JOIN paper p
                ON t.track_id = p.track_id
            GROUP BY c.conference_id, c.acronym
        )
        SELECT
            conference_id,
            acronym,
            accepted_count,
            rejected_count,
            ROUND(
                100.0 * accepted_count /
                NULLIF(accepted_count + rejected_count, 0),
                2
            ) AS acceptance_rate
        FROM paper_counts
        ORDER BY conference_id
    """)

    params = {
        "accepted_status": "accepted",
        "rejected_status": "rejected"
    }

    with test_engine.connect() as conn:
        print("\nSQL statement:")
        print(select_query.text.strip())
        print("PARAMETERS:", params)

        result = conn.execute(
            select_query,
            params
        ).mappings().all()

        print("\nResult:")
        for row in result:
            print(dict(row))

        print("\nTotal rows:", len(result))


def task_8():
    print("\n- TASK 8: -")

    create_view_query = text("""
        CREATE OR REPLACE VIEW accepted_paper_schedule AS
        SELECT
            p.paper_id,
            p.title AS paper_title,
            c.conference_id,
            c.acronym,
            t.name AS track_name,
            s.session_id,
            s.title AS session_title,
            s.session_date,
            s.start_time,
            s.end_time,
            s.room_label,
            chair.given_name || ' ' || chair.surname AS chair_name,
            author_user.given_name || ' ' || author_user.surname
                AS corresponding_author,
            author_user.email AS corresponding_email
        FROM paper p
        JOIN track t
            ON p.track_id = t.track_id
        JOIN conference c
            ON t.conference_id = c.conference_id
        JOIN conference_session s
            ON p.session_id = s.session_id
           AND s.conference_id = c.conference_id
        JOIN app_user chair
            ON s.chair_id = chair.user_id
        JOIN paper_author pa
            ON p.paper_id = pa.paper_id
           AND pa.is_corresponding = TRUE
        JOIN app_user author_user
            ON pa.author_id = author_user.user_id
        WHERE p.status = 'accepted'
    """)

    select_query = text("""
        SELECT *
        FROM accepted_paper_schedule
        ORDER BY
            conference_id,
            session_date,
            start_time,
            session_id,
            paper_id
    """)

    with test_engine.begin() as conn:
        print("\nCREATE VIEW statement:")
        print(create_view_query.text.strip())

        conn.execute(
            create_view_query
        )

        print("\nView created successfully.")

        print("\nSELECT statement:")
        print(select_query.text.strip())

        result = conn.execute(
            select_query
        ).mappings().all()

        print("\nResult:")
        for row in result:
            print(dict(row))

        print("\nTotal rows:", len(result))


if __name__ == "__main__":
    task_3_1()
    task_3_2()
    task_4_1()
    task_4_2()
    task_5_1()
    task_5_2()
    task_5_3()
    task_5_4()
    task_6_1()
    task_6_2()
    task_6_3()
    task_6_4()
    task_7()
    task_8()

    test_engine.dispose()
