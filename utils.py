# Importing necessary libraries for text processing, machine learning, and file handling
import os
import re
import fitz
import docx
import numpy as np
from flask import flash
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.decomposition import PCA

# Initialize transformer model, vectorizer, and PCA
transformer_model = SentenceTransformer('roberta-base-nli-stsb-mean-tokens')
tfidf_vectorizer = TfidfVectorizer()
pca = PCA(n_components=384)

ALLOWED_EXTENSIONS = {'pdf', 'docx'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
# Function to extract text from a resume file (PDF or DOCX)
def extract_text_from_resume(file_path):
    text = ""
    try:
        if file_path.endswith('.pdf'):
            document = fitz.open(file_path)
            for page in document:
                text += page.get_text()
        elif file_path.endswith('.docx'):
            doc = docx.Document(file_path)
            for para in doc.paragraphs:
                text += para.text
    except Exception as e:
        flash("There was an error processing the resume file. Please try again.")
    return text
# Function to extract key information from the resume text (Skills, Education, Experience)
def extract_information_from_resume(text):
    skills_keywords = [r'\bskills\b', r'\bexpertise\b', r'\bcompetencies\b']
    education_keywords = [r'\beducation\b', r'\bdegree\b', r'\bacademic\b', r'\bqualifications?\b']
    experience_keywords = [r'\bexperience\b', r'\bprofessional experience\b', r'\bwork history\b', r'\bprofessional background\b']

    all_keywords = skills_keywords + education_keywords + experience_keywords
    combined_pattern = '|'.join(all_keywords)

    sections = {'Skills': '', 'Education': '', 'Experience': ''}
    section_positions = list(re.finditer(combined_pattern, text, re.IGNORECASE))
 # Helper function to map a keyword match to a section name
    def get_section_name(match):
        for section, patterns in [('Skills', skills_keywords), ('Education', education_keywords), ('Experience', experience_keywords)]:
            if re.search('|'.join(patterns), match.group(), re.IGNORECASE):
                return section
        return None
# If no section keywords are found, return empty sections
    if not section_positions:
        return sections['Skills'], sections['Education'], sections['Experience']
# Extract text for each identified section
    for i, match in enumerate(section_positions):
        section_name = get_section_name(match)
        if not section_name:
            continue
# Get the start and end indices of the current and next section
        start_index = match.start()
        next_section_start = section_positions[i + 1].start() if i + 1 < len(section_positions) else len(text)

        section_text = text[start_index:next_section_start].strip()
        section_text = re.sub(combined_pattern, '', section_text, flags=re.IGNORECASE).strip()
        sections[section_name] = section_text

    return sections['Skills'], sections['Education'], sections['Experience']
# Function to embed the text using a sentence transformer model
def embed_text(text):
    if isinstance(text, list):
        return transformer_model.encode(text, convert_to_tensor=True)
    else:
        return transformer_model.encode([text], convert_to_tensor=True).reshape(1, -1)
# Function to fit a TF-IDF vectorizer on a list of job descriptions
def fit_tfidf_vectorizer(jobs):
    job_texts = [f"{job.title} {job.description}" for job in jobs]
    tfidf_vectorizer.fit(job_texts)
# Function to create a hybrid embedding combining transformer and TF-IDF embeddings
def hybrid_embedding(text, alpha=0.7):
    transformer_embedding = transformer_model.encode(text, convert_to_tensor=False)
    transformer_embedding = np.array(transformer_embedding)

    tfidf_embedding = tfidf_vectorizer.transform([text]).toarray()

    if tfidf_embedding.shape[1] != transformer_embedding.shape[0]:
        n_components = min(tfidf_embedding.shape[1], transformer_embedding.shape[0])

        if tfidf_embedding.shape[0] >= n_components:
            pca = PCA(n_components=n_components)
            tfidf_embedding = pca.fit_transform(tfidf_embedding)
        else:
            tfidf_embedding = np.pad(
                tfidf_embedding, 
                ((0, 0), (0, transformer_embedding.shape[0] - tfidf_embedding.shape[1])), 
                'constant'
            )

    transformer_norm = np.linalg.norm(transformer_embedding)
    transformer_embedding /= transformer_norm if transformer_norm != 0 else 1

    tfidf_norm = np.linalg.norm(tfidf_embedding)
    tfidf_embedding /= tfidf_norm if tfidf_norm != 0 else 1

    combined_embedding = alpha * transformer_embedding + (1 - alpha) * tfidf_embedding.flatten()

    return combined_embedding
# Function to calculate similarity between a candidate and a list of jobs
def calculate_similarity_for_jobs(candidate, jobs, alpha=0.7):
    candidate_text = f"{candidate.skills} {candidate.education} {candidate.experience}"
    candidate_embedding = hybrid_embedding(candidate_text, alpha)

    job_embeddings = []
    for job in jobs:
        job_text = f"{job.title} {job.description}"
        job_embedding = hybrid_embedding(job_text, alpha)
        job_embeddings.append(job_embedding)

    job_embeddings = np.array(job_embeddings)
    similarities = cosine_similarity(candidate_embedding.reshape(1, -1), job_embeddings).flatten()

    return similarities
# Function to calculate similarity between a job and a list of candidates
def calculate_similarity_for_candidates(job, candidates, alpha=0.7):
    job_text = f"{job.title} {job.description}"
    job_embedding = hybrid_embedding(job_text, alpha)

    candidate_embeddings = []
    for candidate in candidates:
        candidate_text = f"{candidate.skills} {candidate.education} {candidate.experience}"
        candidate_embedding = hybrid_embedding(candidate_text, alpha)
        candidate_embeddings.append(candidate_embedding)

    candidate_embeddings = np.array(candidate_embeddings)
    similarities = cosine_similarity(job_embedding.reshape(1, -1), candidate_embeddings).flatten()

    return similarities
# Function to retrieve top job matches for a candidate based on similarity
def get_top_jobs(candidate, jobs, top_n= None, location_filter=None, alpha=0.7):
    similarities = calculate_similarity_for_jobs(candidate, jobs, alpha)
    for i, job in enumerate(jobs):
        job.similarity = similarities[i].item()
    top_jobs = sorted(jobs, key=lambda x: x.similarity, reverse=True)
    if location_filter:
        top_jobs = [job for job in top_jobs if job.location.lower() == location_filter.lower()]
    return top_jobs[:top_n]
# Function to retrieve top candidate matches for a job based on similarity
def get_top_candidates(job, candidates, top_n= None, alpha=0.7):
    similarities = calculate_similarity_for_candidates(job, candidates, alpha=0.7)
    for i, candidate in enumerate(candidates):
        candidate.similarity = similarities[i].item()
    top_candidates = sorted(candidates, key=lambda x: x.similarity, reverse=True)
    return top_candidates[:top_n]
