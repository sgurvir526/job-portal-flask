# AI-Powered Job Portal

A full-stack Flask web application featuring intelligent resume-job matching using machine learning and natural language processing.

## 🚀 Features

- **User Management**: Separate registration and dashboards for Candidates and Recruiters
- **Job Portal**: Post jobs, apply for positions, view applications
- **AI/ML Integration**: Intelligent resume analysis and job matching
- **File Upload**: Support for PDF and DOCX resume uploads
- **Modern UI**: Responsive design with consistent styling

## 🛠️ Tech Stack

### Backend
- **Flask**: Web framework
- **SQLAlchemy**: ORM for database operations
- **Flask-Migrate**: Database migrations
- **MySQL**: Database

### AI/ML
- **Sentence Transformers**: RoBERTa-based text embeddings
- **Scikit-learn**: TF-IDF vectorization, PCA, cosine similarity
- **NumPy**: Numerical computations
- **PyMuPDF**: PDF text extraction
- **python-docx**: DOCX text extraction

### Frontend
- **HTML5**: Semantic markup
- **CSS3**: Custom styling with gradients and animations
- **JavaScript**: Interactive elements

## 📋 Prerequisites

- Python 3.8+
- MySQL Server
- Git

## 🔧 Installation & Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/job-portal-flask.git
   cd job-portal-flask
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up MySQL database**
   - Create a database named `job_app2`
   - Update database credentials in `app.py` if needed

5. **Run database migrations**
   ```bash
   flask db upgrade
   ```

6. **Start the application**
   ```bash
   python app.py
   ```

7. **Access the application**
   - Open http://localhost:5000 in your browser

## 🤖 AI/ML Implementation

### Resume Processing Pipeline
1. **Text Extraction**: Extract text from uploaded PDF/DOCX files
2. **Information Parsing**: Identify and extract Skills, Education, and Experience sections
3. **Text Embeddings**: Convert text to semantic vectors using RoBERTa model
4. **Hybrid Approach**: Combine transformer embeddings with TF-IDF for better matching
5. **Similarity Calculation**: Use cosine similarity for job-resume matching

### Key Components
- `utils.py`: Contains all AI/ML processing functions
- Sentence Transformer model: `roberta-base-nli-stsb-mean-tokens`
- Dimensionality reduction with PCA
- Cosine similarity for semantic matching

## 📁 Project Structure

```
job-portal-flask/
├── app.py                 # Main Flask application
├── models.py             # Database models
├── routes.py             # URL routes and view functions
├── utils.py              # AI/ML utilities and helper functions
├── requirements.txt      # Python dependencies
├── migrations/           # Database migration files
├── templates/            # HTML templates
│   ├── index.html
│   ├── login.html
│   └── ...
├── static/               # Static files (CSS, JS, images)
│   ├── css/
│   ├── js/
│   └── images/
└── uploads/              # Uploaded resume files
```

## 🔒 Security Note

This is a development version for portfolio demonstration. For production use, implement:
- Password hashing (bcrypt)
- CSRF protection (Flask-WTF)
- Input validation and sanitization
- Secure session management
- Environment variable configuration

## 🧪 Testing

Run the application and test:
- User registration (Candidate/Recruiter)
- Job posting and application
- Resume upload and processing
- Dashboard functionalities

## 🚀 Deployment

For production deployment:
1. Set `debug=False` in `app.py`
2. Use a production WSGI server (Gunicorn)
3. Configure environment variables
4. Set up proper database credentials
5. Implement security measures

## 📈 Future Enhancements

- [ ] Password hashing and security improvements
- [ ] Unit and integration testing
- [ ] Email notifications
- [ ] Advanced search and filtering
- [ ] User profile management
- [ ] Job recommendation system
- [ ] Admin dashboard
- [ ] API endpoints
- [ ] Docker containerization

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

## 📄 License

This project is for educational and portfolio purposes.

## 👨‍💻 Author

[Your Name]
- LinkedIn: [Your LinkedIn]
- Email: [Your Email]

---

⭐ If you find this project helpful, please give it a star!