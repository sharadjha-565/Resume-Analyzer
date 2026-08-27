// Change this after deploying your FastAPI backend.
const API_URL = window.RESUME_API_URL || "http://localhost:8000";

const $ = (id) => document.getElementById(id);
$("resume").addEventListener("change", () => {
  const f = $("resume").files[0];
  $("file-name").textContent = f ? `${f.name} • ${(f.size / 1024 / 1024).toFixed(2)} MB` : "PDF, DOCX or TXT • Max recommended size: 10 MB";
});

function pct(value) { return `${Number(value || 0).toFixed(1)}%`; }
function tags(id, values, cls) {
  $(id).innerHTML = (values || []).length
    ? values.sort().map(v => `<span class="tag ${cls}">${escapeHtml(v)}</span>`).join("")
    : `<small>None</small>`;
}
function escapeHtml(s) { return String(s).replace(/[&<>'"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;","'":"&#39;","\"":"&quot;"}[c])); }

function render(data) {
  $("results").classList.remove("hidden");
  $("ats-score").textContent = pct(data.ats_score);
  $("ats-bar").style.width = `${Math.max(0, Math.min(100, data.ats_score))}%`;
  $("semantic-score").textContent = pct(data.semantic_score);
  $("skill-score").textContent = pct(data.skill_score);
  $("keyword-score").textContent = pct(data.keyword_score);

  const rows = [
    ["Semantic similarity", data.semantic_score], ["Skill coverage", data.skill_score],
    ["TF-IDF similarity", data.tfidf_score], ["Keyword coverage", data.keyword_score],
    ["Section coverage", data.section_score]
  ];
  $("breakdown").innerHTML = rows.map(([name, value]) => `<div class="metric-row"><span>${name}</span><div class="metric-bar"><i style="width:${value}%"></i></div><b>${pct(value)}</b></div>`).join("");
  tags("matched", data.matched_skills, "matched"); tags("missing", data.missing_skills, "missing"); tags("extra", data.extra_skills, "extra");
  $("recommendations").innerHTML = (data.recommendations || []).map(r => `<div class="rec">${escapeHtml(r)}</div>`).join("");
}

$("analyze").addEventListener("click", async () => {
  const file = $("resume").files[0];
  const jd = $("job-description").value.trim();
  if (!file) return $("status").textContent = "Please upload your resume.";
  if (!jd) return $("status").textContent = "Please paste the job description.";
  const form = new FormData(); form.append("resume", file); form.append("job_description", jd);
  $("analyze").disabled = true; $("status").textContent = "Analyzing resume… semantic analysis may take a little longer on first run.";
  try {
    const res = await fetch(`${API_URL}/analyze`, { method: "POST", body: form });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Analysis failed");
    render(data); $("status").textContent = "Analysis complete.";
    window.scrollTo({ top: $("results").offsetTop - 20, behavior: "smooth" });
  } catch (err) { $("status").textContent = err.message; }
  finally { $("analyze").disabled = false; }
});
