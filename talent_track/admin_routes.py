"""
admin_routes.py
---------------
Handles the Admin Panel.

Routes:
  /admin/dashboard            – overview stats
  /admin/users                – list all users, block/unblock
  /admin/jobs                 – list all jobs, approve/reject
  /admin/toggle-block/<id>    – block or unblock a user
  /admin/approve-job/<id>     – approve a job post
  /admin/reject-job/<id>      – reject a job post

HOW ADMIN WORKS:
  - Only users with role='admin' can access these routes.
  - Admin can block accounts (user will be denied login).
  - Admin approves job posts before they appear to seekers.
"""

from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user

from models import db, User, Job, JobApplication

admin_bp = Blueprint("admin", __name__)


# ---------- Helper: only admins can access ----------
def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if current_user.role != "admin":
            flash("Admin access required.", "danger")
            return redirect(url_for("auth.home"))
        return f(*args, **kwargs)
    return decorated


# --------------------------------------------------------------------------
# DASHBOARD  –  /admin/dashboard
# --------------------------------------------------------------------------
@admin_bp.route("/dashboard")
@login_required
@admin_required
def dashboard():
    """Shows summary counts for the admin overview card."""
    total_users     = User.query.filter(User.role != "admin").count()
    total_jobs      = Job.query.count()
    pending_jobs    = Job.query.filter_by(is_approved=False).count()
    total_apps      = JobApplication.query.count()
    blocked_users   = User.query.filter_by(is_blocked=True).count()

    return render_template(
        "admin/dashboard.html",
        total_users=total_users,
        total_jobs=total_jobs,
        pending_jobs=pending_jobs,
        total_apps=total_apps,
        blocked_users=blocked_users
    )


# --------------------------------------------------------------------------
# USERS  –  /admin/users
# --------------------------------------------------------------------------
@admin_bp.route("/users")
@login_required
@admin_required
def users():
    """Lists all non-admin users."""
    all_users = (
        User.query
        .filter(User.role != "admin")
        .order_by(User.created_at.desc())
        .all()
    )
    return render_template("admin/users.html", users=all_users)


# --------------------------------------------------------------------------
# TOGGLE BLOCK  –  /admin/toggle-block/<user_id>
# --------------------------------------------------------------------------
@admin_bp.route("/toggle-block/<int:user_id>", methods=["POST"])
@login_required
@admin_required
def toggle_block(user_id):
    """Flips the is_blocked flag on a user account."""
    user = User.query.get_or_404(user_id)
    user.is_blocked = not user.is_blocked
    db.session.commit()
    status = "blocked" if user.is_blocked else "unblocked"
    flash(f"User '{user.full_name}' has been {status}.", "success")
    return redirect(url_for("admin.users"))


# --------------------------------------------------------------------------
# JOBS  –  /admin/jobs
# --------------------------------------------------------------------------
@admin_bp.route("/jobs")
@login_required
@admin_required
def jobs():
    """Lists all job posts with approval status."""
    all_jobs = Job.query.order_by(Job.posted_at.desc()).all()
    return render_template("admin/jobs.html", jobs=all_jobs)


# --------------------------------------------------------------------------
# APPROVE JOB  –  /admin/approve-job/<job_id>
# --------------------------------------------------------------------------
@admin_bp.route("/approve-job/<int:job_id>", methods=["POST"])
@login_required
@admin_required
def approve_job(job_id):
    """Sets is_approved=True so the job appears to seekers."""
    job = Job.query.get_or_404(job_id)
    job.is_approved = True
    db.session.commit()
    flash(f"Job '{job.title}' approved.", "success")
    return redirect(url_for("admin.jobs"))


# --------------------------------------------------------------------------
# REJECT / DELETE JOB  –  /admin/reject-job/<job_id>
# --------------------------------------------------------------------------
@admin_bp.route("/reject-job/<int:job_id>", methods=["POST"])
@login_required
@admin_required
def reject_job(job_id):
    """Deletes a job post that doesn't meet guidelines."""
    job = Job.query.get_or_404(job_id)
    db.session.delete(job)
    db.session.commit()
    flash(f"Job '{job.title}' has been removed.", "warning")
    return redirect(url_for("admin.jobs"))
