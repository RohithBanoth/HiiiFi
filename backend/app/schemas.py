import re
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator, model_validator

QUESTIONS = {
    1: "What was the name of your first school?",
    2: "What was the name of your first pet?",
    3: "Which town did you first visit on holiday?",
    4: "What was your childhood nickname?",
    5: "What was your favorite childhood book?",
    6: "What was the first concert you attended?",
}

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]


class EmailRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr = Field(max_length=254)

    @field_validator("email", mode="before")
    @classmethod
    def normalize(cls, value):
        if not isinstance(value, str) or len(value) > 254 or "<" in value:
            raise ValueError("Invalid email")
        return value.strip().lower()


class VerifyRequest(EmailRequest):
    otp: str = Field(pattern=r"^[0-9]{6}$")


class Answer(BaseModel):
    question_id: int = Field(strict=True)
    answer: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=128)]


class Signup(EmailRequest):
    first_name: Name
    last_name: Name
    username: Annotated[str, StringConstraints(strip_whitespace=True, pattern="^[a-zA-Z0-9_]{3,32}$")]
    password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(max_length=128)
    verification_token: str = Field(min_length=1, max_length=128)
    answers: list[Answer] = Field(min_length=3, max_length=3)

    @model_validator(mode="after")
    def validate_signup(self):
        self.username = self.username.lower()
        if self.password != self.confirm_password:
            raise ValueError("Passwords must match")
        if not all(re.search(p, self.password) for p in ("[A-Z]", "[a-z]", "[0-9]", r"[^A-Za-z0-9\s]")):
            raise ValueError("Password needs uppercase, lowercase, number and symbol")
        ids = {item.question_id for item in self.answers}
        if len(ids) != 3 or not ids.issubset(QUESTIONS):
            raise ValueError("Choose three different questions")
        return self


class Question(BaseModel):
    id: int
    text: str


class Message(BaseModel):
    message: str


class Proof(BaseModel):
    verification_token: str
