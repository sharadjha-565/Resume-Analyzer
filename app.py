"""
app.py
-------
Streamlit dashboard for the Resume ATS Analyzer.

Run with:
    streamlit run app.py

Features:
- Sidebar inputs: upload resume + job description, run analysis
- Gauge chart for overall ATS score, donut chart for skill coverage
- Color-coded skill badges (matched / missing / extra)
- Improvement recommendations
- History tab with a sortable table, score trend, and per-job bar chart
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from resume_parser import load_resume_text, clean_text
from matcher import run_full_analysis
from database import init_db, save_analysis, fetch_history, clear_history

# --------------------------------------------------------------------
# Page setup
# --------------------------------------------------------------------
st.set_page_config(page_title="Resume ATS Analyzer", page_icon="📄", layout="wide")
init_db()

# --------------------------------------------------------------------
# Custom styling
# --------------------------------------------------------------------
PRIMARY = "#4F46E5"      # indigo
SUCCESS = "#16A34A"      # green
WARNING = "#D97706"      # amber
DANGER = "#DC2626"       # red

st.markdown(
    f"""
    <style>
    @keyframes gradientShift {{
        0% {{ background-position: 0% 50%; }}
        50% {{ background-position: 100% 50%; }}
        100% {{ background-position: 0% 50%; }}
    }}
    @keyframes fadeInUp {{
        from {{ opacity: 0; transform: translateY(12px); }}
        to {{ opacity: 1; transform: translateY(0); }}
    }}
    @keyframes pulseGlow {{
        0%, 100% {{ box-shadow: 0 0 0 rgba(79,70,229,0.0); }}
        50% {{ box-shadow: 0 0 14px rgba(79,70,229,0.35); }}
    }}

    .stApp {{
        background: linear-gradient(120deg, #E0E7FF, #F3E8FF, #FCE7F3, #FFEDD5, #E0F2FE, #E0E7FF);
        background-size: 300% 300%;
        animation: gradientShift 22s ease infinite;
    }}
    .block-container {{
        padding-top: 1.5rem;
        animation: fadeInUp 0.6s ease;
    }}
    section[data-testid="stSidebar"] {{
        background: linear-gradient(180deg, #2E1F47 0%, #1E1B3A 100%);
    }}
    section[data-testid="stSidebar"] * {{
        color: #F9FAFB !important;
    }}
    section[data-testid="stSidebar"] .stButton button {{
        background: linear-gradient(135deg, {PRIMARY}, #EC4899);
        color: white !important;
        border: none;
        font-weight: 600;
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }}
    section[data-testid="stSidebar"] .stButton button:hover {{
        transform: translateY(-2px) scale(1.02);
        box-shadow: 0 6px 16px rgba(236, 72, 153, 0.4);
    }}
    section[data-testid="stSidebar"] .stFileUploader section {{
        transition: border-color 0.2s ease, background 0.2s ease;
        border-radius: 10px;
    }}
    section[data-testid="stSidebar"] .stFileUploader section:hover {{
        border-color: #EC4899 !important;
        background: rgba(236, 72, 153, 0.08);
    }}

    /* Tabs */
    button[data-baseweb="tab"] {{
        font-weight: 600;
        transition: color 0.2s ease, transform 0.15s ease;
    }}
    button[data-baseweb="tab"]:hover {{
        color: {PRIMARY} !important;
        transform: translateY(-1px);
    }}
    div[data-baseweb="tab-highlight"] {{
        background: linear-gradient(90deg, {PRIMARY}, #EC4899) !important;
        height: 3px !important;
    }}

    .metric-card {{
        background: rgba(255,255,255,0.75);
        backdrop-filter: blur(6px);
        border-radius: 14px;
        padding: 1.1rem 1.3rem;
        box-shadow: 0 1px 3px rgba(0,0,0,0.08);
        border: 1px solid #ECECEF;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
        animation: fadeInUp 0.5s ease;
    }}
    .metric-card:hover {{
        transform: translateY(-4px);
        box-shadow: 0 10px 22px rgba(79, 70, 229, 0.18);
    }}
    .badge {{
        display: inline-block;
        padding: 0.28rem 0.75rem;
        margin: 0.22rem;
        border-radius: 999px;
        font-size: 0.85rem;
        font-weight: 600;
        transition: transform 0.15s ease, box-shadow 0.15s ease;
        cursor: default;
        animation: fadeInUp 0.4s ease;
    }}
    .badge:hover {{
        transform: translateY(-3px) scale(1.06);
    }}
    .badge-matched {{ background: linear-gradient(135deg, #DCFCE7, #BBF7D0); color: {SUCCESS}; }}
    .badge-matched:hover {{ box-shadow: 0 6px 14px rgba(22, 163, 74, 0.35); }}
    .badge-missing {{ background: linear-gradient(135deg, #FEE2E2, #FECACA); color: {DANGER}; }}
    .badge-missing:hover {{ box-shadow: 0 6px 14px rgba(220, 38, 38, 0.35); }}
    .badge-extra   {{ background: linear-gradient(135deg, #E0E7FF, #DDD6FE); color: {PRIMARY}; }}
    .badge-extra:hover {{ box-shadow: 0 6px 14px rgba(79, 70, 229, 0.35); }}

    .rec-card {{
        background: rgba(255,255,255,0.75);
        backdrop-filter: blur(6px);
        border-left: 4px solid {PRIMARY};
        border-radius: 8px;
        padding: 0.8rem 1rem;
        margin-bottom: 0.6rem;
        box-shadow: 0 1px 2px rgba(0,0,0,0.06);
        transition: transform 0.18s ease, border-left-color 0.18s ease, box-shadow 0.18s ease;
        animation: fadeInUp 0.5s ease;
    }}
    .rec-card:hover {{
        transform: translateX(6px);
        border-left-color: #EC4899;
        box-shadow: 0 6px 16px rgba(236, 72, 153, 0.2);
    }}

    /* Buttons in main area */
    .stButton button {{
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }}
    .stButton button:hover {{
        transform: translateY(-2px);
        box-shadow: 0 6px 14px rgba(79, 70, 229, 0.25);
    }}

    h1, h2, h3 {{
        font-family: 'Segoe UI', sans-serif;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


def skill_badges(skills, css_class):
    """Render a set of skills as colored pill badges."""
    if not skills:
        return "<em>None</em>"
    return " ".join(f'<span class="badge {css_class}">{s}</span>' for s in sorted(skills))


def score_gauge(score: float):
    """Return a Plotly gauge chart for the ATS score."""
    if score >= 70:
        bar_color = SUCCESS
    elif score >= 40:
        bar_color = WARNING
    else:
        bar_color = DANGER

    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=score,
            number={"suffix": "%", "font": {"size": 40}},
            gauge={
                "axis": {"range": [0, 100], "tickwidth": 1},
                "bar": {"color": bar_color, "thickness": 0.3},
                "steps": [
                    {"range": [0, 40], "color": "#FEE2E2"},
                    {"range": [40, 70], "color": "#FEF3C7"},
                    {"range": [70, 100], "color": "#DCFCE7"},
                ],
            },
        )
    )
    fig.update_layout(height=260, margin=dict(l=20, r=20, t=30, b=10))
    return fig


def skill_donut(matched_count: int, missing_count: int):
    """Return a Plotly donut chart of matched vs missing skills."""
    labels = ["Matched", "Missing"]
    values = [matched_count, missing_count]
    fig = go.Figure(
        go.Pie(
            labels=labels,
            values=values,
            hole=0.6,
            marker=dict(colors=[SUCCESS, DANGER]),
            textinfo="label+percent",
        )
    )
    fig.update_layout(height=260, margin=dict(l=10, r=10, t=30, b=10), showlegend=False,
                       title_text="Skill Coverage")
    return fig


# --------------------------------------------------------------------
# Sidebar: inputs
# --------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        """
        <div style="
            background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 45%, #EC4899 100%);
            padding: 1rem 1.1rem;
            border-radius: 12px;
            margin-bottom: 1rem;
        ">
            <span style="font-size: 1.3rem; font-weight: 700; color: white;">📄 ATS Analyzer</span><br>
            <span style="font-size: 0.85rem; color: #F3E8FF;">NLP-based resume-to-job matching</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("---")

    st.markdown("### 1. Resume")
    resume_file = st.file_uploader("Upload resume (PDF, DOCX or TXT)", type=["pdf", "docx", "txt"])

    st.markdown("### 2. Job Description")
    job_title = st.text_input("Job title (optional)", value="")
    job_text_input = st.text_area("Paste job description", height=160)
    job_file = st.file_uploader("...or upload a .txt file", type=["txt"], key="job_file")

    st.markdown("---")
    analyze_clicked = st.button("🚀 Run ATS Analysis", use_container_width=True)

st.markdown(
    """
    <div style="
        background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 45%, #EC4899 100%);
        background-size: 200% 200%;
        animation: gradientShift 8s ease infinite;
        padding: 2.2rem 2rem;
        border-radius: 18px;
        margin-bottom: 1.8rem;
        box-shadow: 0 8px 24px rgba(79, 70, 229, 0.25);
    ">
        <h1 style="color: white; margin: 0; font-size: 2.3rem;">📄 Resume ATS Analyzer</h1>
        <p style="color: #F3E8FF; margin: 0.4rem 0 0 0; font-size: 1.05rem;">
            Semantic + TF-IDF matching, skill-gap analysis, and explainable ATS scoring.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_analyze, tab_history = st.tabs(["🔍 Results", "🕘 History"])

# --------------------------------------------------------------------
# TAB 1: Results
# --------------------------------------------------------------------
with tab_analyze:
    if not analyze_clicked and "last_results" not in st.session_state:
        st.info("Fill in the resume and job description in the sidebar, then click **Run ATS Analysis**.")

    if analyze_clicked:
        if resume_file is None:
            st.error("Please upload a resume file first.")
        elif not job_text_input.strip() and job_file is None:
            st.error("Please paste or upload a job description.")
        else:
            with st.spinner("Extracting text and running NLP + semantic analysis..."):
                resume_text = load_resume_text(resume_file)

                if job_file is not None:
                    job_text_raw = job_file.read().decode("utf-8", errors="ignore")
                else:
                    job_text_raw = job_text_input
                job_text = clean_text(job_text_raw)

                results = run_full_analysis(resume_text, job_text)

            save_analysis(
                resume_name=getattr(resume_file, "name", "resume"),
                job_title=job_title or "Untitled Job",
                ats_score=results["ats_score"],
                matched_skills=results["matched_skills"],
                missing_skills=results["missing_skills"],
                resume_text=resume_text,
                job_text=job_text,
            )
            st.session_state["last_results"] = results
            if results["ats_score"] >= 75:
                st.balloons()

    results = st.session_state.get("last_results")

    if results:
        score = results["ats_score"]
        matched = results["matched_skills"]
        missing = results["missing_skills"]
        extra = results["extra_skills"]

        # --- Top row: gauge + donut + quick metrics ---
        gc1, gc2, gc3 = st.columns([1.1, 1, 1])
        with gc1:
            st.plotly_chart(score_gauge(score), use_container_width=True)
            st.markdown(f"<p style='text-align:center;'>Overall ATS Match Score</p>", unsafe_allow_html=True)
        with gc2:
            st.plotly_chart(skill_donut(len(matched), len(missing)), use_container_width=True)
        with gc3:
            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown(
                f"""<div class="metric-card">
                    <b>Semantic Similarity</b><br>
                    <span style="font-size:1.8rem; color:{PRIMARY};">{results['semantic_score']}%</span>
                </div><br>""",
                unsafe_allow_html=True,
            )
            st.markdown(
                f"""<div class="metric-card">
                    <b>Skills Matched</b><br>
                    <span style="font-size:1.8rem; color:{SUCCESS};">{len(matched)} / {len(matched) + len(missing)}</span>
                </div>""",
                unsafe_allow_html=True,
            )

        st.markdown("---")

        st.subheader("📊 Score Breakdown")
        b1, b2, b3, b4, b5 = st.columns(5)
        b1.metric("Semantic", f"{results['semantic_score']:.1f}%")
        b2.metric("Skills", f"{results['skill_score']:.1f}%")
        b3.metric("TF-IDF", f"{results['tfidf_score']:.1f}%")
        b4.metric("Keywords", f"{results['keyword_score']:.1f}%")
        b5.metric("Sections", f"{results['section_score']:.1f}%")
        st.caption(
            "Weighted score: 35% semantic similarity + 30% skill coverage + 15% TF-IDF "
            "+ 10% keyword coverage + 10% resume-section coverage."
        )

        # --- Skill badges ---
        st.subheader("Skill Gap Analysis")
        st.markdown(f"**✅ Matched Skills**<br>{skill_badges(matched, 'badge-matched')}", unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown(f"**❌ Missing Skills**<br>{skill_badges(missing, 'badge-missing')}", unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown(f"**➕ Extra Skills (not required by this job)**<br>{skill_badges(extra, 'badge-extra')}", unsafe_allow_html=True)

        st.markdown("---")

        # --- Recommendations ---
        st.subheader("💡 Recommendations")
        for rec in results["recommendations"]:
            st.markdown(f'<div class="rec-card">{rec}</div>', unsafe_allow_html=True)

# --------------------------------------------------------------------
# TAB 2: History
# --------------------------------------------------------------------
with tab_history:
    st.subheader("Historical Resume-Job Comparisons")

    history_rows = fetch_history(limit=100)

    if not history_rows:
        st.write("No analyses yet — run one from the sidebar.")
    else:
        df = pd.DataFrame(history_rows)
        df_display = df.rename(columns={
            "timestamp": "Date",
            "resume_name": "Resume",
            "job_title": "Job Title",
            "ats_score": "ATS Score (%)",
            "matched_skills": "Matched Skills",
            "missing_skills": "Missing Skills",
        })
        st.dataframe(df_display.drop(columns=["id"]), use_container_width=True, hide_index=True)

        hc1, hc2 = st.columns(2)
        with hc1:
            st.markdown("#### Score Trend Over Time")
            trend_df = df[["timestamp", "ats_score"]].iloc[::-1].set_index("timestamp")
            trend_df.columns = ["ATS Score (%)"]
            st.line_chart(trend_df)
        with hc2:
            st.markdown("#### Score by Job Title")
            bar_df = df[["job_title", "ats_score"]].groupby("job_title", as_index=True).mean()
            bar_df.columns = ["Avg ATS Score (%)"]
            st.bar_chart(bar_df)

        if st.button("🗑️ Clear History"):
            clear_history()
            st.session_state.pop("last_results", None)
            st.rerun()