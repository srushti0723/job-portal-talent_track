"""
seeker_routes.py
----------------
Handles all Job Seeker pages and actions.

Routes:
  /seeker/dashboard          – browse approved jobs
  /seeker/profile            – view & edit seeker profile + upload resume
  /seeker/exam/<job_id>      – take the 20-question MCQ exam
  /seeker/result/<result_id> – see exam score & candidate status
  /seeker/my-applications    – list all jobs the seeker applied to
  /seeker/notifications      – view all notifications

MCQ EXAM FLOW (STEP BY STEP):
  1. Seeker clicks "Apply Now" on any job card
  2. System checks: has this seeker already applied for this job?
     → If YES: redirect to result page (no re-attempts allowed)
     → If NO:  show the 20-question exam
  3. Seeker answers all questions and submits the form
  4. Backend loops through answers, compares with correct_option in DB
  5. Score calculated (out of 20)
  6. If score >= 15 → is_top_candidate = True → candidate_status = 'Top Candidate'
     If score <  15 → is_top_candidate = False → candidate_status = 'Normal Candidate'
  7. ExamResult row saved to DB
  8. JobApplication row saved to DB (linked to ExamResult)
  9. Notification sent to seeker
  10. Employer also gets a notification
  11. Redirect to result page
"""

import os
from flask import (Blueprint, render_template, redirect, url_for,
                   flash, request, current_app)
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename

from models import db, Job, JobApplication, ExamQuestion, ExamResult, Notification

seeker_bp = Blueprint("seeker", __name__)


# ---------- Helper: only seekers can access these pages ----------
def seeker_required(f):
    """Decorator to ensure only job seekers can call a route."""
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if current_user.role != "seeker":
            flash("Access denied. Seeker account required.", "danger")
            return redirect(url_for("auth.home"))
        return f(*args, **kwargs)
    return decorated


# --------------------------------------------------------------------------
# DASHBOARD  –  /seeker/dashboard
# --------------------------------------------------------------------------
@seeker_bp.route("/dashboard")
@login_required
@seeker_required
def dashboard():
    """
    Shows approved job listings to the seeker.
    Also shows unread notification count.
    """
    keyword  = request.args.get("keyword", "").strip()
    location = request.args.get("location", "").strip()
    job_type = request.args.get("job_type", "").strip()

    query = Job.query.filter_by(is_approved=True)

    if keyword:
        query = query.filter(Job.title.ilike(f"%{keyword}%"))
    if location:
        query = query.filter(Job.location.ilike(f"%{location}%"))
    if job_type:
        query = query.filter(Job.job_type == job_type)

    jobs = query.order_by(Job.posted_at.desc()).all()

    # IDs of jobs already applied to (to show "Applied" badge on cards)
    applied_job_ids = {
        app.job_id
        for app in JobApplication.query.filter_by(seeker_id=current_user.id).all()
    }

    unread = Notification.query.filter_by(
        user_id=current_user.id, is_read=False).count()

    return render_template(
        "seeker/dashboard.html",
        jobs=jobs,
        applied_job_ids=applied_job_ids,
        keyword=keyword,
        location=location,
        job_type=job_type,
        unread=unread
    )


# --------------------------------------------------------------------------
# PROFILE  –  /seeker/profile
# --------------------------------------------------------------------------
@seeker_bp.route("/profile", methods=["GET", "POST"])
@login_required
@seeker_required
def profile():
    """
    GET:  Display current profile data pre-filled in form.
    POST: Update name, phone, skills and optionally replace resume file.
    """
    if request.method == "POST":
        current_user.full_name = request.form.get("full_name", "").strip()
        current_user.phone     = request.form.get("phone", "").strip()
        current_user.skills    = request.form.get("skills", "").strip()

        # Handle resume upload
        file = request.files.get("resume")
        if file and file.filename:
            ext = file.filename.rsplit(".", 1)[-1].lower()
            if ext in current_app.config["ALLOWED_EXTENSIONS"]:
                filename = secure_filename(
                    f"resume_{current_user.id}.{ext}"
                )
                upload_path = os.path.join(
                    current_app.config["UPLOAD_FOLDER"], filename
                )
                file.save(upload_path)
                current_user.resume_file = filename
            else:
                flash("Only PDF, DOC, DOCX files are allowed.", "danger")
                return redirect(url_for("seeker.profile"))

        db.session.commit()
        flash("Profile updated successfully!", "success")
        return redirect(url_for("seeker.profile"))

    return render_template("seeker/profile.html")


