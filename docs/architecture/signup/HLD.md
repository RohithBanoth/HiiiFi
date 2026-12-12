# High-level design

React gathers registration details and keeps the verification token in memory. FastAPI validates requests and owns the verification state. PostgreSQL provides durable limits across processes and atomic registration. Gmail delivers codes over authenticated TLS.

```mermaid
flowchart LR
    Browser[React] -->|JSON via Vite proxy| API[FastAPI]
    API --> OTP[OTP service]
    OTP -->|STARTTLS| Gmail
    Gmail -->|Code| Inbox
    OTP --> DB[(PostgreSQL)]
    API -->|SQLAlchemy transaction| DB
    API --> Hash[Argon2id]
```

Use the existing SQLAlchemy engine. No extra tables or distributed cache are needed. Serialize sends by source and address, and lock the verification row during verification and registration. Trust only the server's client address. Configure trusted proxy forwarding at deployment. Use HTTPS outside local development.
