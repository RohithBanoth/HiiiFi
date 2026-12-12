from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .auth import router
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


app.include_router(router)


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    # FastAPI's default validation details may include sensitive input.
    messages = {
        "email": "Enter a valid email address.",
        "username": "Use 3-32 letters, numbers or underscores.",
        "otp": "Enter six digits.",
        "answers": "Choose three different questions and enter all answers.",
        "password": "Use 8-128 characters with uppercase, lowercase, number and symbol.",
        "verification_token": "Verify your email again.",
    }
    error = exc.errors()[0]
    location = error["loc"]
    field = location[1] if len(location) > 1 else None
    detail = messages.get(field, "Check your names, password match and three distinct questions.")
    return JSONResponse({"detail": detail}, status_code=422)


@app.exception_handler(IntegrityError)
async def conflict(request, exc):
    return JSONResponse({"detail": "Account details conflict. Try another username."}, status_code=409)


@app.exception_handler(SQLAlchemyError)
async def database_error(request, exc):
    return JSONResponse({"detail": "Database unavailable."}, status_code=503)
