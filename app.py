import os
import re
from collections import Counter

from flask import Flask, render_template, request
from docx import Document
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
app.config["UPLOAD_FOLDER"] = "uploads"
ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}

SKILLS = {
    "python", "java", "javascript", "typescript", "react", "angular", "vue",
    "node.js", "flask", "django", "fastapi", "html", "css", "sql", "mysql",
    "postgresql", "mongodb", "aws", "azure", "gcp", "docker", "kubernetes",
    "git", "linux", "machine learning", "deep learning", "data analysis",
    "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch", "excel",
    "power bi", "tableau", "communication", "leadership", "project management",
    "agile", "rest api", "c++", "c#", ".net", "php", "ruby", "go", "rust",
    " cybersecurity", "testing", "selenium", "figma", "ui/ux"
}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text(path, extension):
    if extension == "pdf":
        reader = PdfReader(path)
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if extension == "docx":
        doc = Document(path)
        paragraphs = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                paragraphs.extend(cell.text for cell in row.cells)
        return "\n".join(paragraphs)
    return open(path, "r", encoding="utf-8", errors="ignore").read()

def find_skills(text):
    normalized = text.lower()
    found = []
    for skill in SKILLS:
        pattern = r"(?<![a-z0-9])" + re.escape(skill.strip()) + r"(?![a-z0-9])"
        if re.search(pattern, normalized):
            found.append(skill.strip())
    return sorted(set(found))

def analyze(resume_text, job_text):
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    matrix = vectorizer.fit_transform([resume_text, job_text])
    similarity = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
    resume_skills = set(find_skills(resume_text))
    job_skills = set(find_skills(job_text))
    matched = sorted(resume_skills & job_skills)
    missing = sorted(job_skills - resume_skills)
    skill_score = len(matched) / len(job_skills) if job_skills else 0
    # Blend semantic similarity and explicit skill coverage.
    score = round((similarity * 0.55 + skill_score * 0.45) * 100)
    return {
        "score": min(score, 100),
        "similarity": round(similarity * 100),
        "skill_score": round(skill_score * 100),
        "matched": matched,
        "missing": missing,
        "resume_skills": sorted(resume_skills),
        "job_skills": sorted(job_skills),
        "word_count": len(resume_text.split()),
    }

@app.errorhandler(413)
def too_large(_error):
    return render_template("index.html", error="File is too large. Maximum upload size is 8 MB."), 413

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "GET":
        return render_template("index.html")

    job_text = request.form.get("job_description", "").strip()
    resume = request.files.get("resume")
    if not job_text:
        return render_template("index.html", error="Please paste a job description.")
    if not resume or not resume.filename:
        return render_template("index.html", error="Please choose a resume file.")
    if not allowed_file(resume.filename):
        return render_template("index.html", error="Supported formats: PDF, DOCX and TXT.")

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    filename = secure_filename(resume.filename)
    path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    resume.save(path)
    try:
        resume_text = extract_text(path, filename.rsplit(".", 1)[1].lower())
    except Exception:
        return render_template("index.html", error="Could not read this file. Try another PDF, DOCX or TXT.")
    finally:
        if os.path.exists(path):
            os.remove(path)

    if len(resume_text.strip()) < 30:
        return render_template("index.html", error="Not enough readable text found. If this is a scanned PDF, run OCR first.")
    if len(job_text) < 30:
        return render_template("index.html", error="Please provide a more detailed job description.")

    try:
        result = analyze(resume_text, job_text)
    except ValueError:
        return render_template("index.html", error="Unable to compare these texts. Add more content and try again.")
    return render_template("index.html", result=result)

if __name__ == "__main__":
    app.run(debug=True)
