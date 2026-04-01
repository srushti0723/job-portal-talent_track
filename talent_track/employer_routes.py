"""
employer_routes.py
------------------
Handles all Employer pages and actions.

Routes:
  /employer/dashboard          – list all jobs posted by this employer
  /employer/post-job           – form to create a new job listing
  /employer/edit-job/<id>      – edit an existing job
  /employer/delete-job/<id>    – delete a job
  /employer/applicants/<job_id>– view all applicants for a job
  /employer/update-status      – AJAX-style POST to change application status
  /employer/profile            – employer company profile
  /employer/notifications      – employer notifications

APPLICANT SORTING (KEY FEATURE):
  When viewing applicants for a job, the query orders results by:
    1. is_top_candidate DESC  → Top Candidates appear first
    2. score DESC             → highest scores within each group first
  Top Candidates are shown with a gold star badge in the template.
"""

from flask import (Blueprint, render_template, redirect, url_for,
                   flash, request)
from flask_login import login_required, current_user

from models import db, Job, JobApplication, ExamResult, Notification, User

employer_bp = Blueprint("employer", __name__)


# ---------- Helper: only employers can access these pages ----------
def employer_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if current_user.role != "employer":
            flash("Access denied. Employer account required.", "danger")
            return redirect(url_for("auth.home"))
        return f(*args, **kwargs)
    return decorated


# --------------------------------------------------------------------------
# DASHBOARD  –  /employer/dashboard
# --------------------------------------------------------------------------
@employer_bp.route("/dashboard")
@login_required
@employer_required
def dashboard():
    """
    Shows all jobs posted by the logged-in employer.
    Each job card shows application count and approval status.
    """
    jobs = (
        Job.query
        .filter_by(employer_id=current_user.id)
        .order_by(Job.posted_at.desc())
        .all()
    )
    # Build a dict of job_id → applicant_count for quick display
    app_counts = {
        job.id: JobApplication.query.filter_by(job_id=job.id).count()
        for job in jobs
    }
    unread = Notification.query.filter_by(
        user_id=current_user.id, is_read=False).count()

    return render_template(
        "employer/dashboard.html",
        jobs=jobs,
        app_counts=app_counts,
        unread=unread
    )


# --------------------------------------------------------------------------
# POST JOB  –  /employer/post-job
# --------------------------------------------------------------------------
@employer_bp.route("/post-job", methods=["GET", "POST"])
@login_required
@employer_required
def post_job():
    """
    GET:  Show the job posting form.
    POST: Save the new job (pending admin approval).
    """
    if request.method == "POST":
        title       = request.form.get("title", "").strip()
        company     = request.form.get("company", current_user.company_name or "").strip()
        location    = request.form.get("location", "").strip()
        job_type    = request.form.get("job_type", "Full-time")
        salary      = request.form.get("salary", "").strip()
        description = request.form.get("description", "").strip()

        if not title or not description:
            flash("Job title and description are required.", "danger")
            return render_template("employer/post_job.html")

        job = Job(
            employer_id=current_user.id,
            title=title,
            company=company,
            location=location,
            job_type=job_type,
            salary=salary,
            description=description,
            is_approved=False          # admin must approve first
        )
        db.session.add(job)
        db.session.commit()

        flash("Job posted! It will appear after admin approval.", "success")
        return redirect(url_for("employer.dashboard"))

    return render_template("employer/post_job.html")


# --------------------------------------------------------------------------
# EDIT JOB  –  /employer/edit-job/<job_id>
# --------------------------------------------------------------------------
@employer_bp.route("/edit-job/<int:job_id>", methods=["GET", "POST"])
@login_required
@employer_required
def edit_job(job_id):
    """
    Only the employer who posted the job can edit it.
    Editing resets approval (admin must re-approve).
    """
    job = Job.query.get_or_404(job_id)

    if job.employer_id != current_user.id:
        flash("You can only edit your own jobs.", "danger")
        return redirect(url_for("employer.dashboard"))

    if request.method == "POST":
        job.title       = request.form.get("title", job.title).strip()
        job.company     = request.form.get("company", job.company).strip()
        job.location    = request.form.get("location", job.location).strip()
        job.job_type    = request.form.get("job_type", job.job_type)
        job.salary      = request.form.get("salary", job.salary).strip()
        job.description = request.form.get("description", job.description).strip()
        job.is_approved = False        # re-approval needed after edit
        db.session.commit()
        flash("Job updated. Awaiting re-approval from admin.", "success")
        return redirect(url_for("employer.dashboard"))

    return render_template("employer/edit_job.html", job=job)


