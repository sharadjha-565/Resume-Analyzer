from fastapi import FastAPI, File, Form, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from resume_parser import load_resume_text
from matcher import run_full_analysis

app = FastAPI(title="Resume Analyzer API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {"status": "ok", "service": "Resume Analyzer API"}

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.post("/analyze")
async def analyze_resume(resume: UploadFile = File(...), job_description: str = Form(...)):
    if not job_description.strip():
        raise HTTPException(status_code=400, detail="Job description is required.")
    if not resume.filename:
        raise HTTPException(status_code=400, detail="Resume file is required.")
    allowed = (".pdf", ".docx", ".txt")
    if not resume.filename.lower().endswith(allowed):
        raise HTTPException(status_code=400, detail="Upload a PDF, DOCX, or TXT resume.")
    try:
        data = await resume.read()
        from io import BytesIO
        file_obj = BytesIO(data)
        file_obj.name = resume.filename
        resume_text = load_resume_text(file_obj)
        if not resume_text.strip():
            raise HTTPException(status_code=400, detail="Could not extract text from the resume.")
        result = run_full_analysis(resume_text, job_description)
        return result
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {exc}")
