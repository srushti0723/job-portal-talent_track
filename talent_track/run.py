"""
run.py
------
Entry point of the application.
Just run:  python run.py
The app will start at http://127.0.0.1:5000
"""

from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