# --------------------------------------------------------------------------
# DELETE JOB  –  /employer/delete-job/<job_id>
# --------------------------------------------------------------------------
@employer_bp.route("/delete-job/<int:job_id>", methods=["POST"])
@login_required
@employer_required
def delete_job(job_id):
    """
    Delete a job and all its applications.
    Uses POST (not GET) to prevent accidental deletes via URL.
    """
    job = Job.query.get_or_404(job_id)

    if job.employer_id != current_user.id:
        flash("You can only delete your own jobs.", "danger")
        return redirect(url_for("employer.dashboard"))

    # Delete related applications and exam results first (foreign key safety)
    for app in JobApplication.query.filter_by(job_id=job_id).all():
        db.session.delete(app)
    for res in ExamResult.query.filter_by(job_id=job_id).all():
        db.session.delete(res)

    db.session.delete(job)
    db.session.commit()
    flash("Job deleted successfully.", "success")
    return redirect(url_for("employer.dashboard"))


# --------------------------------------------------------------------------
# APPLICANTS  –  /employer/applicants/<job_id>
# --------------------------------------------------------------------------
@employer_bp.route("/applicants/<int:job_id>")
@login_required
@employer_required
def applicants(job_id):
    """
    Lists all applicants for a specific job.

    SORTING LOGIC:
      1. Join JobApplication → ExamResult
      2. Order by ExamResult.is_top_candidate DESC  (True = 1 comes first)
      3. Then by ExamResult.score DESC              (higher scores first)

    This puts all Top Candidates at the top of the list automatically.
    The template shows a gold star next to each Top Candidate.
    """
    job = Job.query.get_or_404(job_id)

    if job.employer_id != current_user.id:
        flash("Access denied.", "danger")
        return redirect(url_for("employer.dashboard"))

    # Join application with exam result for sorting
    applications = (
        db.session.query(JobApplication, ExamResult, User)
        .join(ExamResult,  JobApplication.exam_result_id == ExamResult.id)
        .join(User,        JobApplication.seeker_id == User.id)
        .filter(JobApplication.job_id == job_id)
        .order_by(
            ExamResult.is_top_candidate.desc(),   # Top Candidates first
            ExamResult.score.desc()               # Higher scores first
        )
        .all()
    )

    return render_template(
        "employer/applicants.html",
        job=job,
        applications=applications          # list of (application, result, user) tuples
    )


# --------------------------------------------------------------------------
# UPDATE STATUS  –  /employer/update-status  (POST only)
# --------------------------------------------------------------------------
@employer_bp.route("/update-status", methods=["POST"])
@login_required
@employer_required
def update_status():
    """
    Employer updates application status: Pending → Shortlisted / Rejected.
    Called from the applicants page via a small form.
    Also sends a notification to the seeker.
    """
    application_id = request.form.get("application_id", type=int)
    new_status     = request.form.get("status", "")
    job_id         = request.form.get("job_id", type=int)

    if new_status not in ("Pending", "Shortlisted", "Rejected"):
        flash("Invalid status value.", "danger")
        return redirect(url_for("employer.applicants", job_id=job_id))

    application = JobApplication.query.get_or_404(application_id)
    application.status = new_status
    db.session.commit()

    # Notify the seeker
    seeker = User.query.get(application.seeker_id)
    job    = Job.query.get(job_id)
    note = Notification(
        user_id=application.seeker_id,
        message=(
            f"Your application for '{job.title}' has been "
            f"updated to: {new_status}."
        ),
        link=url_for("seeker.my_applications")
    )
    db.session.add(note)
    db.session.commit()

    flash(f"Status updated to '{new_status}' for {seeker.full_name}.", "success")
    return redirect(url_for("employer.applicants", job_id=job_id))


# --------------------------------------------------------------------------
# COMPANY PROFILE  –  /employer/profile
# --------------------------------------------------------------------------
@employer_bp.route("/profile", methods=["GET", "POST"])
@login_required
@employer_required
def profile():
    """
    Employer can update their company name and description.
    """
    if request.method == "POST":
        current_user.full_name    = request.form.get("full_name", "").strip()
        current_user.company_name = request.form.get("company_name", "").strip()
        current_user.company_desc = request.form.get("company_desc", "").strip()
        current_user.phone        = request.form.get("phone", "").strip()
        db.session.commit()
        flash("Company profile updated.", "success")
        return redirect(url_for("employer.profile"))

    return render_template("employer/profile.html")


# --------------------------------------------------------------------------
# NOTIFICATIONS  –  /employer/notifications
# --------------------------------------------------------------------------
@employer_bp.route("/notifications")
@login_required
@employer_required
def notifications():
    notes = (
        Notification.query
        .filter_by(user_id=current_user.id)
        .order_by(Notification.created_at.desc())
        .all()
    )
    for n in notes:
        n.is_read = True
    db.session.commit()
    return render_template("employer/notifications.html", notifications=notes)
