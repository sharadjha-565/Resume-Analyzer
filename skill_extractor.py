"""
skill_extractor.py
-------------------
A lightweight, dependency-free skill extractor.

Instead of a heavy NER model, this uses a curated technical-skill
dictionary + word-boundary regex matching. This is fast, transparent,
and easy to extend (recruiters/ATS systems largely work this way too:
keyword/phrase matching against a taxonomy).

You can freely extend SKILL_DB with more domains (data science,
DevOps, cloud, design, etc.) as needed.
"""

import re

# --- Skill taxonomy -----------------------------------------------------
# Keys are canonical skill names; values are alternate spellings/aliases
# that should also be detected and mapped back to the canonical name.
SKILL_DB = {
    "python": ["python", "py3"],
    "java": ["java"],
    "javascript": ["javascript", "js", "es6"],
    "typescript": ["typescript", "ts"],
    "c++": ["c++", "cpp"],
    "c#": ["c#", "csharp"],
    "sql": ["sql", "mysql", "postgresql", "postgres", "sqlite", "t-sql"],
    "nosql": ["nosql", "mongodb", "cassandra", "dynamodb"],
    "html": ["html", "html5"],
    "css": ["css", "css3"],
    "react": ["react", "react.js", "reactjs"],
    "node.js": ["node.js", "node js", "nodejs", "node"],
    "django": ["django"],
    "flask": ["flask"],
    "streamlit": ["streamlit"],
    "fastapi": ["fastapi"],
    "pandas": ["pandas"],
    "numpy": ["numpy"],
    "scikit-learn": ["scikit-learn", "sklearn", "scikit learn"],
    "tensorflow": ["tensorflow", "tf"],
    "pytorch": ["pytorch", "torch"],
    "nlp": ["nlp", "natural language processing"],
    "machine learning": ["machine learning", "ml"],
    "deep learning": ["deep learning", "dl"],
    "computer vision": ["computer vision", "cv", "opencv"],
    "git": ["git", "github", "gitlab", "version control"],
    "docker": ["docker", "containerization"],
    "kubernetes": ["kubernetes", "k8s"],
    "aws": ["aws", "amazon web services", "ec2", "s3", "lambda"],
    "azure": ["azure", "microsoft azure"],
    "gcp": ["gcp", "google cloud", "google cloud platform"],
    "linux": ["linux", "unix", "bash", "shell scripting"],
    "rest api": ["rest api", "restful api", "rest", "api development"],
    "tf-idf": ["tf-idf", "tfidf", "term frequency"],
    "data visualization": ["data visualization", "matplotlib", "seaborn", "plotly", "tableau", "power bi"],
    "excel": ["excel", "ms excel", "spreadsheets"],
    "agile": ["agile", "scrum", "kanban"],
    "ci/cd": ["ci/cd", "continuous integration", "continuous deployment", "jenkins"],
    "data structures": ["data structures", "dsa", "algorithms"],
    "oop": ["oop", "object oriented programming", "object-oriented programming"],
    "spring boot": ["spring boot", "spring"],
    "hadoop": ["hadoop", "spark", "pyspark", "big data"],
    "power automate": ["power automate", "power apps"],
    "communication": ["communication", "stakeholder management"],
    "project management": ["project management", "pmp"],
}


def _build_alias_pattern():
    """
    Compile a single regex that matches any alias for any skill,
    using word boundaries so 'r' doesn't match inside 'server', etc.
    Returns a dict: alias_regex -> canonical_skill_name.
    """
    patterns = {}
    for canonical, aliases in SKILL_DB.items():
        for alias in aliases:
            escaped = re.escape(alias)
            # allow the alias to appear as a standalone token/phrase
            pattern = re.compile(rf"(?<![a-zA-Z0-9]){escaped}(?![a-zA-Z0-9])", re.IGNORECASE)
            patterns[pattern] = canonical
    return patterns


_ALIAS_PATTERNS = _build_alias_pattern()


def extract_skills(text: str) -> set:
    """
    Scan `text` (already lowercased/cleaned) and return the set of
    canonical skill names found in it.
    """
    text = text.lower()
    found = set()
    for pattern, canonical in _ALIAS_PATTERNS.items():
        if pattern.search(text):
            found.add(canonical)
    return found


def compare_skills(resume_text: str, job_text: str):
    """
    Compare skills mentioned in the resume vs. the job description.

    Returns:
        matched_skills   -> skills present in BOTH resume and job desc
        missing_skills   -> skills required by job desc but absent from resume
        extra_skills     -> skills in resume not asked for in job desc
    """
    resume_skills = extract_skills(resume_text)
    job_skills = extract_skills(job_text)

    matched_skills = resume_skills & job_skills
    missing_skills = job_skills - resume_skills
    extra_skills = resume_skills - job_skills

    return matched_skills, missing_skills, extra_skills
