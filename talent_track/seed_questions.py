"""
seed_questions.py
-----------------
Run this script ONCE after creating the database to add 20 MCQ questions.

HOW TO RUN:
  python seed_questions.py

It checks if questions already exist before adding, so safe to run multiple times.

QUESTION CATEGORIES:
  - Logical Reasoning (Q1–Q5)
  - Basic Mathematics (Q6–Q10)
  - English / Verbal (Q11–Q15)
  - General Aptitude / Computer Knowledge (Q16–Q20)
"""

from app import create_app
from models import db, ExamQuestion

# 20 questions: (question, option_a, option_b, option_c, option_d, correct_option)
QUESTIONS = [

    # ── LOGICAL REASONING ─────────────────────────────────────────────────
    (
        "If all Roses are Flowers and all Flowers are Plants, "
        "which conclusion is definitely true?",
        "All Plants are Roses",
        "All Roses are Plants",
        "All Plants are Flowers",
        "Some Flowers are Roses",
        "B"
    ),
    (
        "Look at this series: 2, 6, 18, 54, ___. What comes next?",
        "108",
        "162",
        "216",
        "144",
        "B"
    ),
    (
        "A clock shows 3:15. What is the angle between the hour and minute hands?",
        "0 degrees",
        "7.5 degrees",
        "15 degrees",
        "22.5 degrees",
        "B"
    ),
    (
        "Mirror of LEFT is: ?",
        "TFEL",
        "LEFT",
        "LTEF",
        "FLET",
        "A"
    ),
    (
        "Find the next number: 3, 9, 27, 81, ",
        "162",
        "243",
        "200",
        "300",
        "B"
    ),

    # ── BASIC MATHEMATICS ─────────────────────────────────────────────────
    (
        "What is 15% of 240?",
        "30",
        "36",
        "24",
        "42",
        "B"
    ),
    (
        "A train travels 360 km in 4 hours. What is its speed in km/h?",
        "80 km/h",
        "90 km/h",
        "100 km/h",
        "72 km/h",
        "B"
    ),
    (
        "What is the simple interest on Rs. 5000 at 8% per annum for 3 years?",
        "Rs. 1000",
        "Rs. 1200",
        "Rs. 1400",
        "Rs. 1600",
        "B"
    ),
    (
        "If the ratio of boys to girls in a class is 3:2 and there are 30 boys, "
        "how many girls are there?",
        "18",
        "20",
        "22",
        "15",
        "B"
    ),
    (
        "What is the area of a circle with radius 7 cm? (Use π = 22/7)",
        "154 sq cm",
        "144 sq cm",
        "132 sq cm",
        "176 sq cm",
        "A"
    ),

    # ── ENGLISH / VERBAL ABILITY ──────────────────────────────────────────
    (
        "Choose the correct synonym of 'ELOQUENT'.",
        "Silent",
        "Fluent and persuasive",
        "Angry",
        "Confused",
        "B"
    ),
    (
        "Fill in the blank: She ______ to the office every day by bus.",
        "go",
        "goes",
        "going",
        "gone",
        "B"
    ),
    (
        "Which of the following is an antonym of 'BENEVOLENT'?",
        "Kind",
        "Generous",
        "Malevolent",
        "Charitable",
        "C"
    ),
    (
        "Identify the correctly spelled word.",
        "Accomodation",
        "Accommodation",
        "Acomodation",
        "Acommodation",
        "B"
    ),
    (
        "What does the idiom 'bite the bullet' mean?",
        "To eat fast",
        "To endure a painful situation bravely",
        "To fire a gun",
        "To speak harshly",
        "B"
    ),

    # ── GENERAL APTITUDE / COMPUTER KNOWLEDGE ─────────────────────────────
    (
        "What does 'HTTP' stand for?",
        "HyperText Transfer Protocol",
        "High Transfer Text Protocol",
        "HyperText Transport Program",
        "Hybrid Transfer Text Process",
        "A"
    ),
    (
        "Which data structure uses LIFO (Last In, First Out) order?",
        "Queue",
        "Array",
        "Stack",
        "Linked List",
        "C"
    ),
    (
        "What is the output of 2 ** 3 in Python?",
        "6",
        "8",
        "9",
        "5",
        "B"
    ),
    (
        "Which of the following is NOT a primary key property?",
        "Unique",
        "Not Null",
        "Can have duplicates",
        "Identifies each row",
        "C"
    ),
    (
        "In a database, 'SELECT * FROM users WHERE age > 18;' "
        "will return:",
        "Only users aged exactly 18",
        "All users aged 18 or less",
        "All users aged more than 18",
        "All users in the table",
        "C"
    ),
]


def seed():
    app = create_app()
    with app.app_context():
        existing = ExamQuestion.query.count()
        if existing >= 20:
            print(f"Questions already seeded ({existing} found). Skipping.")
            return

        count = 0
        for q_data in QUESTIONS:
            q = ExamQuestion(
                question       = q_data[0],
                option_a       = q_data[1],
                option_b       = q_data[2],
                option_c       = q_data[3],
                option_d       = q_data[4],
                correct_option = q_data[5]
            )
            db.session.add(q)
            count += 1

        db.session.commit()
        print(f"Successfully added {count} MCQ questions to the database.")
        print("You can now run the app: python run.py")


if __name__ == "__main__":
    seed()
