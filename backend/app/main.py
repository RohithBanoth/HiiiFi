from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .database import get_db

app = FastAPI(title="HiiiFi Messenger")


@app.get("/health")
def health():
    return {"app": app.title, "status": "ok"}


@app.get("/health/db")
def database_health(db: Session = Depends(get_db, scope="function")):
    try:
        db.scalar(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(503, "Database unavailable") from None
    return {"status": "ok"}
