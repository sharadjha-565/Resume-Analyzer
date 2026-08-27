"""
matcher.py
-----------
ATS matching engine with transparent, explainable scoring.

Signals:
- TF-IDF lexical similarity
- Semantic similarity using Sentence Transformers
- Required-skill coverage
- Section coverage (experience/projects/education)
- Job-description keyword coverage

The semantic model is loaded lazily. If it is unavailable, the app
falls back to TF-IDF so local/offline use still works.
"""

from functools import lru_cache
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from skill_extractor import compare_skills, extract_skills

CUSTOM_STOPWORDS = "english"

SECTION_PATTERNS = {
    "experience": r"\b(experience|work experience|employment|professional experience)\b",
    "projects": r"\b(projects?|personal projects|academic projects)\b",
    "education": r"\b(education|academic background|qualifications?)\b",
    "skills": r"\b(skills?|technical skills|technologies|tech stack)\b",
}

IMPORTANT_TERMS = {
    "required", "requirements", "must", "preferred", "experience",
    "responsibilities", "qualifications", "skills", "develop", "build",
    "design", "maintain", "deploy", "test", "api", "backend", "frontend",
    "database", "cloud", "machine learning", "data"
}


def _tokenize(text):
    return set(re.findall(r"[a-zA-Z][a-zA-Z0-9+#./-]{1,}", text.lower()))


def compute_tfidf_similarity(resume_text: str, job_text: str) -> float:
    if not resume_text.strip() or not job_text.strip():
        return 0.0
    vectorizer = TfidfVectorizer(
        stop_words=CUSTOM_STOPWORDS,
        ngram_range=(1, 2),
        sublinear_tf=True,
        max_features=8000,
    )
    matrix = vectorizer.fit_transform([resume_text, job_text])
    return round(float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0]) * 100, 2)


@lru_cache(maxsize=1)
def _load_embedding_model():
    try:
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer("all-MiniLM-L6-v2")
    except Exception:
        return None


def compute_semantic_similarity(resume_text: str, job_text: str) -> float:
    """Return embedding cosine similarity. Falls back to TF-IDF if unavailable."""
    if not resume_text.strip() or not job_text.strip():
        return 0.0
    model = _load_embedding_model()
    if model is None:
        return compute_tfidf_similarity(resume_text, job_text)
    embeddings = model.encode([resume_text, job_text], normalize_embeddings=True)
    score = float(cosine_similarity([embeddings[0]], [embeddings[1]])[0][0])
    return round(max(0.0, min(1.0, score)) * 100, 2)


def skill_coverage(matched_skills, missing_skills) -> float:
    total = len(matched_skills) + len(missing_skills)
    return round((len(matched_skills) / total) * 100, 2) if total else 100.0


def section_coverage(resume_text: str) -> float:
    """Score presence of sections commonly expected by technical recruiters."""
    resume = resume_text.lower()
    present = sum(bool(re.search(pattern, resume)) for pattern in SECTION_PATTERNS.values())
    return round(present / len(SECTION_PATTERNS) * 100, 2)


def keyword_coverage(resume_text: str, job_text: str) -> float:
    """Measure overlap of job-relevant terms, excluding generic stopwords."""
    resume_tokens = _tokenize(resume_text)
    job_tokens = _tokenize(job_text)
    important_job_tokens = {
        t for t in job_tokens
        if t in IMPORTANT_TERMS or len(t) >= 5
    }
    if not important_job_tokens:
        return 100.0
    return round(len(resume_tokens & important_job_tokens) / len(important_job_tokens) * 100, 2)


def compute_score_breakdown(resume_text, job_text, matched_skills, missing_skills):
    tfidf = compute_tfidf_similarity(resume_text, job_text)
    semantic = compute_semantic_similarity(resume_text, job_text)
    skills = skill_coverage(matched_skills, missing_skills)
    sections = section_coverage(resume_text)
    keywords = keyword_coverage(resume_text, job_text)

    # Skill and semantic alignment are intentionally weighted most heavily.
    weights = {
        "semantic_similarity": 0.35,
        "skill_coverage": 0.30,
        "tfidf_similarity": 0.15,
        "keyword_coverage": 0.10,
        "section_coverage": 0.10,
    }
    final = (
        semantic * weights["semantic_similarity"]
        + skills * weights["skill_coverage"]
        + tfidf * weights["tfidf_similarity"]
        + keywords * weights["keyword_coverage"]
        + sections * weights["section_coverage"]
    )
    return {
        "ats_score": round(final, 2),
        "semantic_score": semantic,
        "tfidf_score": tfidf,
        "skill_score": skills,
        "keyword_score": keywords,
        "section_score": sections,
    }


def generate_recommendations(matched_skills, missing_skills, ats_score, breakdown):
    recommendations = []

    if missing_skills:
        recommendations.append(
            "Prioritize these missing skills only if you genuinely have the experience: "
            + ", ".join(sorted(missing_skills)) + "."
        )
        recommendations.append(
            "Use the job description's terminology naturally in relevant experience or project bullets; "
            "do not keyword-stuff the resume."
        )

    if breakdown["semantic_score"] < 60:
        recommendations.append(
            "The resume's overall meaning is not strongly aligned with this role. "
            "Rewrite the summary and 2–3 strongest bullets around the job's core responsibilities."
        )
    if breakdown["keyword_score"] < 60:
        recommendations.append(
            "Several job-relevant terms are absent. Add them naturally where they accurately describe "
            "your existing work, projects, or skills."
        )
    if breakdown["section_score"] < 100:
        recommendations.append(
            "Your resume appears to be missing one or more standard sections. "
            "Use clear headings such as Experience, Projects, Education, and Skills."
        )
    if not recommendations:
        recommendations.append(
            "Strong alignment. Review the highest-priority job requirements and keep the resume concise."
        )

    return recommendations[:5]


def run_full_analysis(resume_text: str, job_text: str):
    matched, missing, extra = compare_skills(resume_text, job_text)
    breakdown = compute_score_breakdown(resume_text, job_text, matched, missing)
    recommendations = generate_recommendations(matched, missing, breakdown["ats_score"], breakdown)

    return {
        **breakdown,
        "matched_skills": matched,
        "missing_skills": missing,
        "extra_skills": extra,
        "recommendations": recommendations,
    }
