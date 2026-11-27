INSERT INTO app_user (
    given_name,
    surname,
    email,
    affiliation,
    country,
    phone_number
)
VALUES
    ('Arman', 'Armanov', 'arman.armanov@example.com',
     'KBTU', 'Kazakhstan', '+77771234501'),

    ('Amina', 'Aminova', 'amina.aminova@example.com',
     'Nazarbayev University', 'Kazakhstan', '+77771234502'),

    ('Dana', 'Kim', 'dana.kim@example.com',
     'Seoul National University', 'South Korea', '+82101234503'),

    ('Timur', 'Sultanov', 'timur.sultanov@example.com',
     'KBTU', 'Kazakhstan', '+77771234504'),

    ('Madina', 'Omarova', 'madina.omarova@example.com',
     'Astana IT University', 'Kazakhstan', '+77771234505'),

    ('Nurlan', 'Bekov', 'nurlan.bekov@example.com',
     'University of Tokyo', 'Japan', '+8131234506'),

    ('Alina', 'Petrova', 'alina.petrova@example.com',
     'MIT', 'USA', '+16171234507'),

    ('Dias', 'Karimov', 'dias.karimov@example.com',
     'KBTU', 'Kazakhstan', '+77771234508'),

    ('Aigerim', 'Zhaksylyk', 'aigerim.zhaksylyk@example.com',
     'Nazarbayev University', 'Kazakhstan', '+77771234509'),

    ('Rustem', 'Nazarov', 'rustem.nazarov@example.com',
     'Stanford University', 'USA', '+16501234510');

INSERT INTO author (author_id, orcid)
VALUES
    (1, '0000-0002-1825-0097'),
    (2, '0000-0001-5109-3700'),
    (4, NULL),
    (5, '0000-0003-2468-1357'),
    (7, '0000-0002-9876-5432'),
    (9, NULL);

INSERT INTO reviewer (reviewer_id, years_experience)
VALUES
    (1, 5),
    (3, 4),
    (4, 3),
    (6, 8),
    (7, 6),
    (8, 2),
    (10, 0);

INSERT INTO author_research_area (author_id, area_label)
VALUES
    (1, 'Databases'),
    (1, 'Machine Learning'),
    (2, 'Artificial Intelligence'),
    (2, 'Natural Language Processing'),
    (4, 'Software Engineering'),
    (4, 'Distributed Systems'),
    (5, 'Cybersecurity'),
    (7, 'Machine Learning'),
    (7, 'Data Science'),
    (9, 'Computer Vision'),
    (9, 'Artificial Intelligence');

INSERT INTO reviewer_expertise (reviewer_id, area_label)
VALUES
    (1, 'Databases'),
    (1, 'Machine Learning'),
    (3, 'Databases'),
    (3, 'Machine Learning'),
    (4, 'Software Engineering'),
    (4, 'Databases'),
    (6, 'Computer Networks'),
    (6, 'Distributed Systems'),
    (7, 'Artificial Intelligence'),
    (7, 'Data Science'),
    (8, 'Cybersecurity'),
    (10, 'Computer Vision');

INSERT INTO conference (
    name,
    acronym,
    description,
    city,
    country,
    start_date,
    end_date,
    submission_deadline,
    review_deadline
)
VALUES
    (
        'Astana Conference on AI and Data Systems',
        'ACAIDS27',
        'Research on AI, machine learning and databases',
        'Astana',
        'Kazakhstan',
        '2027-05-20',
        '2027-05-22',
        '2027-02-01',
        '2027-04-15'
    ),
    (
        'Berlin International Conference on Computer Science',
        'BICCS27',
        'Research on computer science and distributed systems',
        'Berlin',
        'Germany',
        '2027-08-12',
        '2027-08-14',
        '2027-04-20',
        '2027-06-30'
    ),
    (
        'Astana Conference on Emerging Technologies',
        'ACET27',
        'Research on emerging technologies and innovation',
        'Astana',
        'Kazakhstan',
        '2027-11-10',
        '2027-11-11',
        '2027-07-01',
        '2027-09-15'
    );


INSERT INTO conference_host (conference_id, host_name)
VALUES
    (1, 'Kazakh-British Technical University'),
    (1, 'Nazarbayev University'),

    (2, 'Technical University of Berlin'),
    (2, 'Humboldt University of Berlin'),

    (3, 'Astana IT University');


INSERT INTO conference_reviewer (
    conference_id,
    reviewer_id
)
VALUES
    (1, 1),
    (1, 3),
    (1, 4),
    (1, 7),
    (1, 8),

    (2, 3),
    (2, 6),
    (2, 7),
    (2, 10),

    (3, 1),
    (3, 6),
    (3, 10);



