# Sign Up verification

From backend run `.\venv\Scripts\python.exe -m pytest -q`. The integration fixture requires local backend/.env database settings and permission to create a disposable PostgreSQL schema. It maps ORM tables to a unique test schema and removes only that schema. SMTP is mocked.

| Case | Expected result |
|---|---|
| Health and DB outage | /health stays independent, DB returns 200 or safe 503 |
| Valid mixed-case email and username | Normalized values, 201, verified user, three Argon2id answers |
| Invalid email, username or blank name | 422 without echoing input |
| Duplicate username or email after proof | 409, proof remains usable |
| Registered email requests code | Generic message, no mail |
| Immediate resend | No new challenge |
| Five wrong codes then correct code | Locked out, 400 |
| Code older than five minutes or already verified | 400 |
| Replacement after cooldown | Old challenge consumed and old proof rejected |
| Six sends to one address or 21 from one IP in an hour | At most five or twenty records |
| Missing proof, mismatched email, expired, invalid or reused token | 422 for missing field, otherwise 400 |
| Seven, eight and 129 character passwords | Reject, accept if strong, reject |
| Mismatch, weak password, invalid, missing or duplicate answers | 422 |
| Forced exception after inserting user | No partial account, proof available |
| Parallel requests with same proof | One 201 and one 400 |
| Parallel username collision | One 201 and one 409, three answers only |
| SMTP error | No sensitive details, challenge invalidated |

## Manual browser check

1. Follow the repository setup, apply the migration and start both servers. Configure Gmail locally before requesting an email.
2. Open the Vite URL. Edit names, override the suggested username and change a name again. The manual username should remain.
3. Send a code to a mailbox you control. Verify the six digits. Edit the email and confirm that proof disappears. Wait a minute before requesting another code.
4. Check password feedback and duplicate question prevention. Submit three distinct answers and matching strong passwords. Expect confirmation on the placeholder Sign In page.
5. Check a narrow viewport and the Sign In link. Run `npm.cmd run build` from frontend. Never paste real codes, passwords or proof tokens into reports.