# --------------------------------------------------------------------------
# EXAM  –  /seeker/exam/<job_id>
# --------------------------------------------------------------------------
@seeker_bp.route("/exam/<int:job_id>", methods=["GET", "POST"])
@login_required
@seeker_required
def exam(job_id):
    """
    GET:  Load the job and 20 MCQ questions from DB, render exam form.
    POST: Calculate score, save ExamResult, save JobApplication.

    RE-TAKE GUARD:
      If the seeker has already submitted an exam for this job,
      skip to the result page (one attempt per job only).
    """
    job = Job.query.get_or_404(job_id)

    # --- Re-take guard ---
    existing_result = ExamResult.query.filter_by(
        seeker_id=current_user.id, job_id=job_id
    ).first()
    if existing_result:
        flash("You have already taken this exam. Showing your previous result.", "info")
        return redirect(url_for("seeker.result", result_id=existing_result.id))

    # Fetch exactly 20 questions (order by id so it's consistent)
    questions = ExamQuestion.query.order_by(ExamQuestion.id).limit(20).all()

    if not questions:
        flash("Exam questions are not set up yet. Please contact admin.", "warning")
        return redirect(url_for("seeker.dashboard"))

    # ---------------------------------------------------------------
    # POST – process submitted answers
    # ---------------------------------------------------------------
    if request.method == "POST":
        score = 0
        total = len(questions)

        for q in questions:
            # The form field name for question 3 is "q_3"
            selected = request.form.get(f"q_{q.id}", "").upper()
            if selected == q.correct_option.upper():
                score += 1

        # Decide candidate status
        is_top = score >= 15
        candidate_status = "Top Candidate" if is_top else "Normal Candidate"

        # Save ExamResult first
        result = ExamResult(
            seeker_id=current_user.id,
            job_id=job_id,
            score=score,
            is_top_candidate=is_top
        )
        db.session.add(result)
        db.session.flush()   # flush to get result.id before commit

        # Save JobApplication linked to this result
        application = JobApplication(
            seeker_id=current_user.id,
            job_id=job_id,
            candidate_status=candidate_status,
            exam_result_id=result.id
        )
        db.session.add(application)

        # Notification for the seeker
        note_seeker = Notification(
            user_id=current_user.id,
            message=(
                f"You applied for '{job.title}'. "
                f"Your score: {score}/20. Status: {candidate_status}."
            ),
            link=url_for("seeker.result", result_id=result.id)
        )
        db.session.add(note_seeker)

        # Notification for the employer
        note_employer = Notification(
            user_id=job.employer_id,
            message=(
                f"{current_user.full_name} applied for your job '{job.title}'. "
                f"Candidate Status: {candidate_status}."
            ),
            link=url_for("employer.applicants", job_id=job_id)
        )
        db.session.add(note_employer)

        db.session.commit()

        flash(f"Exam submitted! Your score: {score}/20 – {candidate_status}", "success")
        return redirect(url_for("seeker.result", result_id=result.id))

    # ---------------------------------------------------------------
    # GET – show the exam form
    # ---------------------------------------------------------------
    return render_template("seeker/exam.html", job=job, questions=questions)


# --------------------------------------------------------------------------
# RESULT  –  /seeker/result/<result_id>
# --------------------------------------------------------------------------
@seeker_bp.route("/result/<int:result_id>")
@login_required
@seeker_required
def result(result_id):
    """
    Shows the exam result: score, pass/fail, candidate status.
    Only the seeker who took the exam can view their own result.
    """
    exam_result = ExamResult.query.get_or_404(result_id)

    # Security: seekers cannot view each other's results
    if exam_result.seeker_id != current_user.id:
        flash("You are not authorised to view this result.", "danger")
        return redirect(url_for("seeker.dashboard"))

    job = Job.query.get(exam_result.job_id)
    return render_template("seeker/result.html", result=exam_result, job=job)


# --------------------------------------------------------------------------
# MY APPLICATIONS  –  /seeker/my-applications
# --------------------------------------------------------------------------
@seeker_bp.route("/my-applications")
@login_required
@seeker_required
def my_applications():
    """
    Lists all jobs the seeker has applied to, with current status.
    Status values: Pending / Shortlisted / Rejected  (set by employer)
    """
    applications = (
        JobApplication.query
        .filter_by(seeker_id=current_user.id)
        .order_by(JobApplication.applied_at.desc())
        .all()
    )
    return render_template("seeker/my_applications.html", applications=applications)


# --------------------------------------------------------------------------
# NOTIFICATIONS  –  /seeker/notifications
# --------------------------------------------------------------------------
@seeker_bp.route("/notifications")
@login_required
@seeker_required
def notifications():
    """
    Shows all notifications for the current seeker, marks them as read.
    """
    notes = (
        Notification.query
        .filter_by(user_id=current_user.id)
        .order_by(Notification.created_at.desc())
        .all()
    )
    # Mark all as read
    for n in notes:
        n.is_read = True
    db.session.commit()

    return render_template("seeker/notifications.html", notifications=notes)
