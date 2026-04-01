"""
models.py
---------
Defines ALL database tables using SQLAlchemy ORM.
Each class = one database table.
Flask-Login uses the User model to track who is logged in.

Tables:
  1. User           – stores all users (seekers, employers, admins)
  2. Job            – job listings posted by employers
  3. JobApplication – when a seeker applies to a job (stores exam result too)
  4. ExamQuestion   – the 20 MCQ questions stored in database
  5. ExamResult     – stores score after a seeker takes the exam
  6. Notification   – small alerts shown in the dashboard
"""

from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

# db is the SQLAlchemy instance – we create it here and import it everywhere
db = SQLAlchemy()


# =============================================================================
# TABLE 1: User
# =============================================================================
class User(UserMixin, db.Model):
    """
    Stores every registered user.
    role can be: 'seeker', 'employer', or 'admin'
    UserMixin gives us: is_authenticated, is_active, get_id() for Flask-Login
    """
    __tablename__ = "users"

    id            = db.Column(db.Integer, primary_key=True)
    full_name     = db.Column(db.String(100), nullable=False)
    email         = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role          = db.Column(db.String(20), nullable=False, default="seeker")
    # seeker-only fields
    phone         = db.Column(db.String(20))
    skills        = db.Column(db.Text)            # comma-separated
    resume_file   = db.Column(db.String(200))     # filename of uploaded resume
    # employer-only fields
    company_name  = db.Column(db.String(150))
    company_desc  = db.Column(db.Text)
    # admin control
    is_blocked    = db.Column(db.Boolean, default=False)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships – let us do user.jobs, user.applications, etc.
    jobs         = db.relationship("Job", backref="employer", lazy=True)
    applications = db.relationship("JobApplication", backref="seeker", lazy=True,
                                   foreign_keys="JobApplication.seeker_id")
    exam_results = db.relationship("ExamResult", backref="seeker", lazy=True)
    notifications= db.relationship("Notification", backref="user", lazy=True)

    def set_password(self, password):
        """Hash and save the password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Return True if the given password matches the stored hash."""
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.email} ({self.role})>"


# =============================================================================
# TABLE 2: Job
# =============================================================================
class Job(db.Model):
    """
    A job listing created by an employer.
    job_type: 'Full-time', 'Part-time', 'Remote', 'Internship'
    is_approved: admin approves before it's visible to seekers
    """
    __tablename__ = "jobs"

    id           = db.Column(db.Integer, primary_key=True)
    employer_id  = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    title        = db.Column(db.String(150), nullable=False)
    company      = db.Column(db.String(150), nullable=False)
    location     = db.Column(db.String(100))
    job_type     = db.Column(db.String(50), default="Full-time")
    description  = db.Column(db.Text, nullable=False)
    salary       = db.Column(db.String(80))
    is_approved  = db.Column(db.Boolean, default=False)
    posted_at    = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationship – let us do job.applications
    applications = db.relationship("JobApplication", backref="job", lazy=True)

    def __repr__(self):
        return f"<Job {self.title} at {self.company}>"


# =============================================================================
# TABLE 3: JobApplication
# =============================================================================
class JobApplication(db.Model):
    """
    Created AFTER a seeker completes the MCQ exam for a specific job.
    candidate_status: 'Top Candidate' or 'Normal Candidate'
    status: 'Pending', 'Shortlisted', 'Rejected'  (set by employer)
    """
    __tablename__ = "applications"

    id               = db.Column(db.Integer, primary_key=True)
    seeker_id        = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    job_id           = db.Column(db.Integer, db.ForeignKey("jobs.id"), nullable=False)
    candidate_status = db.Column(db.String(30), default="Normal Candidate")
    # Employer updates this field
    status           = db.Column(db.String(30), default="Pending")
    applied_at       = db.Column(db.DateTime, default=datetime.utcnow)
    # Link to the exam score
    exam_result_id   = db.Column(db.Integer, db.ForeignKey("exam_results.id"))

    exam_result = db.relationship("ExamResult", backref="application", uselist=False)

    def __repr__(self):
        return f"<Application seeker={self.seeker_id} job={self.job_id}>"


# =============================================================================
# TABLE 4: ExamQuestion
# =============================================================================
class ExamQuestion(db.Model):
    """
    Stores the 20 MCQ questions.
    correct_option stores the letter: 'A', 'B', 'C', or 'D'
    """
    __tablename__ = "exam_questions"

    id             = db.Column(db.Integer, primary_key=True)
    question       = db.Column(db.Text, nullable=False)
    option_a       = db.Column(db.String(300), nullable=False)
    option_b       = db.Column(db.String(300), nullable=False)
    option_c       = db.Column(db.String(300), nullable=False)
    option_d       = db.Column(db.String(300), nullable=False)
    correct_option = db.Column(db.String(1), nullable=False)   # 'A','B','C','D'

    def __repr__(self):
        return f"<ExamQuestion {self.id}: {self.question[:40]}>"


# =============================================================================
# TABLE 5: ExamResult
# =============================================================================
class ExamResult(db.Model):
    """
    Saved after each exam attempt.
    One row per (seeker, job) pair – prevents re-taking the same exam.
    is_top_candidate = True when score >= 15
    """
    __tablename__ = "exam_results"

    id               = db.Column(db.Integer, primary_key=True)
    seeker_id        = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    job_id           = db.Column(db.Integer, db.ForeignKey("jobs.id"), nullable=False)
    score            = db.Column(db.Integer, nullable=False)      # 0–20
    is_top_candidate = db.Column(db.Boolean, default=False)
    taken_at         = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<ExamResult seeker={self.seeker_id} job={self.job_id} score={self.score}>"


# =============================================================================
# TABLE 6: Notification
# =============================================================================
class Notification(db.Model):
    """
    Simple notification system.
    message: human-readable text like 'Your application was shortlisted!'
    is_read: False until the user visits dashboard
    """
    __tablename__ = "notifications"

    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    message    = db.Column(db.String(300), nullable=False)
    link       = db.Column(db.String(200))    # optional URL to redirect on click
    is_read    = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Notification user={self.user_id} read={self.is_read}>"
