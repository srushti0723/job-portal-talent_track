# Talent Track – Job Portal Website
**BSc Computer Science Final Year Project**

---

## Tech Stack
| Layer | Technology |
|-------|-----------|
| Backend | Python 3.10+, Flask 3 |
| Database | SQLite (via SQLAlchemy) |
| Auth | Flask-Login |
| Frontend | Bootstrap 5, Bootstrap Icons |

---

## Project Structure

```
talent_track/
├── run.py              ← Entry point. Run this to start the app.
├── app.py              ← App factory. Wires everything together.
├── config.py           ← Settings: database path, secret key, uploads folder.
├── models.py           ← All database tables (SQLAlchemy models).
├── auth_routes.py      ← Register, Login, Logout, Home page.
├── seeker_routes.py    ← Job Seeker: dashboard, exam, result, applications.
├── employer_routes.py  ← Employer: dashboard, post job, view applicants.
├── admin_routes.py     ← Admin: approve jobs, block/unblock users.
├── seed_questions.py   ← Run once to add 20 MCQ questions to the DB.
│
├── templates/
│   ├── base.html                 ← Master template (navbar, footer)
│   ├── home.html                 ← Public job listing + search
│   ├── login.html
│   ├── register.html
│   ├── seeker/
│   │   ├── dashboard.html        ← Browse jobs
│   │   ├── exam.html             ← 20-question MCQ form
│   │   ├── result.html           ← Score + candidate status
│   │   ├── my_applications.html  ← Application history
│   │   ├── profile.html          ← Edit profile + upload resume
│   │   └── notifications.html
│   ├── employer/
│   │   ├── dashboard.html        ← Posted jobs + stats
│   │   ├── post_job.html
│   │   ├── edit_job.html
│   │   ├── applicants.html       ← Top Candidates shown first with gold star
│   │   ├── profile.html
│   │   └── notifications.html
│   └── admin/
│       ├── dashboard.html
│       ├── users.html
│       └── jobs.html
│
└── static/
    ├── css/style.css
    └── uploads/   ← Resume files saved here
```

---

## Setup Instructions (Step by Step)

### Step 1 – Install Python packages
```bash
cd talent_track
pip install -r requirements.txt
```

### Step 2 – Start the app (creates the database automatically)
```bash
python run.py
```
The database file `talent_track.db` is created on first run.  
A default admin account is also created automatically.

### Step 3 – Seed MCQ questions
Open a new terminal (while app is NOT running):
```bash
python seed_questions.py
```
This adds 20 aptitude questions to the `exam_questions` table.

### Step 4 – Open in browser
Visit: http://127.0.0.1:5000

---

## Default Admin Login
| Field | Value |
|-------|-------|
| Email | admin@talenttrack.com |
| Password | admin123 |

---

## MCQ Exam Flow (How it Works)

```
Job Seeker clicks "Apply Now (MCQ Test)"
            |
            v
  /seeker/exam/<job_id>
  Loads 20 questions from DB
            |
     Seeker answers & submits
            |
  Backend scores the answers
            |
  score >= 15?
   YES  → is_top_candidate = True  → "Top Candidate"
   NO   → is_top_candidate = False → "Normal Candidate"
            |
  ExamResult saved to DB
  JobApplication saved to DB
  Notifications sent to seeker + employer
            |
            v
  /seeker/result/<id>   ← shows score + status
```

---

## Employer Dashboard – Sorting Logic

The applicants page queries:
```sql
SELECT applications, results, users
FROM applications
JOIN exam_results ON applications.exam_result_id = exam_results.id
JOIN users ON applications.seeker_id = users.id
WHERE applications.job_id = ?
ORDER BY exam_results.is_top_candidate DESC,
         exam_results.score DESC
```
This automatically puts Top Candidates at the top.  
A gold star icon is shown next to them in the table.
