import os
from flask import Flask
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from models import db, Candidate, Recruiter, Job, Application, Interview
from werkzeug.utils import secure_filename
from utils import (
    extract_text_from_resume, extract_information_from_resume, allowed_file,
    calculate_similarity_for_jobs, get_top_candidates, fit_tfidf_vectorizer
)
from sqlalchemy.orm import joinedload

app_routes = Blueprint('app_routes', __name__)
app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'uploads')
# Route for the home page
@app_routes.route('/')
def index():
    return render_template('index.html')
# Route for candidate registration (manual and resume parsing options)
@app_routes.route('/register/candidate', methods=['GET', 'POST'])
def register_candidate():
    if request.method == 'POST':
        try:
            name = request.form['name']
            email = request.form['email'].lower()
            password = request.form['password']
            entry_method = request.form['entry_method']
            total_years_experience = request.form.get('total_years_experience', type=int)
            location = request.form.get('location')
            
            if entry_method == 'manual':
                skills = request.form['skills']
                education = request.form['education']
                experience = request.form['experience']
            else:
                if 'resume' not in request.files:
                    flash("No resume file part")
                    return redirect(request.url)
                file = request.files['resume']
                if file and allowed_file(file.filename):
                    filename = secure_filename(file.filename)
                    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                    file.save(file_path)
                    resume_text = extract_text_from_resume(file_path)
                    skills, education, experience = extract_information_from_resume(resume_text)
                else:
                    flash("Invalid file type")
                    return redirect(request.url)

            new_candidate = Candidate(
                name=name, email=email, password=password,
                skills=skills, education=education, experience=experience,
                total_years_experience=total_years_experience, location=location
            )
            new_candidate.calculate_profile_completeness()
            db.session.add(new_candidate)
            db.session.commit()
            flash("Candidate registered successfully")
            return redirect(url_for('app_routes.login'))
        except Exception as e:
            app.logger.error(f"Error registering candidate: {e}")
            flash("An error occurred during registration. Please try again.")
            db.session.rollback()
            return redirect(request.url)

    return render_template('register_candidate.html')
# Route for recruiter registration
@app_routes.route('/register/recruiter', methods=['GET', 'POST'])
def register_recruiter():
    if request.method == 'POST':
        try:
            name = request.form['name']
            email = request.form['email'].lower()
            password = request.form['password']
            
            new_recruiter = Recruiter(name=name, email=email, password=password)
            db.session.add(new_recruiter)
            db.session.commit()
            flash("Recruiter registered successfully")
            return redirect(url_for('app_routes.login'))
        except Exception as e:
            app.logger.error(f"Error registering recruiter: {e}")
            flash("An error occurred during registration. Please try again.")
            db.session.rollback()
            return redirect(request.url)
    
    return render_template('register_recruiter.html')
# Route for user login (either candidate or recruiter)
@app_routes.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        try:
            user_type = request.form.get('user_type')
            email = request.form.get('email').lower()
            password = request.form.get('password')

            app.logger.debug(f"Login attempt: user_type={user_type}, email={email}")

            if not user_type or not email or not password:
                flash("All fields are required")
                return redirect(url_for('app_routes.login'))

            user = None
            if user_type == 'candidate':
                user = Candidate.query.filter_by(email=email).first()
            elif user_type == 'recruiter':
                user = Recruiter.query.filter_by(email=email).first()

            if user and user.password == password:
                session['user_id'] = user.id
                session['user_type'] = user_type
                flash("Login successful")
                return redirect(url_for(f'app_routes.{user_type}'))
            else:
                flash("Invalid email or password")
                return redirect(url_for('app_routes.login'))
        except Exception as e:
            app.logger.error(f"Error during login: {e}")
            flash("An error occurred during login. Please try again.")
            return redirect(url_for('app_routes.login'))

    return render_template('login.html')
# Route for logging out and clearing session
@app_routes.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully")
    return redirect(url_for('app_routes.login'))
# Route for candidate dashboard and action options
@app_routes.route('/candidate', methods=['GET', 'POST'])
def candidate():
    if 'user_id' not in session or session['user_type'] != 'candidate':
        flash("Please log in first")
        return redirect(url_for('app_routes.login'))

    if request.method == 'POST':
        action = request.form['action']
        if action == 'view_top_jobs':
            return redirect(url_for('app_routes.view_top_jobs'))
        elif action == 'apply_for_jobs':
            return redirect(url_for('app_routes.apply_for_jobs'))
        elif action == 'view_applications':
            return redirect(url_for('app_routes.view_applications'))
        elif action == 'interviews':
            return redirect(url_for('app_routes.interviews'))
        elif action == 'update_profile':
            return redirect(url_for('app_routes.update_info'))
    candidate = db.session.get(Candidate, session['user_id'])
    return render_template('candidate.html', candidate=candidate)

