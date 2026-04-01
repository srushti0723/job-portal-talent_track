"""
config.py
---------
Stores all configuration settings for the Flask application.
Change SECRET_KEY to something secure before going to production.
SQLALCHEMY_DATABASE_URI tells Flask-SQLAlchemy where to save the SQLite file.
"""

import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    # Secret key is used by Flask to sign session cookies securely.
    SECRET_KEY = "talent_track_secret_2024"

    # SQLite database file will be created in the same folder as config.py
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(BASE_DIR, "talent_track.db")

    # Disables a feature we don't need (saves memory)
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Folder where uploaded resumes will be saved
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")

    # Only allow PDF and Word document uploads
    ALLOWED_EXTENSIONS = {"pdf", "docx", "doc"}