INSERT INTO track (
    conference_id,
    name,
    description,
    research_area,
    coordinator_id
)
VALUES
    (
        1,
        'Artificial Intelligence',
        'Research on artificial intelligence and intelligent systems',
        'Artificial Intelligence',
        1
    ),
    (
        1,
        'Database Systems',
        'Research on databases and data management',
        'Databases',
        3
    ),
    (
        1,
        'Cybersecurity',
        'Research on information security and privacy',
        'Cybersecurity',
        8
    ),

    (
        2,
        'Distributed Systems',
        'Research on distributed computing and cloud systems',
        'Distributed Systems',
        6
    ),
    (
        2,
        'Machine Learning',
        'Research on machine learning algorithms and applications',
        'Machine Learning',
        7
    ),

    (
        3,
        'Emerging Technologies',
        'Research on new and emerging technologies',
        'Artificial Intelligence',
        10
    );


INSERT INTO conference_session (
    conference_id,
    title,
    session_date,
    start_time,
    end_time,
    room_label,
    chair_id
)
VALUES
    (
        1,
        'AI Research Presentations',
        '2027-05-20',
        '09:00',
        '11:00',
        'A101',
        3
    ),
    (
        1,
        'Database Research Session',
        '2027-05-21',
        '13:00',
        '15:00',
        'B202',
        1
    ),
    (
        1,
        'Emerging Applications Session',
        '2027-05-22',
        '10:00',
        '12:00',
        'C303',
        7
    ),

    (
        2,
        'Distributed Systems Research',
        '2027-08-12',
        '09:00',
        '11:00',
        'D101',
        6
    ),
    (
        2,
        'Machine Learning Applications',
        '2027-08-13',
        '14:00',
        '16:00',
        'D202',
        7
    );


INSERT INTO paper (
    track_id,
    title,
    abstract,
    submission_date,
    status,
    session_id
)
VALUES
    (
        1,
        'Interpretable Machine Learning for Healthcare',
        'This paper studies machine learning models for healthcare decision support.',
        '2027-01-15',
        'accepted',
        1
    ),
    (
        2,
        'Adaptive Indexing for Analytical Databases',
        'An investigation of adaptive indexing methods for database query optimization.',
        '2027-01-12',
        'accepted',
        2
    ),
    (
        4,
        'Fault-Tolerant Distributed Storage',
        'This research explores fault tolerance in distributed storage systems.',
        '2027-04-10',
        'accepted',
        4
    ),
    (
        5,
        'Efficient Training of Neural Networks',
        'We investigate efficient machine learning techniques for neural network training.',
        '2027-04-11',
        'accepted',
        5
    ),
    (
        1,
        'Responsible AI Decision Support',
        'This paper investigates fairness and transparency in artificial intelligence.',
        '2027-01-16',
        'accepted',
        NULL
    ),
    (
        5,
        'Benchmarking Deep Learning Optimizers',
        'A comparative evaluation of optimization algorithms for deep learning.',
        '2027-04-12',
        'rejected',
        NULL
    ),
    (
        2,
        'Query Planning with Learned Cost Models',
        'This paper evaluates learned cost estimation methods for database queries.',
        '2027-01-19',
        'rejected',
        NULL
    ),
    (
        1,
        'Privacy-Aware Machine Learning Pipelines',
        'We propose privacy-preserving machine learning methods for sensitive data.',
        '2027-01-20',
        'under review',
        NULL
    ),
    (
        4,
        'Scalable Event Stream Processing',
        'An architecture for processing large-scale distributed event streams.',
        '2027-04-13',
        'submitted',
        NULL
    ),
    (
        2,
        'Graph Query Processing Techniques',
        'An investigation of graph query processing and database performance.',
        '2027-01-18',
        'withdrawn',
        NULL
    ),
    (
        5,
        'Multimodal Learning for Scientific Data',
        'This study explores multimodal learning approaches for scientific datasets.',
        '2027-04-15',
        'withdrawn',
        NULL
    ),
    (
        4,
        'Energy-Efficient Cloud Scheduling',
        'We investigate energy-efficient resource scheduling in cloud computing.',
        '2027-04-18',
        'under review',
        NULL
    );


INSERT INTO paper_author (
    paper_id,
    author_id,
    author_position,
    is_corresponding
)
VALUES
    (1, 7, 1, TRUE),
    (1, 5, 2, FALSE),

    (2, 1, 1, TRUE),
    (2, 9, 2, FALSE),

    (3, 4, 1, TRUE),
    (3, 5, 2, FALSE),

    (4, 7, 1, TRUE),
    (4, 2, 2, FALSE),

    (5, 9, 1, TRUE),
    (5, 1, 2, FALSE),

    (6, 7, 1, TRUE),
    (6, 9, 2, FALSE),

    (7, 4, 1, TRUE),
    (7, 2, 2, FALSE),

    (8, 5, 1, TRUE),
    (8, 1, 2, FALSE),

    (9, 4, 1, TRUE),
    (9, 9, 2, FALSE),

    (10, 2, 1, TRUE),
    (10, 5, 2, FALSE),

    (11, 2, 1, TRUE),
    (11, 7, 2, FALSE),

    (12, 9, 1, TRUE),
    (12, 4, 2, FALSE);


