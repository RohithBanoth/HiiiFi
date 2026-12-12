import hmac

from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

password_hash = PasswordHash((Argon2Hasher(),))


def digest(secret: bytes, purpose: str, value: str) -> str:
    return hmac.digest(secret, f"{purpose}:{value}".encode(), "sha256").hex()
