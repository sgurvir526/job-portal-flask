from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Candidate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    skills = db.Column(db.Text, nullable=True)
    education = db.Column(db.Text, nullable=True)
    experience = db.Column(db.Text, nullable=True)
    total_years_experience = db.Column(db.Integer, nullable=True)
    location = db.Column(db.String(100), nullable=True)
    profile_completeness = db.Column(db.Float, nullable=True, default=0.0)

    def calculate_profile_completeness(self):
        completeness = 0.0
        if self.skills:
            completeness += 20
        if self.education:
            completeness += 20
        if self.experience:
            completeness += 20
        if self.total_years_experience:
            completeness += 20
        if self.location:
            completeness += 20
        self.profile_completeness = completeness
        db.session.commit()

class Recruiter(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)

class Job(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    location = db.Column(db.String(100), nullable=True)
    salary = db.Column(db.Float, nullable=True)
    similarity = db.Column(db.Float, nullable=True)
    recruiter_id = db.Column(db.Integer, db.ForeignKey('recruiter.id'), nullable=False)
    recruiter = db.relationship('Recruiter', backref=db.backref('jobs', lazy=True))

class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    candidate_id = db.Column(db.Integer, db.ForeignKey('candidate.id'), nullable=False)
    job_id = db.Column(db.Integer, db.ForeignKey('job.id'), nullable=False)
    status = db.Column(db.String(50), nullable=False, default='In Process')
    interview_scheduled = db.Column(db.Boolean, default=False)
    feedback = db.Column(db.Text, nullable=True)

    candidate = db.relationship('Candidate', backref=db.backref('applications', lazy=True))
    job = db.relationship('Job', backref=db.backref('applications', lazy=True))
    interviews = db.relationship('Interview', back_populates='application', cascade='all, delete-orphan')

class Interview(db.Model):
    __tablename__ = 'interview'
    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(db.Integer, db.ForeignKey('application.id'))
    interview_date = db.Column(db.String(50))
    interview_time = db.Column(db.String(50))
    interview_location = db.Column(db.String(200))
    status = db.Column(db.String(50), default='Scheduled')
    application = db.relationship('Application', back_populates='interviews')