@app.route('/candidate_dashboard', methods=['GET', 'POST'])
def candidate_dashboard():
    if 'user_id' not in session or session['user_type'] != 'candidate':
        flash("Please log in first")
        return redirect(url_for('app_routes.login'))

    candidate_id = session['user_id']
    
    # Fetch all interviews associated with the candidate
    interviews = db.session.query(Interview).join(Application).filter(
        Application.candidate_id == candidate_id
    ).all()

    return render_template('candidate_dashboard.html', interviews=interviews)


@app_routes.route('/recruiter', methods=['GET', 'POST'])
def recruiter():
    if 'user_id' not in session or session['user_type'] != 'recruiter':
        flash("Please log in first")
        return redirect(url_for('app_routes.login'))
    if request.method == 'POST':
        action = request.form['action']
        if action == 'view_top_candidates':
            return redirect(url_for('app_routes.view_top_candidates'))
        elif action == 'view_applications':
            return redirect(url_for('app_routes.view_applications_recruiter'))
        elif action == 'post_job':
            return redirect(url_for('app_routes.post_job'))

    recruiter_id = session['user_id']
    jobs = Job.query.filter_by(recruiter_id=recruiter_id).all()
    return render_template('recruiter.html', recruiter=recruiter, jobs=jobs)
# Route for displaying top job recommendations for candidates
@app_routes.route('/view_top_jobs', methods=['GET', 'POST'])
def view_top_jobs():
    if 'user_id' not in session or session['user_type'] != 'candidate':
        flash("Please log in first")
        return redirect(url_for('app_routes.login'))

    try:
        candidate = db.session.get(Candidate, session['user_id'])
        jobs = Job.query.all()

        # Ensure TF-IDF vectorizer is fitted consistently
        job_texts = [f"{job.title} {job.description}" for job in jobs]
        

        # Calculate the similarity between the candidate and all jobs
        similarities = calculate_similarity_for_jobs(candidate, jobs, alpha=0.7)

        for i, job in enumerate(jobs):
            job.similarity = similarities[i].item()

        top_jobs = sorted(jobs, key=lambda x: x.similarity, reverse=True)

        location_filter = request.form.get('location')
        if location_filter:
            top_jobs = [job for job in top_jobs if job.location.lower() == location_filter.lower()]

        top_jobs_data = [
            {
                'title': job.title,
                'description': job.description,
                'location': job.location,
                'similarity': job.similarity,
                'recruiter_name': db.session.get(Recruiter, job.recruiter_id).name,
                'recruiter_email': db.session.get(Recruiter, job.recruiter_id).email
            }
            for job in top_jobs
        ]

        return render_template('top_jobs.html', top_jobs=top_jobs_data)
    except Exception as e:
        app.logger.error(f"Error viewing top jobs: {e}")
        flash("An error occurred while retrieving top jobs. Please try again.")
        return redirect(url_for('app_routes.candidate'))

# Route to apply for jobs
@app_routes.route('/apply_for_jobs', methods=['GET', 'POST'])
def apply_for_jobs():
    if 'user_id' not in session or session['user_type'] != 'candidate':
        flash("Please log in first")
        return redirect(url_for('app_routes.login'))

    if request.method == 'POST':
        job_id = request.form['job_id']
        new_application = Application(candidate_id=session['user_id'], job_id=job_id)
        db.session.add(new_application)
        db.session.commit()
        flash("Application submitted successfully")
        return redirect(url_for('app_routes.view_applications'))

    candidate = db.session.get(Candidate, session['user_id'])
    jobs = Job.query.all()


    # Method call to calculate similarities
    similarities = calculate_similarity_for_jobs(candidate, jobs, alpha=0.7)

    for i, job in enumerate(jobs):
        job.similarity = similarities[i].item()

    # Sort jobs by similarity
    jobs = sorted(jobs, key=lambda x: x.similarity, reverse=True)

    # Optionally filter by location
    location_filter = request.form.get('location')
    if location_filter:
        jobs = [job for job in jobs if job.location.lower() == location_filter.lower()]

    return render_template('apply_for_jobs.html', jobs=jobs)
