"""
auth_routes.py
--------------
Handles: Register, Login, Logout

Blueprint name: 'auth'
URL prefix: none (routes are at root level, e.g. /login)

HOW IT WORKS:
  - /register  → shows form; on POST saves new user to DB
  - /login     → checks email+password; starts session with Flask-Login
  - /logout    → clears session
  - /          → home page (job listing for everyone)
"""

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from models import db, User, Job

# Create the blueprint
auth_bp = Blueprint("auth", __name__)


# --------------------------------------------------------------------------
# HOME PAGE  –  /
# --------------------------------------------------------------------------
@auth_bp.route("/")
def home():
    """
    Public landing page.
    Shows approved jobs. Supports search by keyword and location.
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
    return render_template("home.html", jobs=jobs, keyword=keyword,
                           location=location, job_type=job_type)


# --------------------------------------------------------------------------
# REGISTER  –  /register
# --------------------------------------------------------------------------
@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """
    GET:  Show the registration form.
    POST: Validate and save the new user.
    """
    if current_user.is_authenticated:
        return redirect(url_for("auth.home"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email     = request.form.get("email", "").strip().lower()
        password  = request.form.get("password", "")
        confirm   = request.form.get("confirm_password", "")
        role      = request.form.get("role", "seeker")   # 'seeker' or 'employer'

        # Basic validation
        if not full_name or not email or not password:
            flash("All fields are required.", "danger")
            return render_template("register.html")

        if password != confirm:
            flash("Passwords do not match.", "danger")
            return render_template("register.html")

        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "danger")
            return render_template("register.html")

        # Create new user
        user = User(full_name=full_name, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        flash("Registration successful! Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html")


# --------------------------------------------------------------------------
# LOGIN  –  /login
# --------------------------------------------------------------------------
@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """
    GET:  Show login form.
    POST: Check email + password; log user in if valid.
    """
    if current_user.is_authenticated:
        return _redirect_after_login(current_user.role)

    if request.method == "POST":
        email    = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if not user or not user.check_password(password):
            flash("Invalid email or password.", "danger")
            return render_template("login.html")

        if user.is_blocked:
            flash("Your account has been blocked. Contact admin.", "danger")
            return render_template("login.html")

        # login_user() starts the session
        login_user(user)
        flash(f"Welcome back, {user.full_name}!", "success")
        return _redirect_after_login(user.role)

    return render_template("login.html")


# --------------------------------------------------------------------------
# LOGOUT  –  /logout
# --------------------------------------------------------------------------
@auth_bp.route("/logout")
@login_required
def logout():
    """Clears the user session."""
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


# --------------------------------------------------------------------------
# Helper
# --------------------------------------------------------------------------
def _redirect_after_login(role):
    """Send the user to the correct dashboard based on their role."""
    if role == "employer":
        return redirect(url_for("employer.dashboard"))
    elif role == "admin":
        return redirect(url_for("admin.dashboard"))
    else:
        return redirect(url_for("seeker.dashboard"))
