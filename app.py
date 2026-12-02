import os
from datetime import datetime, timezone
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from sqlalchemy import JSON, Column, DateTime, Float, Integer, String, Text, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

import crops

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./cropdoc.db")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class CropProblem(Base):
    __tablename__ = "crop_problems"

    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False, unique=True)
    problem_type = Column(String(255), nullable=False)
    crops = Column(JSON, nullable=False)
    symptoms = Column(JSON, nullable=False)
    solution = Column(JSON, nullable=False)
    prevention = Column(Text, nullable=False)


class Diagnosis(Base):
    __tablename__ = "diagnoses"

    id = Column(Integer, primary_key=True)
    question = Column(Text, nullable=False)
    detected_crop = Column(String(100), nullable=True)
    diagnosis_name = Column(String(255), nullable=True)
    diagnosis_type = Column(String(255), nullable=True)
    score = Column(Float, nullable=True)
    matched_symptoms = Column(JSON, nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class DiagnoseRequest(BaseModel):
    text: str = Field(min_length=3, max_length=2000)
    crop: Optional[str] = None


app = FastAPI(title="CropDoc", version="1.0.0")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


def seed_database():
    db = SessionLocal()
    try:
        for item in crops.KNOWLEDGE_BASE:
            existing = db.query(CropProblem).filter(CropProblem.name == item["name"]).first()
            if existing:
                continue
            db.add(
                CropProblem(
                    name=item["name"],
                    problem_type=item["type"],
                    crops=item["crops"],
                    symptoms=item["symptoms"],
                    solution=item["solution"],
                    prevention=item["prevention"],
                )
            )
        db.commit()
    finally:
        db.close()


def load_problems():
    db = SessionLocal()
    try:
        rows = db.query(CropProblem).all()
        if not rows:
            return crops.KNOWLEDGE_BASE
        return [
            {
                "name": row.name,
                "type": row.problem_type,
                "crops": row.crops,
                "symptoms": row.symptoms,
                "solution": row.solution,
                "prevention": row.prevention,
            }
            for row in rows
        ]
    finally:
        db.close()


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    seed_database()


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    db = SessionLocal()
    try:
        recent = (
            db.query(Diagnosis)
            .order_by(Diagnosis.created_at.desc())
            .limit(6)
            .all()
        )
    finally:
        db.close()

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "crops": crops.KNOWN_CROPS,
            "recent": recent,
        },
    )


@app.post("/api/diagnose")
def diagnose(request: DiagnoseRequest):
    detected_crop = crops.detect_crop(request.text)
    if detected_crop:
        crop = detected_crop
    else:
        crop = request.crop if request.crop in crops.KNOWN_CROPS else None

    problems = load_problems()
    results = []
    normalized_text = " " + crops.normalize(request.text) + " "

    for problem in problems:
        hits = [
            keyword
            for keyword in problem["symptoms"]
            if keyword in normalized_text
        ]
        if not hits:
            continue
        score = float(len(hits))
        if crop:
            if crop in problem["crops"]:
                score += 1.5
            elif "any" not in problem["crops"]:
                score *= 0.2
        results.append((score, problem, hits))

    results.sort(key=lambda item: item[0], reverse=True)
    top_results = results[:2]
    if not top_results:
        return {
            "crop": crop,
            "diagnoses": [],
            "message": (
                f"I couldn't match that for {crop}. " if crop else ""
            ) + "Tell me more: which part is affected, what changed, and whether you see insects.",
        }

    diagnoses = []
    best_score = top_results[0][0]
    for index, (score, problem, hits) in enumerate(top_results):
        if index > 0 and score < best_score * 0.6:
            continue
        diagnoses.append(
            {
                "name": problem["name"],
                "type": problem["type"],
                "score": round(score, 1),
                "matched_symptoms": hits,
                "solution": problem["solution"],
                "prevention": problem["prevention"],
                "likelihood": "Most likely" if index == 0 else "Also possible",
            }
        )

    db = SessionLocal()
    try:
        db.add(
            Diagnosis(
                question=request.text,
                detected_crop=crop,
                diagnosis_name=diagnoses[0]["name"],
                diagnosis_type=diagnoses[0]["type"],
                score=diagnoses[0]["score"],
                matched_symptoms=diagnoses[0]["matched_symptoms"],
            )
        )
        db.commit()
    finally:
        db.close()

    return {"crop": crop, "diagnoses": diagnoses}


@app.get("/api/history")
def history(limit: int = 20):
    limit = min(max(limit, 1), 100)
    db = SessionLocal()
    try:
        rows = db.query(Diagnosis).order_by(Diagnosis.created_at.desc()).limit(limit).all()
        return [
            {
                "id": row.id,
                "question": row.question,
                "crop": row.detected_crop,
                "diagnosis": row.diagnosis_name,
                "type": row.diagnosis_type,
                "score": row.score,
                "matched_symptoms": row.matched_symptoms,
                "created_at": row.created_at.isoformat(),
            }
            for row in rows
        ]
    finally:
        db.close()