# Route to view applications by candidates
@app_routes.route('/view_applications')
def view_applications():
    if 'user_id' not in session or session['user_type'] != 'candidate':
        flash("Please log in first")
        return redirect(url_for('app_routes.login'))

    candidate_id = session['user_id']
        # Use joinedload to eagerly load interviews
    applications = Application.query.options(joinedload(Application.interviews)).filter_by(candidate_id=candidate_id).all()

    # Update to fetch interview details (simplified)
    for application in applications:
        application.interview_details = None
        if application.interviews:  # Check if there are any interviews
            interview = application.interviews[0]  # Assuming one interview per application
            application.interview_details = {
                'date': interview.interview_date,
                'time': interview.interview_time,
                'location': interview.interview_location,
                'status': interview.status
            }

    return render_template('view_applications.html', applications=applications)
# Route to view interviews by candidate
@app_routes.route('/interviews', methods=['GET'])
def interviews():
    if 'user_id' not in session or session['user_type'] != 'candidate':
        flash("Please log in first")
        return redirect(url_for('app_routes.login'))

    candidate_id = session['user_id']
    try:
        # Fetching interviews based on the candidate's applications
        applications = Application.query.filter_by(candidate_id=candidate_id).all()
        interviews = [interview for app in applications for interview in app.interviews]

        # Format interviews for display
        formatted_interviews = [
            {
                'job_title': interview.application_id,
                'interview_date': interview.interview_date,
                'interview_time': interview.interview_time,
                'interview_location': interview.interview_location
            }
            for interview in interviews
        ]

        return render_template('interviews.html', interviews=formatted_interviews)
    
    except Exception as e:
        app.logger.error(f"Error fetching interviews: {e}")
        flash("An error occurred while retrieving interviews. Please try again.")
        return redirect(url_for('app_routes.candidate'))
# Route to view top candidates by recruiter
@app_routes.route('/view_top_candidates', methods=['GET', 'POST'])
def view_top_candidates():
    if 'user_id' not in session or session['user_type'] != 'recruiter':
        flash("Please log in first")
        return redirect(url_for('app_routes.login'))
    recruiter_id = session['user_id']
    jobs = Job.query.filter_by(recruiter_id=recruiter_id).all()

    # Get selected job_id from the query parameters
    selected_job_id = request.args.get('job_id', type=int)
    
    selected_job = None
    top_candidates = []

    if selected_job_id:
        selected_job = db.session.get(Job, selected_job_id)
        if selected_job:
            candidates = Candidate.query.all()

            # Calculate similarities between the selected job and all candidates
            top_candidates = get_top_candidates(selected_job, candidates, top_n=10)
    else:
        if jobs:
            selected_job = jobs[0]
            selected_job_id = selected_job.id
            candidates = Candidate.query.all()

            top_candidates = get_top_candidates(selected_job, candidates, top_n=10)

    return render_template('view_top_candidates.html',
                           jobs=jobs,
                           selected_job_id=selected_job_id,
                           selected_job_title=selected_job.title if selected_job else None,
                           top_candidates=top_candidates)
# Route to view applications by recruiter 
@app_routes.route('/view_applications_recruiter', methods=['GET', 'POST'])
def view_applications_recruiter():
    if 'user_id' not in session or session['user_type'] != 'recruiter':
        flash("Please log in first")
        return redirect(url_for('app_routes.login'))

    recruiter_id = session['user_id']
    jobs = Job.query.filter_by(recruiter_id=recruiter_id).all()

    selected_job_id = request.args.get('job_id')
    applications = Application.query.filter_by(job_id=selected_job_id).all() if selected_job_id else []

    if request.method == 'POST':
        application_id = request.form['application_id']
        action = request.form['action']
        application = db.session.get(Application, application_id)
        
        if action == 'interview':
            # Get interview details from the form
            interview_date = request.form['interview_date']
            interview_time = request.form['interview_time']
            interview_location = request.form['interview_location']
            
            # Ensure only one interview is scheduled
            existing_interview = Interview.query.filter_by(application_id=application_id).first()
            if existing_interview:
                flash("An interview has already been scheduled for this application.")
                return redirect(url_for('app_routes.view_applications_recruiter', job_id=selected_job_id))

            # Create a new interview entry
            new_interview = Interview(
                application_id=application_id,
                interview_date=interview_date,
                interview_time=interview_time,
                interview_location=interview_location,
                status='Scheduled'  # Set status to 'Scheduled'
            )
            
            # Save to the database
            db.session.add(new_interview)
            db.session.commit()
            
            flash("Interview scheduled successfully")
        elif action == 'hire':
            application.status = 'Hired'
        elif action == 'reject':
            application.status = 'Rejected'
        db.session.commit()

        return redirect(url_for('app_routes.view_applications_recruiter', job_id=selected_job_id))

    # Fetch interview details for each application
    for application in applications:
        application.interview_details = None
        interview = Interview.query.filter_by(application_id=application.id).first()
        if interview:
            application.interview_details = {
                'date': interview.interview_date,
                'time': interview.interview_time,
                'location': interview.interview_location
            }

    return render_template('view_applications_recruiter.html', jobs=jobs, applications=applications)

