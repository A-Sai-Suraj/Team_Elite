# CampusAssist AI — Security Verification Report

**Date:** 2027-01-01  
**Scope:** Backend API, Authentication, Authorization, Multi-Campus Isolation, File Upload Security, Secret Management.

## Implemented Security Controls

1. **Authentication & Password Storage**
   - Passwords hashed with `bcrypt` (12 salt rounds).
   - Signed JWT access tokens (`HS256`) with configurable expiry (`ACCESS_TOKEN_EXPIRE_MINUTES`).
   - Logout sends the Bearer token before clearing `localStorage` (fixes prior `401` race).
   - Password reset uses time-limited signed tokens (`30 min`), returns generic messages to prevent email enumeration, and gates `dev_reset_token` strictly behind `APP_ENV != "production"`.

2. **Role-Based Access Control (RBAC)**
   - Roles: `student`, `staff`, `admin`.
   - Enforced server-side via FastAPI dependencies (`get_current_user`, `require_roles`).
   - Students can access only their own conversations, tickets, and notifications, and cannot view internal staff notes.
   - Department staff can access only tickets assigned to their own `department_id`.
   - Admins can manage only their own `campus_id`.

3. **Multi-Campus Data Isolation**
   - All tenant-scoped tables carry a non-nullable `campus_id` foreign key.
   - Verified via automated tests:
     - Main Campus student cannot list, retrieve via RAG, or download North Campus exclusive documents (`404`).
     - North Campus admin cannot access Main Campus tickets (`404`).
     - Cross-department staff cannot read another department's tickets (`403`).

4. **File Upload Security**
   - Rejects non-`.pdf` extensions and invalid MIME types.
   - Validates `%PDF` magic bytes before writing to disk.
   - Enforces file size limit (`MAX_UPLOAD_SIZE_MB`, default 20 MB).
   - Sanitizes filenames with UUID prefixes to prevent path traversal.

5. **HTTP Security Headers & CORS**
   - Middleware injects: `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`.
   - Explicit CORS allowlist via `ALLOWED_ORIGINS`.

6. **Secret Management**
   - `GEMINI_API_KEY` stored exclusively in backend `backend/.env` (never in frontend code, Vite bundles, or documentation).
   - `.env` excluded in `.gitignore`.

7. **Audit Trail**
   - Logins, registrations, document uploads/versioning/archives, ticket creation/updates, and department/user changes recorded in campus-scoped `audit_logs`.

## Known Security Considerations for Production
- Replace default `SECRET_KEY` with a strong cryptographically random 64+ character key.
- Set `APP_ENV=production` so `dev_reset_token` is never returned in API responses; wire SMTP for email delivery.
- Enforce HTTPS/TLS termination at a reverse proxy (Nginx / Caddy / Cloud Load Balancer).
- Use Redis-backed distributed rate limiting when running multiple backend replicas.
