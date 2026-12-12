# Low-level design

Public JSON endpoints under /auth. No session or JWT is issued.

| Method and path | Input | Success |
|---|---|---|
| GET /security-questions | none | 200 array of id and text |
| POST /send-otp | email | 200 generic message |
| POST /verify-otp | email, otp | 200 verification_token |
| POST /signup | first_name, last_name, username, email, password, confirm_password, verification_token, answers (question_id and answer) | 201 message |

```mermaid
erDiagram
    USERS ||--|{ USER_SECURITY_ANSWERS : owns
    USERS {
      bigint id PK
      string first_name
      string last_name
      string username UK
      string email UK
      string password_hash
      boolean is_email_verified
      timestamptz created_at
    }
    USER_SECURITY_ANSWERS {
      bigint id PK
      bigint user_id FK
      int question_id
      string answer_hash
      timestamptz created_at
    }
    EMAIL_VERIFICATIONS {
      uuid id PK
      string email
      string ip_digest
      string otp_digest
      timestamptz expires_at
      int attempt_count
      timestamptz verified_at
      string token_digest
      timestamptz token_expires_at
      timestamptz consumed_at
      timestamptz created_at
    }
```

Verification precedes user creation and links by normalized email. Unique user/question pairs prevent duplicate answers. Index email and IP digest with creation time for rolling counts.

```mermaid
sequenceDiagram
    React->>API: Send email
    API->>DB: Lock IP and email, check limits and eligibility
    API->>DB: Cancel active challenge and insert keyed digest
    API->>Gmail: Send code over TLS
    API-->>React: Generic acknowledgement
```

```mermaid
sequenceDiagram
    React->>API: Verify email and six digits
    API->>DB: Lock latest active challenge
    alt Incorrect
        API->>DB: Commit failed attempt
        API-->>React: Generic error
    else Valid
        API->>DB: Set verified time and token digest
        API-->>React: Single-use token
    end
```

```mermaid
sequenceDiagram
    React->>API: Submit form and token
    API->>DB: Lock row, validate proof and check duplicates
    API->>API: Hash password and each answer
    API->>DB: Insert user and answers, consume token
    alt Constraint violation
        DB-->>API: Rollback
        API-->>React: Conflict
    else Commit
        API-->>React: 201 then Sign In placeholder
    end
```

## Runtime responsibilities

| File | Responsibility |
|---|---|
| backend/app/main.py | Register the router and sanitize validation, integrity and database errors |
| backend/app/database.py | Existing get_db session lifecycle and engine |
| backend/app/models.py | User, EmailVerification and SecurityAnswer mapped to PostgreSQL |
| backend/app/schemas.py | EmailRequest.normalize, Signup.validate_signup, answer constraints, stable QUESTIONS catalogue and response models |
| backend/app/auth.py | questions, send_otp, verify_otp and signup route handlers and transaction boundaries |
| backend/app/otp_service.py | issue serializes sends, active locks a live record, verify counts failures and creates proof, require_proof validates it |
| backend/app/security.py | digest uses HMAC-SHA256 with purpose separation. password_hash uses Argon2id |
| backend/app/email_service.py | send_code uses authenticated Gmail STARTTLS with a ten-second socket timeout |
| backend/alembic/env.py | Imports app.models so revision a3658001bafc can be checked against Base.metadata |
| frontend/src/main.jsx | Signup owns form state. run handles requests, submit assembles registration data and App routes to #signin |
| frontend/src/api.js | auth sends JSON and surfaces safe server messages |

The issue transaction takes PostgreSQL advisory locks in IP then email order. Received IPs are stored as HMAC digests. Sending holds these locks during SMTP. Failed delivery consumes the challenge and counts towards limits. Ineligible, suppressed and failed sends return identical text. SMTP timing may differ. The UI never treats an acknowledgement as proof of delivery.

Code digests include the challenge UUID. Constant-time comparison protects both checks. Incorrect attempts commit before returning 400. The opaque proof uses 32 random bytes, stays in React memory and is compared only on the normalized email row. No plaintext secrets in responses except the proof returned once. POST bodies must be excluded from infrastructure logs.

Invalid fields return 422, invalid codes or proofs 400, duplicate accounts 409, database outages 503. The database enforces uniqueness after prechecks. Any registration exception aborts the transaction. All timestamps are timezone aware. No application table is dropped on upgrade.

## Local setup

From backend run `.\venv\Scripts\python.exe -m alembic upgrade head`. Keep the existing local database and JWT settings. Copy missing settings from .env.example. Use an independent, locally generated OTP_HMAC_SECRET of at least 32 random bytes. Set SMTP_USER and SMTP_FROM_EMAIL to the Gmail sender, SMTP_PASSWORD to its app password, SMTP_HOST to smtp.gmail.com and SMTP_PORT to 587. Restart FastAPI after editing .env. Never check this file into Git. Proxy /auth and /health to FastAPI in production.