@app_routes.route('/schedule_interview', methods=['POST'])
def schedule_interview():
    if 'user_id' not in session or session['user_type'] != 'recruiter':
        flash("Please log in first")
        return redirect(url_for('app_routes.login'))

    if request.method == 'POST':
        application_id = request.form['application_id']
        interview_date = request.form['interview_date']
        interview_time = request.form['interview_time']
        interview_location = request.form['interview_location']

        try:
            # Check if an interview already exists
            existing_interview = Interview.query.filter_by(application_id=application_id).first()
            if existing_interview:
                flash("An interview has already been scheduled for this application.")
                return redirect(url_for('app_routes.view_applications_recruiter', job_id=existing_interview.application.job_id))

            # Create the new interview
            new_interview = Interview(
                application_id=application_id,
                interview_date=interview_date,
                interview_time=interview_time,
                interview_location=interview_location,
                status="Scheduled"
            )
            db.session.add(new_interview)

            # Update application to reflect that an interview is scheduled
            application = db.session.get(Application, application_id)
            application.interview_scheduled = True
            application.status = 'Interview Scheduled'
            db.session.commit()

            # Log to verify if interview_scheduled flag is correctly set
            app.logger.debug(f"Application {application_id}: interview_scheduled set to {application.interview_scheduled}")

            flash("Interview scheduled successfully")
        except Exception as e:
            app.logger.error(f"Error scheduling interview: {e}")
            db.session.rollback()
            flash("An error occurred while scheduling the interview. Please try again.")
        return redirect(url_for('app_routes.view_applications_recruiter', job_id=application.job_id))

@app_routes.route('/interviews', methods=['GET', 'POST'])
def candidate_interviews():
    if 'user_id' not in session or session['user_type'] != 'candidate':
        flash("Please log in first")
        return redirect(url_for('app_routes.login'))
    candidate_id = session['user_id']
    # Fetch all interviews where the candidate is involved and the interview is scheduled
    interviews = Interview.query.join(Application).filter(
        Application.candidate_id == candidate_id,
        Interview.status == 'Scheduled'
    ).all()

    return render_template('interviews.html', interviews=interviews)

@app_routes.route('/post_job', methods=['GET', 'POST'])
def post_job():
    if 'user_id' not in session or session['user_type'] != 'recruiter':
        flash("Please log in first")
        return redirect(url_for('app_routes.login'))
    if request.method == 'POST':
        try:
            title = request.form['title']
            description = request.form['description']
            location = request.form.get('location')
            salary = request.form.get('salary', type=float)
            recruiter_id = session['user_id']

            new_job = Job(
                title=title, description=description, recruiter_id=recruiter_id,
                location=location, salary=salary
            )
            db.session.add(new_job)
            db.session.commit()
            flash("Job posted successfully")
            return redirect(url_for('app_routes.recruiter'))
        except Exception as e:
            app.logger.error(f"Error posting job: {e}")
            flash("An error occurred while posting the job. Please try again.")
            db.session.rollback()
            return redirect(url_for('app_routes.post_job'))
    
    return render_template('post_job.html')

@app_routes.route('/update_info', methods=['GET', 'POST'])
def update_info():
    if 'user_id' not in session or session['user_type'] != 'candidate':
        flash("Please log in first")
        return redirect(url_for('app_routes.login'))

    if request.method == 'POST':
        try:
            name = request.form['name']
            email = request.form['email'].lower()
            password = request.form['password']
            skills = request.form['skills']
            education = request.form['education']
            experience = request.form['experience']
            total_years_experience = request.form.get('total_years_experience', type=int)
            location = request.form.get('location')

            candidate = db.session.get(Candidate, session['user_id'])
            candidate.name = name
            candidate.email = email
            candidate.password = password
            candidate.skills = skills
            candidate.education = education
            candidate.experience = experience
            candidate.total_years_experience = total_years_experience
            candidate.location = location
            candidate.calculate_profile_completeness()
            db.session.commit()
            flash("Information updated successfully")
            return redirect(url_for('app_routes.candidate'))
        except Exception as e:
            app.logger.error(f"Error updating information: {e}")
            flash("An error occurred while updating information. Please try again.")
            db.session.rollback()
            return redirect(url_for('app_routes.update_info'))
    candidate = db.session.get(Candidate, session['user_id'])
    return render_template('update_info.html', candidate=candidate)


