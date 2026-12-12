from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import otp_service
from .database import get_db
from .models import User, SecurityAnswer
from .schemas import QUESTIONS, EmailRequest, Message, Proof, Question, Signup, VerifyRequest
from .security import password_hash

router = APIRouter(prefix="/auth")
Database = Annotated[Session, Depends(get_db, scope="function")]


@router.get("/security-questions")
def questions() -> list[Question]:
    return [Question(id=key, text=value) for key, value in QUESTIONS.items()]


@router.post("/send-otp")
def send_otp(data: EmailRequest, request: Request, db: Database) -> Message:
    with db.begin():
        otp_service.issue(db, data.email, request.client.host if request.client else "unknown")
    return Message(message="If eligible, a code will arrive by email. Check spam or retry in a minute.")


@router.post("/verify-otp")
def verify_otp(data: VerifyRequest, db: Database) -> Proof:
    with db.begin():
        token = otp_service.verify(db, data.email, data.otp)
    # Report failure after committing the attempt counter.
    if not token:
        raise HTTPException(400, "Code invalid or expired. Request another if needed.")
    return Proof(verification_token=token)


@router.post("/signup", status_code=201)
def signup(data: Signup, db: Database) -> Message:
    with db.begin():
        proof = otp_service.require_proof(db, data.email, data.verification_token)
        if db.scalar(select(User.id).where(User.email == data.email)):
            raise HTTPException(409, "Account already exists.")
        if db.scalar(select(User.id).where(User.username == data.username)):
            raise HTTPException(409, "Username already taken.")
        user = User(
            email=data.email, username=data.username, first_name=data.first_name,
            last_name=data.last_name, password_hash=password_hash.hash(data.password),
            is_email_verified=True,
        )
        db.add(user)
        db.flush()
        for item in data.answers:
            db.add(SecurityAnswer(user_id=user.id, question_id=item.question_id,
                                  answer_hash=password_hash.hash(item.answer)))
        proof.consumed_at = otp_service.now()
    return Message(message="Account created successfully.")
