# HiiiFi Sign Up code walkthrough

**Snapshot** · Local working tree on `feature/signup` · 12 December 2026

This guide follows the uncommitted implementation. Paths start at the repository root. Lines are one-based and inclusive. Click a source link or open the file in VS Code and press **Ctrl+G** to jump to its first line. Each excerpt reproduces the indicated lines, including indentation. An inline expression or callback has no separate function name. Its enclosing component is identified instead.

## Demonstration route

Start with the distinction between **proof of email ownership** and **account creation**. The first two POST requests change verification state. Only the third can create a user. A verification token is not a login session.

```mermaid
sequenceDiagram
    participant UI as React
    participant API as FastAPI
    participant DB as PostgreSQL
    participant Mail as Gmail
    UI->>API: GET /auth/security-questions
    API-->>UI: Six ID and text pairs
    UI->>API: POST /auth/send-otp
    API->>DB: Lock, check limits and flush challenge
    opt Eligible
        API->>Mail: Send code over STARTTLS
    end
    API-->>UI: Generic acknowledgement
    UI->>API: POST /auth/verify-otp
    API->>DB: Lock challenge and validate digest
    alt Valid code
        API->>DB: Commit proof digest and deadline
        API-->>UI: Opaque proof
    else Wrong six-digit code on a live challenge
        API->>DB: Commit incremented attempt count
        API-->>UI: HTTP 400
    end
    UI->>API: POST /auth/signup
    API->>DB: Lock proof, check email then username
    API->>DB: Flush user, add answers and consume proof
    alt Committed
        API-->>UI: HTTP 201
        UI->>UI: Render confirmation on #signin
    else Unique constraint conflict
        API->>DB: Roll back
        API-->>UI: HTTP 409
    end
```

**Presentation order.** The sections follow the requested numbering. At runtime 13 runs on mount, 14 spans validation and persistence, and 17 precedes 16 during registration. Sections 15–22 describe one HTTP request.

**Safe demonstration.** Start the two processes in separate PowerShell terminals from the repository root using the existing environment and migrated local database.

```powershell
cd backend
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

```powershell
cd frontend
npm.cmd run dev
```

Open the URL Vite prints. Share only the request path, method and status. Keep request bodies, verification responses, local variables, the inbox and environment files off screen. A real submission sends email and can create a permanent account. Prefer the isolated tests for repeat demos.

## Workflow index

1. [Startup and router registration](#step-1)
2. [Automatic username suggestion](#step-2)
3. [Send OTP button](#step-3)
4. [OTP request and email validation](#step-4)
5. [OTP generation and eligibility](#step-5)
6. [OTP digest and database storage](#step-6)
7. [Gmail SMTP delivery](#step-7)
8. [Verify OTP button](#step-8)
9. [OTP validation, expiration and attempts](#step-9)
10. [Verification token and email binding](#step-10)
11. [Password strength](#step-11)
12. [Password confirmation](#step-12)
13. [Security question retrieval](#step-13)
14. [Private answer validation and hashing](#step-14)
15. [Create Account and verification proof](#step-15)
16. [Duplicate username](#step-16)
17. [Duplicate email](#step-17)
18. [Password hashing](#step-18)
19. [Creating the user](#step-19)
20. [Creating the three answer records](#step-20)
21. [Commit, rollback and concurrency](#step-21)
22. [Account creation success message](#step-22)
23. [Navigation to Sign In](#step-23)

<a id="step-1"></a>

## 1. Startup and router registration

**User action** — Start both servers and open the Vite URL.

**import router** · [backend/app/main.py lines 9–12](../../../backend/app/main.py#L9-L12)

```python
from .auth import router
from .database import get_db

app = FastAPI(title="HiiiFi Messenger")
```

**module registration** · [backend/app/main.py lines 29](../../../backend/app/main.py#L29)

```python
app.include_router(router)
```

- module configuration · [backend/app/auth.py lines 13–14](../../../backend/app/auth.py#L13-L14)
- HTML entry · [frontend/index.html lines 9–10](../../../frontend/index.html#L9-L10)
- React entry · [frontend/src/main.jsx lines 173](../../../frontend/src/main.jsx#L173)
- App · [frontend/src/main.jsx lines 144–171](../../../frontend/src/main.jsx#L144-L171)
- Signup · [frontend/src/main.jsx lines 6–142](../../../frontend/src/main.jsx#L6-L142)
- configuration · [backend/app/database.py lines 11–34](../../../backend/app/database.py#L11-L34)

**How it works and why** — Uvicorn resolves app.main:app. Importing auth builds the /auth router and its route decorators. Database configuration builds an engine and session factory. FastAPI includes the router once during import. The HTML module mounts App into root. App renders Signup unless the hash is #signin. These are two independent startup paths.

**Next** — Signup mounts and its first effect requests questions (13).

**Database** — None during router registration

**Verify** — Open http://127.0.0.1:8000/docs and find four /auth paths. GET /health confirms API startup. GET /health/db separately probes the database.

<a id="step-2"></a>

## 2. Automatic username suggestion

**User action** — Type both names, edit Username, then change a name.

**Signup** · [frontend/src/main.jsx lines 32–33](../../../frontend/src/main.jsx#L32-L33)

```jsx
  const suggestion = names.map(s => s.trim()).filter(Boolean).join('_').toLowerCase()
    .replace(/[^a-z0-9_]/g, '').slice(0, 32)
```

**Signup username onChange** · [frontend/src/main.jsx lines 89–91](../../../frontend/src/main.jsx#L89-L91)

```jsx
        <input placeholder="Choose your username" autoComplete="username" required pattern="[a-zA-Z0-9_]{3,32}" maxLength={32}
          title="3-32 letters, numbers or underscores" value={manual ?? suggestion}
          onChange={e => setManual(e.target.value.toLowerCase())}/>
```

- Signup state · [frontend/src/main.jsx lines 9–10](../../../frontend/src/main.jsx#L9-L10)
- name onChange · [frontend/src/main.jsx lines 83–86](../../../frontend/src/main.jsx#L83-L86)
- Signup · [backend/app/schemas.py lines 42](../../../backend/app/schemas.py#L42)
- Signup.validate_signup · [backend/app/schemas.py lines 50](../../../backend/app/schemas.py#L50)

**How it works and why** — Each name edit schedules a render. The expression trims the names, removes empty parts, joins them with an underscore, lowercases, strips unsupported characters and caps length at 32. The nullish fallback uses the suggestion until the first manual edit. Even clearing the field counts as an edit. The pattern and server schema enforce 3–32 characters. The suggestion does not reserve a name.

**Next** — submit inside Signup uses the selected value on submission. The server checks availability later.

**Database** — None yet

**Verify** — Use Alex and Lee. Observe alex_lee, edit it, then change Lee. The edit survives and no username lookup appears in Network.

<a id="step-3"></a>

## 3. Send OTP button

**User action** — Enter an email and click Send OTP.

**Signup inline onClick** · [frontend/src/main.jsx lines 102–104](../../../frontend/src/main.jsx#L102-L104)

```jsx
        <button type="button" disabled={!email || !!wait || !!token} onClick={() => run('send-otp', { email })}>
          {token ? 'Verified' : pending === 'send-otp' ? 'Sending…' : wait ? 'Resend ' + wait + 's' : 'Send OTP'}
        </button>
