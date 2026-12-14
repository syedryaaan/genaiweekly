from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app import config as c
from app.assessment import run_assessment
from app.core.rag_pipeline import answer, evidence
from app.database.chroma_store import stats
from app.ingestion.ingest import ingest
from app.questions import QUESTIONS
from app.schemas.response import (
    Answer,
    Health,
    Index,
    Ingestion,
    Question,
    Result,
    Stats,
)

app = FastAPI(title="University Academic & Hostel Policy Advisor")


@app.exception_handler(c.Failure)
async def expected(request: Request, exc: c.Failure):
    return JSONResponse(status_code=exc.status, content={"detail": str(exc)})


@app.exception_handler(Exception)
async def unexpected(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": "Processing failed. Check local configuration."},
    )


@app.get("/health", response_model=Health)
def health():
    return {"status": "ok"}


@app.get("/stats", response_model=Stats)
def statistics():
    return stats()


@app.post("/ask", response_model=Answer)
def ask(item: Question):
    try:
        return {**answer(item.question), "context": evidence.get()}
    except c.Failure as exc:
        return JSONResponse(
            status_code=exc.status,
            content={"detail": str(exc), "context": evidence.get()},
        )


@app.post("/ingest", response_model=Index)
def index(item: Ingestion | None = None):
    return ingest(item.rebuild if item else False)


@app.get("/assessment", response_model=list[str])
def questions():
    return QUESTIONS


@app.post("/assessment/run", response_model=list[Result])
def assessment():
    return run_assessment()
