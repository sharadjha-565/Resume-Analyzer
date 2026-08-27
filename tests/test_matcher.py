from matcher import (
    compute_tfidf_similarity,
    keyword_coverage,
    section_coverage,
    skill_coverage,
)


def test_tfidf_similarity_identical_text():
    text = "python sql machine learning"
    assert compute_tfidf_similarity(text, text) == 100.0


def test_skill_coverage():
    assert skill_coverage({"python", "sql"}, {"docker"}) == 66.67


def test_section_coverage():
    text = "Experience Projects Education Skills"
    assert section_coverage(text) == 100.0


def test_keyword_coverage():
    resume = "Python backend API development"
    job = "Python backend API development"
    assert keyword_coverage(resume, job) == 100.0
