import asyncio
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

import httpx
import pytest
from dotenv import dotenv_values
from sqlalchemy import create_engine, func, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker
from sqlalchemy.schema import CreateSchema, DropSchema

from app import email_service, otp_service
from app.database import Base, get_db
from app.main import app
from app.models import EmailVerification as Challenge, User, SecurityAnswer
from app.security import password_hash


@pytest.fixture
def store(monkeypatch):
    # Use a newly generated schema only. Never migrate or truncate public tables.
    config = dotenv_values(".env", interpolate=False)
    url = make_url(config["DATABASE_URL"])
    assert url.host == "localhost" and url.database == "hifi_project_db"
    if config.get("DATABASE_PASSWORD"):
        url = url.set(password=config["DATABASE_PASSWORD"])
    schema = "test_" + uuid4().hex
    engine = create_engine(url, execution_options={"schema_translate_map": {None: schema}})
    with engine.begin() as conn:
        conn.execute(CreateSchema(schema))
    factory = sessionmaker(engine)
    mailbox = {}

    def session():
        with factory() as db:
            yield db

    try:
        Base.metadata.create_all(engine, checkfirst=False)
        monkeypatch.setenv("OTP_HMAC_SECRET", os.urandom(32).hex())
        monkeypatch.setattr(email_service, "send_code", lambda email, code, minutes: mailbox.update({email: code}))
        app.dependency_overrides[get_db] = session
        yield factory, mailbox
    finally:
        app.dependency_overrides.pop(get_db, None)
        with engine.begin() as conn:
            conn.execute(DropSchema(schema, cascade=True))
        engine.dispose()


def post(path, **data):
    async def send():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            return await client.post("/auth/" + path, json=data)
    return asyncio.run(send())


EMAIL = "alice@example.com"


def verified(store, email=EMAIL):
    assert post("send-otp", email=email.upper()).status_code == 200
    code = store[1][email]
    result = post("verify-otp", email=email, otp=code)
    assert result.status_code == 200
    assert post("verify-otp", email=email, otp=code).status_code == 400
    return dict(first_name="Alice", last_name="Jones", email=email, username="Alice_J",
                password="Example-Only123", confirm_password="Example-Only123",
                answers=[dict(question_id=i, answer=f"private{i}") for i in (1, 2, 3)],
                verification_token=result.json()["verification_token"])


def test_registration_and_duplicates(store):
    factory, mailbox = store
    data = verified(store)
    assert post("signup", **data).status_code == 201
    assert post("signup", **data).status_code == 400
    mailbox.clear()
    assert post("send-otp", email=EMAIL).status_code == 200 and not mailbox
    other = verified(store, "other@example.com")
    assert post("signup", **other).status_code == 409
    with factory() as db:
        user = db.scalar(select(User))
        assert user.username == "alice_j" and user.email == EMAIL and user.is_email_verified
        assert user.password_hash.startswith("$argon2id$") and password_hash.verify(data["password"], user.password_hash)
        answers = db.scalars(select(SecurityAnswer)).all()
        assert len(answers) == 3
        assert all(a.answer_hash.startswith("$argon2id$") and password_hash.verify(f"private{a.question_id}", a.answer_hash) for a in answers)
        record = db.scalar(select(Challenge).where(Challenge.email == EMAIL))
        assert record.consumed_at and record.token_digest != data["verification_token"] and len(record.otp_digest) == 64


def test_invalid_inputs(store):
    assert post("send-otp", email="invalid").status_code == 422
    data = verified(store)
    for fields in [
        dict(username="!"), dict(first_name=" "), dict(confirm_password="different"),
        dict(password="short", confirm_password="short"), dict(answers=[]),
        dict(answers=[data["answers"][0]] * 3),
        dict(answers=[*data["answers"][:2], dict(question_id=999, answer="private")]),
        dict(answers=[*data["answers"][:2], dict(question_id=3, answer=" ")]),
    ]:
        r = post("signup", **(data | fields))
        assert r.status_code == 422 and "Example-Only" not in r.text and "private" not in r.text
    missing = data.copy()
    del missing["verification_token"]
    assert post("signup", **missing).status_code == 422
    for fields in [dict(email="unknown@example.com"), dict(verification_token="fake")]:
        assert post("signup", **(data | fields)).status_code == 400
    with store[0].begin() as db:
        db.scalar(select(Challenge)).token_expires_at = otp_service.now() - timedelta(seconds=1)
    assert post("signup", **data).status_code == 400


