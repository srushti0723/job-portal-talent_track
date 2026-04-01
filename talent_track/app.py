"""
app.py
------
The application factory.
This file:
  1. Creates the Flask app
  2. Loads config settings
  3. Initialises extensions (db, login_manager)
  4. Registers all route blueprints
  5. Creates database tables on first run
  6. Creates a default admin account if none exists

HOW TO RUN:
  python run.py
"""

import os
from flask import Flask
from flask_login import LoginManager

from config import Config
from models import db, User

# --- Create LoginManager ---
# This manages sessions (who is logged in / logged out)
login_manager = LoginManager()
login_manager.login_view = "auth.login"          # redirect here if not logged in
login_manager.login_message_category = "warning"


def create_app():
    """
    Application factory function.
    Calling create_app() returns a ready-to-use Flask application.
    """
    app = Flask(__name__)
    app.config.from_object(Config)

    # Make sure the uploads folder exists
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # ----------------------------------------------------------------
    # Initialise extensions
    # ----------------------------------------------------------------
    db.init_app(app)
    login_manager.init_app(app)

    # ----------------------------------------------------------------
    # Register blueprints (route groups)
    # Each blueprint is a separate file with related routes.
    # ----------------------------------------------------------------
    from auth_routes   import auth_bp
    from seeker_routes import seeker_bp
    from employer_routes import employer_bp
    from admin_routes  import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(seeker_bp,   url_prefix="/seeker")
    app.register_blueprint(employer_bp, url_prefix="/employer")
    app.register_blueprint(admin_bp,    url_prefix="/admin")

    # ----------------------------------------------------------------
    # Create all database tables (runs only if tables don't exist yet)
    # ----------------------------------------------------------------
    with app.app_context():
        db.create_all()
        _create_default_admin()

    return app


@login_manager.user_loader
def load_user(user_id):
    """
    Flask-Login calls this to reload the user from the session.
    Must return the User object for the given user_id.
    """
    return User.query.get(int(user_id))


def _create_default_admin():
    """
    Creates a default admin account on first run.
    Email: admin@talenttrack.com  |  Password: admin123
    Change this immediately in a real project!
    """
    from models import User
    if not User.query.filter_by(role="admin").first():
        admin = User(
            full_name="Admin",
            email="admin@talenttrack.com",
            role="admin"
        )
        admin.set_password("admin123")
        db.session.add(admin)
        db.session.commit()
        print("Default admin created: admin@talenttrack.com / admin123")