```

**run inside Signup** · [frontend/src/main.jsx lines 38–49](../../../frontend/src/main.jsx#L38-L49)

```jsx
  async function run(action, body) {
    if (busy) return
    setError('')
    setEmailError('')
    setNotice('')
    setPending(action)
    try {
      const data = await auth(action, body)
      if (action === 'send-otp') {
        setWait(60)
        setOtp('')
        setNotice(data.message)
```

- cooldown effect · [frontend/src/main.jsx lines 26–30](../../../frontend/src/main.jsx#L26-L30)
- disabled fieldset · [frontend/src/main.jsx lines 81](../../../frontend/src/main.jsx#L81)
- email onChange · [frontend/src/main.jsx lines 94–99](../../../frontend/src/main.jsx#L94-L99)
- status and error · [frontend/src/main.jsx lines 114–115](../../../frontend/src/main.jsx#L114-L115)

**How it works and why** — The button is type button so it skips form submission and native form validation. Empty email, an active countdown or an existing token disables it. run clears old messages and marks the request pending. A successful HTTP response starts a local 60-second countdown even if delivery was suppressed. Editing the email clears the timer and proof only in the browser.

**Next** — run awaits auth in api.js (4).

**Database** — No direct database access

**Verify** — Watch Sending and Resend in the UI. Inspect only the method and status in Network. A 200 alone cannot establish delivery.

<a id="step-4"></a>

## 4. OTP request and email validation

**User action** — Click Send OTP with a valid address, then try an invalid one.

**auth** · [frontend/src/api.js lines 1–10](../../../frontend/src/api.js#L1-L10)

```js
export async function auth(path, body) {
  const response = await fetch('/auth/' + path, body && {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(data.detail || 'Service unavailable. Please retry.')
  return data
}
```

**EmailRequest.normalize** · [backend/app/schemas.py lines 18–27](../../../backend/app/schemas.py#L18-L27)

```python
class EmailRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr = Field(max_length=254)

    @field_validator("email", mode="before")
    @classmethod
    def normalize(cls, value):
        if not isinstance(value, str) or len(value) > 254 or "<" in value:
            raise ValueError("Invalid email")
        return value.strip().lower()
```

- Vite server proxy · [frontend/vite.config.js lines 6–8](../../../frontend/vite.config.js#L6-L8)
- send_otp · [backend/app/auth.py lines 22–26](../../../backend/app/auth.py#L22-L26)
- validation_error · [backend/app/main.py lines 32–47](../../../backend/app/main.py#L32-L47)
- get_db · [backend/app/database.py lines 41–43](../../../backend/app/database.py#L41-L43)

**How it works and why** — auth builds a JSON POST to /auth/send-otp. Vite forwards /auth to port 8000. FastAPI constructs EmailRequest before invoking the handler. Its before-validator rejects nonstrings, overlong input and angle-bracket display-name syntax containing <. It strips whitespace and lowercases. EmailStr validates the result. Extra top-level fields are forbidden. A failed validation returns a sanitized 422 without echoing input.

**Next** — send_otp starts a transaction and calls otp_service.issue with the normalized email and client host or unknown.

**Database** — No writes during validation

**Verify** — In Swagger inspect EmailRequest. test_invalid_inputs exercises malformed email without sending mail.

<a id="step-5"></a>

## 5. OTP generation and eligibility

**User action** — Request a code for an eligible address.

**issue** · [backend/app/otp_service.py lines 55–57](../../../backend/app/otp_service.py#L55-L57)

```python
    minutes = int(os.getenv("OTP_EXPIRY_MINUTES", "5"))
    code = f"{secrets.randbelow(1_000_000):06d}"
    identity = uuid4()
```

**issue eligibility** · [backend/app/otp_service.py lines 33–53](../../../backend/app/otp_service.py#L33-L53)

```python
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
```

- active · [backend/app/otp_service.py lines 26–30](../../../backend/app/otp_service.py#L26-L30)
- now · [backend/app/otp_service.py lines 15–16](../../../backend/app/otp_service.py#L15-L16)

**How it works and why** — The handler serializes by keyed IP and email using transaction-scoped advisory locks. Counts cover persisted challenges from the last hour, including failed deliveries and consumed records. Limits are 20 per IP and five per email, with a configurable 60-second default cooldown. Existing users are skipped. A previous live challenge is marked consumed. secrets.randbelow selects an integer below one million. Formatting preserves leading zeros. A UUID distinguishes each challenge.

**Next** — issue constructs a Challenge and calls keyed for its code digest.

**Database** — email_verifications, users

**Verify** — Use test_cooldown_attempts_and_expiry and test_replacement_and_limits. Show query A below without revealing a code. A rejected send creates no new row.

<a id="step-6"></a>

## 6. OTP digest and database storage

**User action** — Wait for the send request to complete.

**issue** · [backend/app/otp_service.py lines 58–63](../../../backend/app/otp_service.py#L58-L63)

```python
    record = Challenge(
        id=identity, email=email, ip_digest=ip_hash, created_at=current,
        expires_at=current + timedelta(minutes=minutes), otp_digest=keyed(str(identity), code),
    )
    db.add(record)
    db.flush()
```

**digest** · [backend/app/security.py lines 9–10](../../../backend/app/security.py#L9-L10)

```python
def digest(secret: bytes, purpose: str, value: str) -> str:
    return hmac.digest(secret, f"{purpose}:{value}".encode(), "sha256").hex()
```

- keyed · [backend/app/otp_service.py lines 19–23](../../../backend/app/otp_service.py#L19-L23)
- Challenge alias · [backend/app/otp_service.py lines 11](../../../backend/app/otp_service.py#L11)
- EmailVerification · [backend/app/models.py lines 26–42](../../../backend/app/models.py#L26-L42)

**How it works and why** — Challenge is the EmailVerification model. keyed requires a secret of at least 32 bytes and uses the UUID as a purpose label. digest computes HMAC-SHA256 of the label and code, returning hexadecimal text. The IP uses a separate ip label. The record carries an expiration time, a zero attempt count on insert and no raw code. flush sends pending SQL within the open transaction. It does not commit.

**Next** — issue calls email_service.send_code while the transaction is still open.

**Database** — email_verifications

**Verify** — Query A shows a digest length of 64 and the expiry interval after commit. Inspect model fields rather than displaying digests.

<a id="step-7"></a>

## 7. Gmail SMTP delivery

**User action** — Check the mailbox after clicking Send OTP.

**send_code** · [backend/app/email_service.py lines 17–20](../../../backend/app/email_service.py#L17-L20)

```python
    with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.environ["SMTP_PORT"]), timeout=10) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        smtp.login(user, password.replace(" ", ""))
        smtp.send_message(message)
```

**issue** · [backend/app/otp_service.py lines 64–68](../../../backend/app/otp_service.py#L64-L68)

```python
    try:
        email_service.send_code(email, code, minutes)
    except (OSError, ValueError, KeyError):
        # Retain the attempt for throttling, but never accept an undelivered code.
        record.consumed_at = now()
```

- send_code message · [backend/app/email_service.py lines 7–16](../../../backend/app/email_service.py#L7-L16)
- send_otp · [backend/app/auth.py lines 22–26](../../../backend/app/auth.py#L22-L26)

**How it works and why** — The message carries the code and lifetime to the recipient. The SMTP client reads host and port from configuration, uses a ten-second socket timeout, upgrades to TLS with a default SSL context, authenticates and sends. Spaces are removed from the app password. Handled SMTP or configuration errors mark the attempt consumed. Ineligible requests and handled failures share the same generic response. SMTP delivery and PostgreSQL commit are separate operations.

**Next** — The send_otp transaction exits and run inside Signup displays the generic message.

**Database** — email_verifications

**Verify** — Check inbox privately. test_smtp_error checks a failed delivery without contacting Gmail. Never project an inbox, credentials or a code.

<a id="step-8"></a>

## 8. Verify OTP button

**User action** — Type the six digits and click Verify OTP.

**Signup inline handlers** · [frontend/src/main.jsx lines 105–113](../../../frontend/src/main.jsx#L105-L113)

```jsx
        {!token && <div className="row">
        <label>Enter 6-digit OTP
          <input inputMode="numeric" autoComplete="one-time-code" placeholder="000000" maxLength={6}
            value={otp} onChange={e => setOtp(e.target.value.replace(/\D/g, ''))}/>
        </label>
        <button type="button" disabled={otp.length !== 6 || !email} onClick={() => run('verify-otp', { email, otp })}>
          {pending === 'verify-otp' ? 'Verifying…' : 'Verify OTP'}
        </button>
      </div>}
```

**run inside Signup** · [frontend/src/main.jsx lines 50–53](../../../frontend/src/main.jsx#L50-L53)

```jsx
      } else if (action === 'verify-otp') {
        setToken(data.verification_token)
        setOtp('')
        setNotice('Email verified.')
```

- auth · [frontend/src/api.js lines 1–10](../../../frontend/src/api.js#L1-L10)
- VerifyRequest · [backend/app/schemas.py lines 30–31](../../../backend/app/schemas.py#L30-L31)
- verify_otp · [backend/app/auth.py lines 29–36](../../../backend/app/auth.py#L29-L36)

**How it works and why** — The controlled input removes nondigits and preserves leading zeros as text. The button requires six characters and an email. The API also enforces exactly six ASCII digits. The request contains only email and otp. Busy state prevents another normal click during the request.

**Next** — verify_otp enters db.begin and calls otp_service.verify.

**Database** — email_verifications

**Verify** — Confirm POST /auth/verify-otp in Network. A malformed body returns 422 before the route runs.

<a id="step-9"></a>

## 9. OTP validation, expiration and attempts

**User action** — Submit a wrong code or try a stale one in an isolated test.

**verify** · [backend/app/otp_service.py lines 71–78](../../../backend/app/otp_service.py#L71-L78)

```python
def verify(db, email, otp):
    record = active(db, email)
    maximum = min(5, int(os.getenv("OTP_MAX_ATTEMPTS", "5")))
    if not record or record.verified_at or record.expires_at <= now() or record.attempt_count >= maximum:
        return None
    if not hmac.compare_digest(record.otp_digest, keyed(str(record.id), otp)):
        record.attempt_count += 1
        return None
```

**active** · [backend/app/otp_service.py lines 26–30](../../../backend/app/otp_service.py#L26-L30)

```python
def active(db, email):
    return db.scalar(
        select(Challenge).where(Challenge.email == email, Challenge.consumed_at.is_(None))
        .order_by(Challenge.created_at.desc()).limit(1).with_for_update()
    )
```

- verify_otp · [backend/app/auth.py lines 29–36](../../../backend/app/auth.py#L29-L36)

**How it works and why** — active selects the newest unconsumed row for this email and locks it FOR UPDATE. verify rejects missing, already verified, expired or exhausted records. It caps the configured maximum at five. compare_digest checks a newly computed keyed digest. A wrong well-formed code increments the counter. Returning None lets the transaction commit the increment before HTTP 400 is raised outside the block.

**Next** — On success verify continues at line 79. On failure auth throws in the browser and run shows an email error.

**Database** — email_verifications

**Verify** — Query A shows attempts and expiry. test_cooldown_attempts_and_expiry verifies lockout and expiry without waiting five minutes.

<a id="step-10"></a>

## 10. Verification token and email binding

**User action** — Submit the correct code, then observe Email verified.

**verify** · [backend/app/otp_service.py lines 79–83](../../../backend/app/otp_service.py#L79-L83)

```python
    token = secrets.token_urlsafe(32)
    record.verified_at = now()
    record.token_digest = keyed("token", token)
    record.token_expires_at = now() + timedelta(minutes=int(os.getenv("VERIFICATION_TOKEN_EXPIRY_MINUTES", "15")))
    return token
```

**require_proof** · [backend/app/otp_service.py lines 86–92](../../../backend/app/otp_service.py#L86-L92)

```python
def require_proof(db, email, token):
    record = active(db, email)
    if (not record or not record.verified_at or not record.token_expires_at
            or record.token_expires_at <= now() or not record.token_digest
            or not hmac.compare_digest(record.token_digest, keyed("token", token))):
        raise HTTPException(400, "Verify your email again.")
    return record
```

- verify_otp · [backend/app/auth.py lines 36](../../../backend/app/auth.py#L36)
- run inside Signup · [frontend/src/main.jsx lines 50–53](../../../frontend/src/main.jsx#L50-L53)
- email onChange · [frontend/src/main.jsx lines 94–99](../../../frontend/src/main.jsx#L94-L99)
- run inside Signup failure · [frontend/src/main.jsx lines 55–61](../../../frontend/src/main.jsx#L55-L61)

**How it works and why** — The service generates 32 random bytes encoded as URL-safe text. It records verification time, a token-purpose HMAC and a default 15-minute deadline. verified_at prevents a second OTP exchange. Proof carries the raw token to React state, which is cleared on email edits or reload. This opaque proof grants registration only. Later require_proof locks the row for the submitted email, checks verification and token expiry and compares digests. A consumed row cannot be selected.

**Next** — The user finishes the form. signup calls require_proof before duplicate checks.

**Database** — email_verifications

**Verify** — Query A shows verified_at and token_expires_at. Change email and observe the OTP controls return. Never show the verification response body.

<a id="step-11"></a>

## 11. Password strength

**User action** — Type a password and watch the meter.

**Signup score** · [frontend/src/main.jsx lines 34–35](../../../frontend/src/main.jsx#L34-L35)

```jsx
  const score = [password.length >= 8, /[A-Z]/.test(password), /[a-z]/.test(password),
    /[0-9]/.test(password), /[^A-Za-z0-9\s]/.test(password)].filter(Boolean).length
```

**Signup.validate_signup** · [backend/app/schemas.py lines 53–54](../../../backend/app/schemas.py#L53-L54)

```python
        if not all(re.search(p, self.password) for p in ("[A-Z]", "[a-z]", "[0-9]", r"[^A-Za-z0-9\s]")):
            raise ValueError("Password needs uppercase, lowercase, number and symbol")
```

- password onChange and meter · [frontend/src/main.jsx lines 117–122](../../../frontend/src/main.jsx#L117-L122)
- submit · [frontend/src/main.jsx lines 67](../../../frontend/src/main.jsx#L67)
- Signup.password · [backend/app/schemas.py lines 43](../../../backend/app/schemas.py#L43)

**How it works and why** — The meter counts five checks. They are length at least eight, ASCII uppercase, ASCII lowercase, a digit and a character outside ASCII letters, digits and whitespace. All five must pass. HTML and Pydantic cap the password at 128. The meter is a checklist, not a measurement of guess resistance. The backend repeats the policy because clients can omit UI checks.

**Next** — submit checks confirmation next. On the server validate_signup checks equality before its character tests.

**Database** — None during validation

**Verify** — Watch Weak, Fair and Strong. test_password_boundary_and_replacement covers the length boundary and missing character categories.

<a id="step-12"></a>

## 12. Password confirmation

**User action** — Enter a different confirmation, then correct it.

**Signup confirmation onChange** · [frontend/src/main.jsx lines 123–125](../../../frontend/src/main.jsx#L123-L125)

```jsx
      <input aria-label="Confirm password" placeholder="Confirm password" type="password" required maxLength={128}
        autoComplete="new-password" value={confirm} onChange={e => setConfirm(e.target.value)}/>
      {confirm && confirm !== password && <small className="error">Passwords must match.</small>}
```

**Signup.validate_signup** · [backend/app/schemas.py lines 50–54](../../../backend/app/schemas.py#L50-L54)

```python
        self.username = self.username.lower()
        if self.password != self.confirm_password:
            raise ValueError("Passwords must match")
        if not all(re.search(p, self.password) for p in ("[A-Z]", "[a-z]", "[0-9]", r"[^A-Za-z0-9\s]")):
            raise ValueError("Password needs uppercase, lowercase, number and symbol")
```

- submit · [frontend/src/main.jsx lines 68](../../../frontend/src/main.jsx#L68)
- Signup fields · [backend/app/schemas.py lines 43–44](../../../backend/app/schemas.py#L43-L44)
- validation_error · [backend/app/main.py lines 43–47](../../../backend/app/main.py#L43-L47)

**How it works and why** — The UI displays a mismatch while typing a nonempty confirmation. submit blocks unequal values. The after-validator compares the two strings exactly so a client cannot submit inconsistent values. Confirmation is a request field only. A model-level error gets the generic validation fallback, not the raw ValueError text.

**Next** — In the browser submit builds FormData. On the server the character policy and question checks follow.

**Database** — None. No confirmation column exists.

**Verify** — Observe the inline warning. test_invalid_inputs checks an unequal pair returns 422 without reflecting input.

<a id="step-13"></a>

## 13. Security question retrieval

**User action** — Open the form. No click is needed.

**Signup mount effect** · [frontend/src/main.jsx lines 22–24](../../../frontend/src/main.jsx#L22-L24)

```jsx
  useEffect(() => {
    auth('security-questions').then(setQuestions).catch(() => setError('Cannot load questions. Refresh to retry.'))
  }, [])
```

**questions** · [backend/app/auth.py lines 17–19](../../../backend/app/auth.py#L17-L19)

```python
@router.get("/security-questions")
def questions() -> list[Question]:
    return [Question(id=key, text=value) for key, value in QUESTIONS.items()]
```

- auth · [frontend/src/api.js lines 1–10](../../../frontend/src/api.js#L1-L10)
- QUESTIONS · [backend/app/schemas.py lines 6–13](../../../backend/app/schemas.py#L6-L13)
- Question · [backend/app/schemas.py lines 61–63](../../../backend/app/schemas.py#L61-L63)
- options · [frontend/src/main.jsx lines 128–134](../../../frontend/src/main.jsx#L128-L134)

**How it works and why** — This happens on mount, before typing. With no body, fetch defaults to GET. questions maps the catalogue into id/text objects. setQuestions triggers a render so dropdowns show the same server-defined IDs that registration will validate. A failed load asks for refresh and an empty list disables Create Account.

**Next** — The select onChange updates selected. This is independent of the send and verify requests.

**Database** — None. The catalogue is a Python dictionary.

**Verify** — Inspect GET /auth/security-questions in Swagger. Expect six entries. Check the same labels in all three menus.

<a id="step-14"></a>

## 14. Private answer validation and hashing

**User action** — Choose three different questions and fill the masked fields.

**Signup.validate_signup** · [backend/app/schemas.py lines 55–57](../../../backend/app/schemas.py#L55-L57)

```python
        ids = {item.question_id for item in self.answers}
        if len(ids) != 3 or not ids.issubset(QUESTIONS):
            raise ValueError("Choose three different questions")
```

**signup** · [backend/app/auth.py lines 54–56](../../../backend/app/auth.py#L54-L56)

```python
        for item in data.answers:
            db.add(SecurityAnswer(user_id=user.id, question_id=item.question_id,
                                  answer_hash=password_hash.hash(item.answer)))
```

- Signup dropdown and answer inputs · [frontend/src/main.jsx lines 128–137](../../../frontend/src/main.jsx#L128-L137)
- submit · [frontend/src/main.jsx lines 73](../../../frontend/src/main.jsx#L73)
- Answer · [backend/app/schemas.py lines 34–36](../../../backend/app/schemas.py#L34-L36)
- Signup.answers · [backend/app/schemas.py lines 46](../../../backend/app/schemas.py#L46)
- password_hash configuration · [backend/app/security.py lines 6](../../../backend/app/security.py#L6)

**How it works and why** — The UI disables selected IDs in other menus. Changing an ID remounts its keyed answer input so an old answer is not carried over. submit converts IDs to numbers. Answer requires strict integers and trims answers to 1–128 characters. Signup requires exactly three items with three distinct catalogue IDs. Each answer is hashed separately after the user insert. Masking alone would offer no database protection.

**Next** — After validation FastAPI enters signup. After each hash signup stages a SecurityAnswer (20).

**Database** — user_security_answers

**Verify** — Choose a question and check its disabled state in another menu. test_invalid_inputs covers duplicates, unknown IDs and blank answers. Query B checks counts without revealing values.

<a id="step-15"></a>

## 15. Create Account and verification proof

**User action** — Complete the form and click Create Account.

**Signup.submit** · [frontend/src/main.jsx lines 64–75](../../../frontend/src/main.jsx#L64-L75)

```jsx
  function submit(event) {
    event.preventDefault()
    if (!token) return setError('Verify your email first.')
    if (score < 5) return setError('Meet all password requirements.')
    if (password !== confirm) return setError('Passwords must match.')
    const form = new FormData(event.currentTarget)
    run('signup', {
      first_name: names[0], last_name: names[1], username: manual ?? suggestion,
      email, password, confirm_password: confirm, verification_token: token,
      answers: selected.map((id, i) => ({ question_id: Number(id), answer: form.get('answer' + i) })),
    })
  }
```

**signup** · [backend/app/auth.py lines 39–42](../../../backend/app/auth.py#L39-L42)

```python
@router.post("/signup", status_code=201)
def signup(data: Signup, db: Database) -> Message:
    with db.begin():
        proof = otp_service.require_proof(db, data.email, data.verification_token)
```

- form onSubmit · [frontend/src/main.jsx lines 77](../../../frontend/src/main.jsx#L77)
- submit button · [frontend/src/main.jsx lines 138](../../../frontend/src/main.jsx#L138)
- run inside Signup · [frontend/src/main.jsx lines 38–45](../../../frontend/src/main.jsx#L38-L45)
- auth · [frontend/src/api.js lines 1–10](../../../frontend/src/api.js#L1-L10)
- require_proof · [backend/app/otp_service.py lines 86–92](../../../backend/app/otp_service.py#L86-L92)

**How it works and why** — The button submits its parent form by default. Native validation runs first. preventDefault avoids a reload. submit checks token presence, score and confirmation, then combines React state with named FormData answers. run sends JSON. FastAPI validates Signup and injects a session. require_proof locks the newest unused record and checks this email, verified time, expiry and keyed token. A frontend flag could be forged and is never used as proof.

**Next** — signup checks email first (17), then username (16). Invalid proof raises 400. Missing required proof returns 422.

**Database** — email_verifications

**Verify** — Observe POST /auth/signup without opening its body. test_invalid_inputs covers missing, fake, expired and wrong-email proof.

<a id="step-16"></a>

## 16. Duplicate username

**User action** — Submit a verified account with a name already used by a different user.

**signup** · [backend/app/auth.py lines 45–46](../../../backend/app/auth.py#L45-L46)

```python
        if db.scalar(select(User.id).where(User.username == data.username)):
            raise HTTPException(409, "Username already taken.")
```

**Signup.username** · [backend/app/schemas.py lines 42](../../../backend/app/schemas.py#L42)

```python
    username: Annotated[str, StringConstraints(strip_whitespace=True, pattern="^[a-zA-Z0-9_]{3,32}$")]
```

- Signup.validate_signup · [backend/app/schemas.py lines 50](../../../backend/app/schemas.py#L50)
- User.username · [backend/app/models.py lines 20](../../../backend/app/models.py#L20)
- conflict · [backend/app/main.py lines 50–52](../../../backend/app/main.py#L50-L52)

**How it works and why** — Pydantic strips surrounding whitespace, checks the ASCII pattern and lowercases the username. A lookup by normalized value gives an early 409. Two transactions can both pass that lookup. The database unique constraint arbitrates the race and conflict handles IntegrityError. A rejected transaction does not consume the proof.

**Next** — A match exits through rollback. Otherwise signup builds User and hashes the password.

**Database** — users

**Verify** — test_parallel_username_collision expects one 201, one 409, one user and three answers. A race can show the generic conflict text.

<a id="step-17"></a>

## 17. Duplicate email

**User action** — Request a code for a registered address or submit a proof after that address was registered elsewhere.

**issue** · [backend/app/otp_service.py lines 49–53](../../../backend/app/otp_service.py#L49-L53)

```python
    old = active(db, email)
    if db.scalar(select(User.id).where(User.email == email)):
        return
    if old:
        old.consumed_at = current
```

**signup** · [backend/app/auth.py lines 42–44](../../../backend/app/auth.py#L42-L44)

```python
        proof = otp_service.require_proof(db, data.email, data.verification_token)
        if db.scalar(select(User.id).where(User.email == data.email)):
            raise HTTPException(409, "Account already exists.")
```

- EmailRequest.normalize · [backend/app/schemas.py lines 22–27](../../../backend/app/schemas.py#L22-L27)
- User.email · [backend/app/models.py lines 21](../../../backend/app/models.py#L21)
- send_otp · [backend/app/auth.py lines 26](../../../backend/app/auth.py#L26)

**How it works and why** — There are two checks. issue silently skips a registered address and still returns the generic acknowledgement to limit account disclosure. signup checks again after proof validation to catch changes since verification. A unique database column covers a concurrent insert. Replaying a consumed proof fails before the email lookup.

**Next** — For a fresh verified address signup checks username. A duplicate after proof raises 409.

**Database** — users, email_verifications

**Verify** — test_registration_and_duplicates checks that the mail mock stays empty for an existing account. test_duplicate_email_after_proof checks 409 and rollback.

<a id="step-18"></a>

## 18. Password hashing

**User action** — Submit a strong matching pair with valid proof and unused identifiers.

**module configuration** · [backend/app/security.py lines 3–6](../../../backend/app/security.py#L3-L6)

```python
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

password_hash = PasswordHash((Argon2Hasher(),))
```

**signup** · [backend/app/auth.py lines 47–51](../../../backend/app/auth.py#L47-L51)

```python
        user = User(
            email=data.email, username=data.username, first_name=data.first_name,
            last_name=data.last_name, password_hash=password_hash.hash(data.password),
            is_email_verified=True,
        )
```


**How it works and why** — The application configures pwdlib with Argon2Hasher. signup calls password_hash.hash on the password while evaluating the User constructor arguments. The library handles salting and encoding. The test checks the Argon2id prefix and verifies against the input. The separate HMAC routine is used for short-lived proofs and codes.

**Next** — The User object is added to the session and flushed.

**Database** — users.password_hash

**Verify** — Run test_registration_and_duplicates or use query B. Never display the encoded value or the request payload.

<a id="step-19"></a>

## 19. Creating the user

**User action** — Continue the same submission. No extra click occurs.

**signup** · [backend/app/auth.py lines 47–53](../../../backend/app/auth.py#L47-L53)

```python
        user = User(
            email=data.email, username=data.username, first_name=data.first_name,
            last_name=data.last_name, password_hash=password_hash.hash(data.password),
            is_email_verified=True,
        )
        db.add(user)
        db.flush()
```

**User** · [backend/app/models.py lines 14–23](../../../backend/app/models.py#L14-L23)

```python
class User(Timestamped, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    first_name: Mapped[str] = mapped_column(String(60))
    last_name: Mapped[str] = mapped_column(String(60))
    username: Mapped[str] = mapped_column(String(32), unique=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str]
    is_email_verified: Mapped[bool]
```

- Timestamped · [backend/app/models.py lines 10–11](../../../backend/app/models.py#L10-L11)

**How it works and why** — The validated names, normalized identifiers and hash populate User. The server sets is_email_verified only after checking the proof. db.add schedules the insert. db.flush executes it so PostgreSQL assigns a BIGINT ID that the answers can reference. created_at defaults to database time. The transaction is still reversible.

**Next** — signup loops over data.answers using user.id.

**Database** — users

**Verify** — Query B shows the verification flag and creation time after success. A second session cannot use this query to see the uncommitted flush.

<a id="step-20"></a>

## 20. Creating the three answer records

**User action** — The same Create Account request carries the selected IDs and answers.

**signup** · [backend/app/auth.py lines 54–57](../../../backend/app/auth.py#L54-L57)

```python
        for item in data.answers:
            db.add(SecurityAnswer(user_id=user.id, question_id=item.question_id,
                                  answer_hash=password_hash.hash(item.answer)))
        proof.consumed_at = otp_service.now()
```

**SecurityAnswer** · [backend/app/models.py lines 45–52](../../../backend/app/models.py#L45-L52)

```python
class SecurityAnswer(Timestamped, Base):
    __tablename__ = "user_security_answers"
    __table_args__ = (UniqueConstraint("user_id", "question_id"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    question_id: Mapped[int]
    answer_hash: Mapped[str]
```


**How it works and why** — For each validated item, signup constructs a row with the generated user ID, integer question ID and a separately generated hash. The foreign key requires an existing user. The unique pair prevents duplicate IDs for one user. The schema checks the count of three. The database pair constraint alone cannot require three rows.

**Next** — signup sets proof.consumed_at, then exits the transaction block.

**Database** — user_security_answers, email_verifications

**Verify** — Query B should show three rows and three distinct question IDs. test_registration_and_duplicates verifies each stored hash against its corresponding answer.

<a id="step-21"></a>

## 21. Commit, rollback and concurrency

**User action** — Submit once. Use the automated tests to demonstrate failures safely.

**signup** · [backend/app/auth.py lines 39–58](../../../backend/app/auth.py#L39-L58)

```python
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
```

**get_db** · [backend/app/database.py lines 41–43](../../../backend/app/database.py#L41-L43)

```python
def get_db() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session
```

- Database dependency · [backend/app/auth.py lines 14](../../../backend/app/auth.py#L14)
- active · [backend/app/otp_service.py lines 26–30](../../../backend/app/otp_service.py#L26-L30)
- conflict and database_error · [backend/app/main.py lines 50–57](../../../backend/app/main.py#L50-L57)

**How it works and why** — db.begin is a context manager. On normal exit after line 57 SQLAlchemy flushes pending answers and the proof update and commits before line 58. An exception leaving the block rolls back the entire transaction, including the earlier user flush. FOR UPDATE serializes competing proof checks. After a successful commit the row is consumed. IntegrityError maps to 409, other SQLAlchemy errors to 503. Unexpected application exceptions still cause rollback. The session context closes the session separately.

**Next** — On success signup returns Message. On errors FastAPI dispatches the matching handler and the frontend handles the HTTP error.

**Database** — users, user_security_answers, email_verifications

**Verify** — test_parallel_and_rollback injects a failure after the user flush, checks no partial data and retries concurrently. Exactly one 201 and one 400 are expected.

<a id="step-22"></a>

## 22. Account creation success message

**User action** — Wait for the registration response.

**signup** · [backend/app/auth.py lines 57–58](../../../backend/app/auth.py#L57-L58)

```python
        proof.consumed_at = otp_service.now()
    return Message(message="Account created successfully.")
```

**App inline onSuccess and status** · [frontend/src/main.jsx lines 166–169](../../../frontend/src/main.jsx#L166-L169)

```jsx
    {signin ? <section className="placeholder">
      {created && <p role="status">Account created successfully.</p>}
      <h1>Sign In</h1><p>Sign In is coming soon.</p><a href="#signup">Back to Create Account</a>
    </section> : <Signup onSuccess={() => { setCreated(true); location.hash = 'signin' }}/>}
```

- signup route · [backend/app/auth.py lines 39](../../../backend/app/auth.py#L39)
- Message · [backend/app/schemas.py lines 66–67](../../../backend/app/schemas.py#L66-L67)
- auth · [frontend/src/api.js lines 7–9](../../../frontend/src/api.js#L7-L9)
- run inside Signup · [frontend/src/main.jsx lines 50–61](../../../frontend/src/main.jsx#L50-L61)

**How it works and why** — The server returns a Message after commit with HTTP 201. auth parses successful JSON. For signup, run calls onSuccess. React displays its own matching literal using created on the placeholder. It does not render data.message for signup. The success text appears together with the destination page.

**Next** — The same inline callback sets location.hash. The hashchange listener calls navigate.

**Database** — No additional writes

**Verify** — Observe 201 and Account created successfully. A failed request goes to the error state and does not navigate.

<a id="step-23"></a>

## 23. Navigation to Sign In

**User action** — Complete registration or click the separate Sign In link.

**App and navigate** · [frontend/src/main.jsx lines 144–155](../../../frontend/src/main.jsx#L144-L155)

```jsx
function App() {
  const [page, setPage] = useState(location.hash)
  const [created, setCreated] = useState(false)
  useEffect(() => {
    function navigate() {
      setPage(location.hash)
      if (location.hash !== '#signin') setCreated(false)
    }
    window.addEventListener('hashchange', navigate)
    return () => window.removeEventListener('hashchange', navigate)
  }, [])
  const signin = page === '#signin'
```

**App conditional render** · [frontend/src/main.jsx lines 166–169](../../../frontend/src/main.jsx#L166-L169)

```jsx
    {signin ? <section className="placeholder">
      {created && <p role="status">Account created successfully.</p>}
      <h1>Sign In</h1><p>Sign In is coming soon.</p><a href="#signup">Back to Create Account</a>
    </section> : <Signup onSuccess={() => { setCreated(true); location.hash = 'signin' }}/>}
```

- manual Sign In link · [frontend/src/main.jsx lines 162](../../../frontend/src/main.jsx#L162)

**How it works and why** — The inline success callback sets created and assigns the signin hash. navigate copies the current hash into page. React renders the placeholder for #signin and unmounts Signup, discarding local proof state. Manual navigation does not set created. Leaving the placeholder resets that flag. The effect removes its listener on unmount.

**Next** — Back to Create Account changes the hash to #signup and mounts a fresh Signup, which reloads questions. No login API runs.

**Database** — None

**Verify** — Check the address bar for #signin and the coming-soon text. Refresh to see the confirmation disappear. Return to the form and click Sign In directly to compare.

## Authentication endpoint reference

| Symbol | Source | Role |
|---|---|---|
| `questions` | [backend/app/auth.py lines 17–19](../../../backend/app/auth.py#L17-L19) | GET /auth/security-questions · no body → list[Question], 200 |
| `send_otp` | [backend/app/auth.py lines 22–26](../../../backend/app/auth.py#L22-L26) | POST /auth/send-otp · EmailRequest → Message, 200 even for suppressed delivery |
| `verify_otp` | [backend/app/auth.py lines 29–36](../../../backend/app/auth.py#L29-L36) | POST /auth/verify-otp · VerifyRequest → Proof, 200 or invalid-code 400 |
| `signup` | [backend/app/auth.py lines 39–58](../../../backend/app/auth.py#L39-L58) | POST /auth/signup · Signup → Message, 201 or invalid-proof 400 or conflict 409 |
| `validation_error` | [backend/app/main.py lines 32–47](../../../backend/app/main.py#L32-L47) | Invalid request data → sanitized 422 |
| `conflict` | [backend/app/main.py lines 50–52](../../../backend/app/main.py#L50-L52) | IntegrityError → generic 409 |
| `database_error` | [backend/app/main.py lines 55–57](../../../backend/app/main.py#L55-L57) | Other unhandled SQLAlchemyError → 503 |
| `health` | [backend/app/main.py lines 15–17](../../../backend/app/main.py#L15-L17) | GET /health · existing application check |
| `database_health` | [backend/app/main.py lines 20–26](../../../backend/app/main.py#L20-L26) | GET /health/db · existing SELECT 1 check |

## Pydantic schemas and field definitions

| Symbol | Source | Role |
|---|---|---|
| `EmailRequest` | [backend/app/schemas.py lines 18–27](../../../backend/app/schemas.py#L18-L27) | Base request. Normalized EmailStr and forbidden extra fields |
| `EmailRequest.normalize` | [backend/app/schemas.py lines 22–27](../../../backend/app/schemas.py#L22-L27) | Before-validator inherited by both child requests |
| `VerifyRequest` | [backend/app/schemas.py lines 30–31](../../../backend/app/schemas.py#L30-L31) | Inherits email and adds a six-digit string |
| `Answer` | [backend/app/schemas.py lines 34–36](../../../backend/app/schemas.py#L34-L36) | One strict integer question ID and one trimmed private answer |
| `Signup` | [backend/app/schemas.py lines 39–58](../../../backend/app/schemas.py#L39-L58) | Inherits email. Adds names, username, password pair, proof and exactly three answers |
| `Signup.validate_signup` | [backend/app/schemas.py lines 48–58](../../../backend/app/schemas.py#L48-L58) | After-validator normalizes username and enforces matching passwords, complexity and catalogue membership |
| `Question` | [backend/app/schemas.py lines 61–63](../../../backend/app/schemas.py#L61-L63) | Public question ID and display text |
| `Message` | [backend/app/schemas.py lines 66–67](../../../backend/app/schemas.py#L66-L67) | Public acknowledgement or success message |
| `Proof` | [backend/app/schemas.py lines 70–71](../../../backend/app/schemas.py#L70-L71) | Single verification_token field returned by verify_otp |
| `Name` | [backend/app/schemas.py lines 15](../../../backend/app/schemas.py#L15) | Reusable constrained string alias for trimmed names, 1–60 characters |
| `QUESTIONS` | [backend/app/schemas.py lines 6–13](../../../backend/app/schemas.py#L6-L13) | Stable ID catalogue shared by retrieval and validation |
| `DatabaseSettings` | [backend/app/database.py lines 14–16](../../../backend/app/database.py#L14-L16) | Pydantic settings for database configuration, outside the HTTP schema layer |

## SQLAlchemy models and database wiring

| Symbol | Source | Role |
|---|---|---|
| `Base` | [backend/app/database.py lines 37–38](../../../backend/app/database.py#L37-L38) | Declarative registry shared with Alembic |
| `Timestamped` | [backend/app/models.py lines 10–11](../../../backend/app/models.py#L10-L11) | Mixin providing database-generated timezone-aware created_at |
| `User` | [backend/app/models.py lines 14–23](../../../backend/app/models.py#L14-L23) | users · BIGINT primary key, two unique identifiers, password hash and verified flag |
| `EmailVerification` | [backend/app/models.py lines 26–42](../../../backend/app/models.py#L26-L42) | email_verifications · UUID primary key, email and IP time indexes, code and proof state. No user foreign key because verification precedes registration |
| `SecurityAnswer` | [backend/app/models.py lines 45–52](../../../backend/app/models.py#L45-L52) | user_security_answers · BIGINT key, user FK, unique user/question pair and individual hash |
| `SessionLocal` | [backend/app/database.py lines 19–34](../../../backend/app/database.py#L19-L34) | Build engine and session factory from settings |
| `get_db` | [backend/app/database.py lines 41–43](../../../backend/app/database.py#L41-L43) | Yield a session and close it on context exit |
| `model imports` | [backend/alembic/env.py lines 3–4](../../../backend/alembic/env.py#L3-L4) | Registers mapped classes with Base.metadata |
| `run_migrations` | [backend/alembic/env.py lines 7–20](../../../backend/alembic/env.py#L7-L20) | Offline and online Alembic configuration |
| `upgrade` | [backend/alembic/versions/a3658001bafc_create_signup_tables.py lines 21–63](../../../backend/alembic/versions/a3658001bafc_create_signup_tables.py#L21-L63) | Revision a3658001bafc creates all three application tables |
| `email_verifications` | [backend/alembic/versions/a3658001bafc_create_signup_tables.py lines 24–39](../../../backend/alembic/versions/a3658001bafc_create_signup_tables.py#L24-L39) | Verification columns and both time indexes |
| `users` | [backend/alembic/versions/a3658001bafc_create_signup_tables.py lines 40–52](../../../backend/alembic/versions/a3658001bafc_create_signup_tables.py#L40-L52) | Account columns and uniqueness constraints |
| `user_security_answers` | [backend/alembic/versions/a3658001bafc_create_signup_tables.py lines 53–62](../../../backend/alembic/versions/a3658001bafc_create_signup_tables.py#L53-L62) | Foreign key and unique pair |

## Function boundaries for live navigation

| Symbol | Source | Role |
|---|---|---|
| `Signup` | [frontend/src/main.jsx lines 6–142](../../../frontend/src/main.jsx#L6-L142) | Form state, effects, inline validation and controls |
| `run` | [frontend/src/main.jsx lines 38–62](../../../frontend/src/main.jsx#L38-L62) | Shared asynchronous request lifecycle |
| `submit` | [frontend/src/main.jsx lines 64–75](../../../frontend/src/main.jsx#L64-L75) | Submission checks and payload construction |
| `App` | [frontend/src/main.jsx lines 144–171](../../../frontend/src/main.jsx#L144-L171) | Hash navigation and confirmation |
| `navigate` | [frontend/src/main.jsx lines 148–151](../../../frontend/src/main.jsx#L148-L151) | Hash-change callback |
| `auth` | [frontend/src/api.js lines 1–10](../../../frontend/src/api.js#L1-L10) | JSON HTTP helper |
| `now` | [backend/app/otp_service.py lines 15–16](../../../backend/app/otp_service.py#L15-L16) | Timezone-aware UTC clock |
| `keyed` | [backend/app/otp_service.py lines 19–23](../../../backend/app/otp_service.py#L19-L23) | Read the HMAC key and delegate digest calculation |
| `active` | [backend/app/otp_service.py lines 26–30](../../../backend/app/otp_service.py#L26-L30) | Lock newest unused challenge by address |
| `issue` | [backend/app/otp_service.py lines 33–68](../../../backend/app/otp_service.py#L33-L68) | Throttle, replace, generate, flush and deliver |
| `verify` | [backend/app/otp_service.py lines 71–83](../../../backend/app/otp_service.py#L71-L83) | Check limits, compare code and issue proof |
| `require_proof` | [backend/app/otp_service.py lines 86–92](../../../backend/app/otp_service.py#L86-L92) | Bind proof to email and check lifetime |
| `digest` | [backend/app/security.py lines 9–10](../../../backend/app/security.py#L9-L10) | Purpose-separated HMAC helper |
| `send_code` | [backend/app/email_service.py lines 7–20](../../../backend/app/email_service.py#L7-L20) | Compose and send email |

## Read-only demonstration queries

Run in pgAdmin against the local **hifi_project_db**. Use a dedicated demo dataset. These queries omit addresses, names, passwords, answers, codes, tokens and their digests. The automated fixtures remove their isolated schemas, so their results will not appear here.

### Query A — Challenge lifecycle

```sql
SELECT created_at, expires_at - created_at AS code_lifetime,
       attempt_count, length(otp_digest) AS digest_length,
       verified_at, token_expires_at, consumed_at
FROM email_verifications
ORDER BY created_at DESC
LIMIT 5;
```

A new row starts unverified. A correct exchange sets verified_at and token_expires_at. A consumed timestamp can also mean replacement or failed delivery. It alone does not prove signup.

### Query B — Account integrity

```sql
SELECT u.id, u.created_at, u.is_email_verified,
       u.password_hash LIKE '$argon2id$%' AS password_is_argon2id,
       count(a.id) AS answer_count,
       count(DISTINCT a.question_id) AS distinct_questions,
       bool_and(a.answer_hash LIKE '$argon2id$%') AS answers_are_argon2id
FROM users AS u
LEFT JOIN user_security_answers AS a ON a.user_id = u.id
GROUP BY u.id
ORDER BY u.created_at DESC
LIMIT 5;
```

Look for a verified account, two true hash-format checks and both counts equal to three. A prefix only checks format. The registration test also verifies the hashes using pwdlib.

## Reproducible test evidence

From backend, run the following against the configured local test-capable PostgreSQL instance. These are demo instructions, not a report of a new test run.

```powershell
.\venv\Scripts\python.exe -m pytest -q tests/test_signup.py tests/test_health.py
```

## Test source index

| Symbol | Source | Role |
|---|---|---|
| `store` | [backend/tests/test_signup.py lines 24–52](../../../backend/tests/test_signup.py#L24-L52) | Isolated schema and mocked mail |
| `post` | [backend/tests/test_signup.py lines 55–59](../../../backend/tests/test_signup.py#L55-L59) | HTTPX request helper |
| `verified` | [backend/tests/test_signup.py lines 65–74](../../../backend/tests/test_signup.py#L65-L74) | Obtain proof through the API |
| `test_registration_and_duplicates` | [backend/tests/test_signup.py lines 77–94](../../../backend/tests/test_signup.py#L77-L94) | Account contents, hashes and duplicate checks |
| `test_invalid_inputs` | [backend/tests/test_signup.py lines 97–116](../../../backend/tests/test_signup.py#L97-L116) | Invalid data, missing or expired proof |
| `test_cooldown_attempts_and_expiry` | [backend/tests/test_signup.py lines 119–135](../../../backend/tests/test_signup.py#L119-L135) | Cooldown, failed attempts and expiry |
| `test_replacement_and_limits` | [backend/tests/test_signup.py lines 138–151](../../../backend/tests/test_signup.py#L138-L151) | Replacement and rolling limits |
| `test_parallel_and_rollback` | [backend/tests/test_signup.py lines 154–165](../../../backend/tests/test_signup.py#L154-L165) | Rollback and same-token concurrency |
| `test_smtp_error` | [backend/tests/test_signup.py lines 168–173](../../../backend/tests/test_signup.py#L168-L173) | Handled mail failure |
| `test_duplicate_email_after_proof` | [backend/tests/test_signup.py lines 176–184](../../../backend/tests/test_signup.py#L176-L184) | Email becomes registered after proof |
| `test_password_boundary_and_replacement` | [backend/tests/test_signup.py lines 187–199](../../../backend/tests/test_signup.py#L187-L199) | Password boundaries and old record invalidation |
| `test_parallel_username_collision` | [backend/tests/test_signup.py lines 202–211](../../../backend/tests/test_signup.py#L202-L211) | Competing normalized usernames |

## Closing explanation for the demo

“When I open Sign Up, React loads the question catalogue and suggests a username locally. FastAPI checks whether a code can be sent, stores a keyed digest and asks Gmail to deliver the code. A valid code gives this browser a short-lived proof for one email address. When I submit, the server locks that proof, checks duplicates, hashes the password and each answer, and commits the account and proof consumption together. The confirmation takes me to a placeholder. I have created an account and have not signed in.”