def test_cooldown_attempts_and_expiry(store, monkeypatch):
    factory, mailbox = store
    current = otp_service.now()
    monkeypatch.setattr(otp_service, "now", lambda: current)
    for _ in range(2):
        post("send-otp", email=EMAIL)
    with factory() as db:
        assert db.scalar(select(func.count()).select_from(Challenge)) == 1
    code = mailbox[EMAIL]
    wrong = "000000" if code != "000000" else "999999"
    for _ in range(5):
        assert post("verify-otp", email=EMAIL, otp=wrong).status_code == 400
    assert post("verify-otp", email=EMAIL, otp=code).status_code == 400
    current += timedelta(seconds=61)
    post("send-otp", email=EMAIL)
    current += timedelta(minutes=6)
    assert post("verify-otp", email=EMAIL, otp=mailbox[EMAIL]).status_code == 400


def test_replacement_and_limits(store, monkeypatch):
    current = otp_service.now()
    monkeypatch.setattr(otp_service, "now", lambda: current)
    data = verified(store)
    for _ in range(6):
        current += timedelta(seconds=61)
        post("send-otp", email=EMAIL)
    assert post("signup", **data).status_code == 400
    with store[0]() as db:
        assert db.scalar(select(func.count()).select_from(Challenge)) == 5
    for i in range(17):
        post("send-otp", email=f"user{i}@example.com")
    with store[0]() as db:
        assert db.scalar(select(func.count()).select_from(Challenge)) == 20


def test_parallel_and_rollback(store):
    factory, _ = store
    data = verified(store)
    with patch("app.auth.password_hash.hash", side_effect=["hash", RuntimeError("simulated")]):
        with pytest.raises(RuntimeError):
            post("signup", **data)
    with factory() as db:
        assert not db.scalar(select(User)) and not db.scalar(select(SecurityAnswer))
        assert db.scalar(select(Challenge)).consumed_at is None
    with ThreadPoolExecutor(2) as pool:
        statuses = list(pool.map(lambda _: post("signup", **data).status_code, range(2)))
    assert sorted(statuses) == [201, 400]


def test_smtp_error(store):
    with patch("app.email_service.send_code", side_effect=OSError("sensitive")):
        r = post("send-otp", email=EMAIL)
    assert r.status_code == 200 and "sensitive" not in r.text
    with store[0]() as db:
        assert db.scalar(select(Challenge)).consumed_at


def test_duplicate_email_after_proof(store):
    data = verified(store)
    with store[0].begin() as db:
        db.add(User(email=EMAIL, username="existing", first_name="A", last_name="B",
                    password_hash="fixture", is_email_verified=True))
    assert post("signup", **data).status_code == 409
    with store[0]() as db:
        assert db.scalar(select(Challenge)).consumed_at is None
        assert db.scalar(select(func.count()).select_from(User)) == 1


def test_password_boundary_and_replacement(store, monkeypatch):
    current = otp_service.now()
    monkeypatch.setattr(otp_service, "now", lambda: current)
    post("send-otp", email=EMAIL)
    previous = store[1][EMAIL]
    current += timedelta(seconds=61)
    data = verified(store)
    with store[0]() as db:
        first = db.scalar(select(Challenge).order_by(Challenge.created_at))
        assert first.consumed_at and previous != first.otp_digest
    for password in ("Aa1!abc", "aaaaaaaaaaa", "A" * 129):
        assert post("signup", **(data | dict(password=password, confirm_password=password))).status_code == 422
    assert post("signup", **(data | dict(password="Aa1!abcd", confirm_password="Aa1!abcd"))).status_code == 201


def test_parallel_username_collision(store):
    first = verified(store)
    second = verified(store, "another@example.com")
    with ThreadPoolExecutor(2) as pool:
        statuses = list(pool.map(lambda data: post("signup", **data).status_code, [first, second]))
    assert sorted(statuses) == [201, 409]
    with store[0]() as db:
        assert db.scalar(select(func.count()).select_from(User)) == 1
        assert db.scalar(select(func.count()).select_from(SecurityAnswer)) == 3
        assert db.scalar(select(func.count()).select_from(Challenge).where(Challenge.consumed_at.is_(None))) == 1
