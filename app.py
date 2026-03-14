from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
import os
from routes import app_routes
from models import db, Job
from utils import fit_tfidf_vectorizer

# Initialize the Flask app
app = Flask(__name__)
app.secret_key = 'Job_Portal@526'


# Configuration for MySQL
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@127.0.0.1:3306/job_app2'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = True

# Initialize the database and migration
db.init_app(app)
migrate = Migrate(app, db)

# Set file upload folder
UPLOAD_FOLDER = os.path.join(os.getcwd(), 'uploads')
app.config['UPLOAD_FOLDER'] = 'uploads'

# Register routes
app.register_blueprint(app_routes)

# Ensure TF-IDF vectorizer is fitted on job descriptions when the app starts
with app.app_context():
    db.create_all()
    
    # Fit TF-IDF vectorizer on existing job data
    jobs = Job.query.all()
    if jobs:
        fit_tfidf_vectorizer(jobs)

    # Create the uploads folder if it doesn't exist
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)

# Run the app
if __name__ == '__main__':
    app.run(debug=True)
