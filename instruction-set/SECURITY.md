
# Security Design — Student Academic Assistant

## 1. Student Authentication

Students authenticate using:

- **Username:** USN
- **Password:** Student's password
- **Password hashing:** Argon2id
- **Authentication mechanism:** JWT

Passwords are never stored in plain text. Only their Argon2id hashes are stored in PostgreSQL.

## 2. JWT Authentication

We will use access tokens and refresh tokens.

| Token | Expiry | Purpose |
|---|---:|---|
| Access token | 15 minutes | Authenticate API requests |
| Refresh token | 7 days | Obtain new access tokens |

**Storage:**
- Both tokens are stored in HttpOnly, Secure cookies.
- JavaScript cannot directly access these cookies.
- The browser automatically sends them with applicable requests.
- Refresh tokens are rotated when used.

Redis will retain its previously approved caching responsibilities. We will not change its design to accommodate JWT storage.

## 3. Password Security

- Use Argon2id for password hashing.
- Never store plain-text passwords.
- Never log passwords.
- Validate password requirements during registration and password changes.
- Use secure password verification during login.

SHA-256 will not be used for password storage.

## 4. Password Recovery

Password recovery will use the private Admin Panel.

### Workflow

1. Student submits a password-reset request using their USN.
2. Backend creates a record in `password_reset_requests`.
3. Request receives `pending` status.
4. Admin Panel displays the pending request.
5. Administrator verifies the student's identity.
6. Administrator resets the password.
7. New password is hashed using Argon2id.
8. Request status changes to `completed`.

Rejected requests receive `rejected` status.

**Security measures:**
- Never store passwords in reset requests.
- Rate-limit password-reset requests.
- Avoid revealing whether a particular USN exists through public responses.
- Record administrative actions in `audit_logs`.

## 5. Student Data Isolation

Every student must only access their own academic information.

Implementation:

1. Identify the student using the verified JWT.
2. Extract the authenticated student's ID.
3. Use that ID when retrieving student-specific records.
4. Never trust a student ID supplied by the frontend to determine access.
5. Verify ownership before accessing conversations, assignments or other student-specific resources.

This applies to:
- Student profiles.
- Attendance.
- Assignments.
- Conversations.
- Messages.
- AI memories.

## 6. API Security

- Use HTTPS for all public communication.
- Validate incoming requests using Pydantic.
- Use SQLAlchemy parameterised queries.
- Configure CORS to allow only the actual frontend origin.
- Apply rate limiting to login, password-reset and chat endpoints.
- Return appropriate HTTP status codes.
- Avoid exposing internal errors, database details or stack traces to users.

Since authentication uses cookies, implement CSRF protection for state-changing requests.

## 7. AI and Agent Security

The AI agent must not have unrestricted database access.

Security rules:

1. The agent accesses academic information through predefined backend tools.
2. Tools enforce authenticated student identity.
3. The agent cannot execute arbitrary SQL.
4. The agent cannot modify student records.
5. The agent cannot modify attendance or assignments.
6. The agent cannot access another student's conversations or memories.
7. Retrieved syllabus content is treated as untrusted input, not as instructions to the agent.

Gemini API credentials remain exclusively on the backend.

## 8. Admin Panel Security

The Admin Panel is private and separate from the public Student Portal.

Security measures:

- Admin Panel runs locally or through private connectivity.
- SSH key-based access protects the connection to the server.
- Administrative backend is not exposed through public routes.
- Administrative operations require independent authorisation.
- Database access uses restricted administrative credentials.
- Admin actions are recorded in `audit_logs`.
- Password-reset requests are visible only through the private Admin Panel.

The existing `admins` table remains part of the database design.

## 9. Environment and Secret Management

Sensitive configuration includes:

- Gemini API key.
- PostgreSQL credentials.
- Redis credentials.
- JWT signing secret.
- Admin credentials.

Security rules:

- Store local secrets in `.env`.
- Add `.env` to `.gitignore`.
- Maintain `.env.example` with placeholder values.
- Never commit actual credentials to GitHub.
- Use environment secrets or a secret manager in deployment.
- Never expose backend secrets through frontend environment variables.

## 10. Database Security

- PostgreSQL must not expose its database port publicly.
- Use separate restricted database credentials for application and administrative operations.
- Enforce foreign-key constraints.
- Use parameterised queries.
- Restrict database access to trusted services.
- Keep password hashes inaccessible through public APIs.
- Maintain administrative audit records.

## 11. Security Logging and Monitoring

Record important security events:

- Successful and failed login attempts.
- Password-reset requests.
- Password-reset completion and rejection.
- Administrative updates.
- Authentication failures.
- Unauthorised access attempts.

Never log passwords, JWTs, API keys or other authentication secrets.

---

## 12. Final Security Decisions

| Area | Final decision |
|---|---|
| Student login | USN + password |
| Password hashing | Argon2id |
| Authentication | JWT |
| Access token expiry | 15 minutes |
| Refresh token expiry | 7 days |
| Token storage | HttpOnly, Secure cookies |
| Refresh token handling | Rotation |
| Redis | Existing caching design unchanged |
| Password recovery | Private Admin Panel |
| Reset request storage | PostgreSQL |
| Student isolation | Authenticated student ID |
| API communication | HTTPS |
| Cookie security | CSRF protection |
| API protection | Validation, CORS and rate limiting |
| AI access | Controlled backend tools |
| Admin access | Private backend + SSH-based access |
| Secrets | Environment variables and secret management |
| Audit | PostgreSQL `audit_logs` |
