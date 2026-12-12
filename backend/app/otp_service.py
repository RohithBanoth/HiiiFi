import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import func, select

from . import email_service
from .models import EmailVerification as Challenge, User
from .security import digest


def now():
    return datetime.now(timezone.utc)


def keyed(label, value):
    key = os.getenv("OTP_HMAC_SECRET", "").encode()
    if len(key) < 32:
        raise HTTPException(503, "Verification is unavailable.")
    return digest(key, label, value)


def active(db, email):
    return db.scalar(
        select(Challenge).where(Challenge.email == email, Challenge.consumed_at.is_(None))
        .order_by(Challenge.created_at.desc()).limit(1).with_for_update()
    )


def issue(db, email, ip):
    ip_hash = keyed("ip", ip)
    # Lock in a stable order so parallel requests cannot both pass the limits.
    for key in ("ip:" + ip_hash, "email:" + email):
        db.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(key, 0))))
    current = now()
    recent = select(func.count()).select_from(Challenge).where(
        Challenge.created_at > current - timedelta(hours=1)
    )
    if db.scalar(recent.where(Challenge.ip_digest == ip_hash)) >= 20:
        return
    if db.scalar(recent.where(Challenge.email == email)) >= 5:
        return
    previous = db.scalar(select(func.max(Challenge.created_at)).where(Challenge.email == email))
    if previous and current - previous < timedelta(seconds=int(os.getenv("OTP_RESEND_COOLDOWN_SECONDS", "60"))):
        return
    old = active(db, email)
    if db.scalar(select(User.id).where(User.email == email)):
        return
    if old:
        old.consumed_at = current

    minutes = int(os.getenv("OTP_EXPIRY_MINUTES", "5"))
    code = f"{secrets.randbelow(1_000_000):06d}"
    identity = uuid4()
    record = Challenge(
        id=identity, email=email, ip_digest=ip_hash, created_at=current,
        expires_at=current + timedelta(minutes=minutes), otp_digest=keyed(str(identity), code),
    )
    db.add(record)
    db.flush()
    try:
        email_service.send_code(email, code, minutes)
    except (OSError, ValueError, KeyError):
        # Retain the attempt for throttling, but never accept an undelivered code.
        record.consumed_at = now()


def verify(db, email, otp):
    record = active(db, email)
    maximum = min(5, int(os.getenv("OTP_MAX_ATTEMPTS", "5")))
    if not record or record.verified_at or record.expires_at <= now() or record.attempt_count >= maximum:
        return None
    if not hmac.compare_digest(record.otp_digest, keyed(str(record.id), otp)):
        record.attempt_count += 1
        return None
    token = secrets.token_urlsafe(32)
    record.verified_at = now()
    record.token_digest = keyed("token", token)
    record.token_expires_at = now() + timedelta(minutes=int(os.getenv("VERIFICATION_TOKEN_EXPIRY_MINUTES", "15")))
    return token


def require_proof(db, email, token):
    record = active(db, email)
    if (not record or not record.verified_at or not record.token_expires_at
            or record.token_expires_at <= now() or not record.token_digest
            or not hmac.compare_digest(record.token_digest, keyed("token", token))):
        raise HTTPException(400, "Verify your email again.")
    return record