INSERT INTO paper_keyword (paper_id, keyword)
VALUES
    (1, 'Machine Learning'),
    (1, 'Healthcare'),

    (2, 'Databases'),
    (2, 'Query Optimization'),

    (3, 'Distributed Systems'),
    (3, 'Fault Tolerance'),

    (4, 'Neural Networks'),
    (4, 'Machine Learning'),

    (5, 'Responsible AI'),
    (5, 'Explainable AI'),

    (6, 'Deep Learning'),
    (6, 'Optimization'),

    (7, 'Query Planning'),
    (7, 'Databases'),

    (8, 'Privacy'),
    (8, 'Machine Learning'),

    (9, 'Stream Processing'),
    (9, 'Distributed Systems'),

    (10, 'Graph Databases'),
    (10, 'Query Processing'),

    (11, 'Multimodal Learning'),
    (11, 'Scientific Data'),

    (12, 'Cloud Computing'),
    (12, 'Energy Efficiency');


INSERT INTO paper_version (
    paper_id,
    version_no,
    file_location,
    uploaded_at,
    change_note
)
VALUES
    (1, 1, '/papers/1/v1.pdf',
     '2027-01-15 09:00:00', NULL),
    (1, 2, '/papers/1/v2.pdf',
     '2027-01-22 14:30:00', 'Improved methodology'),

    (2, 1, '/papers/2/v1.pdf',
     '2027-01-12 10:15:00', NULL),
    (2, 2, '/papers/2/v2.pdf',
     '2027-01-20 16:00:00', 'Updated experiments'),

    (3, 1, '/papers/3/v1.pdf',
     '2027-04-10 11:00:00', NULL),

    (4, 1, '/papers/4/v1.pdf',
     '2027-04-11 12:30:00', NULL),

    (5, 1, '/papers/5/v1.pdf',
     '2027-01-16 09:45:00', NULL),
    (5, 2, '/papers/5/v2.pdf',
     '2027-01-25 15:20:00', 'Added fairness analysis'),

    (6, 1, '/papers/6/v1.pdf',
     '2027-04-12 13:00:00', NULL),

    (7, 1, '/papers/7/v1.pdf',
     '2027-01-19 10:00:00', NULL),

    (8, 1, '/papers/8/v1.pdf',
     '2027-01-20 11:30:00', NULL),
    (8, 2, '/papers/8/v2.pdf',
     '2027-01-27 17:00:00', 'Revised privacy evaluation'),

    (9, 1, '/papers/9/v1.pdf',
     '2027-04-13 09:00:00', NULL),

    (10, 1, '/papers/10/v1.pdf',
     '2027-01-18 14:00:00', NULL),

    (11, 1, '/papers/11/v1.pdf',
     '2027-04-15 10:00:00', NULL),

    (12, 1, '/papers/12/v1.pdf',
     '2027-04-18 13:30:00', NULL);


INSERT INTO review (
    paper_id,
    reviewer_id,
    overall_score,
    recommendation,
    comments_for_authors,
    confidential_comments,
    review_submission_date
)
VALUES
    (1, 1, 4, 'accept',
     'Clear methodology and useful results.',
     NULL, '2027-03-10'),

    (1, 3, 5, 'accept',
     'Excellent contribution to machine learning.',
     'Strong candidate for presentation.',
     '2027-03-11'),

    (2, 4, 4, 'accept',
     'Good evaluation of indexing techniques.',
     NULL, '2027-03-12'),

    (2, 8, 3, 'accept',
     'Interesting approach with practical applications.',
     NULL, '2027-03-13'),

    (3, 6, 5, 'accept',
     'Excellent fault tolerance analysis.',
     NULL, '2027-05-15'),

    (3, 3, 4, 'accept',
     'Well structured and technically sound.',
     NULL, '2027-05-16'),

    (4, 6, 4, 'accept',
     'Good experimental methodology.',
     NULL, '2027-05-17'),

    (4, 3, 5, 'accept',
     'Strong contribution to neural network training.',
     NULL, '2027-05-18'),

    (5, 7, 4, 'accept',
     'Important discussion of AI fairness.',
     NULL, '2027-03-14'),

    (6, 3, 2, 'reject',
     'Insufficient experimental evidence.',
     'Major methodological concerns.',
     '2027-05-19'),

    (7, 1, 2, 'reject',
     'The evaluation requires significant improvement.',
     NULL, '2027-03-15'),

    (8, 4, 3, 'reject',
     'More experiments are needed.',
     NULL, '2027-03-16'),

    (10, 8, 2, 'reject',
     'Limited contribution to graph query processing.',
     NULL, '2027-03-17'),

    (11, 6, 3, 'reject',
     'The proposed approach needs further validation.',
     NULL, '2027-05-20'),

    (12, 6, 3, 'accept',
     'Promising approach to energy-efficient scheduling.',
     NULL, '2027-05-21');
