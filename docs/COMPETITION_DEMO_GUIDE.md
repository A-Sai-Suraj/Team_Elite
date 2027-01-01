# CampusAssist AI — Competition Demonstration Guide
**The Unforeseen | Chubb AI Case Competition — IIT Hyderabad (Elan & nVision 2027)**

> **Note:** All pre-loaded circulars in `sample_documents/` are **clearly labelled synthetic demonstration documents** and do not represent actual university policy.

---

## Live URLs
- **Web App (Landing Page & Dashboards):** `http://127.0.0.1:5173/`
- **Backend API & Swagger UI:** `http://127.0.0.1:8000/docs`
- **Health Check:** `http://127.0.0.1:8000/health`

## Demo Credentials (also one-click autofill on Login Page)
| Role | Campus | Email | Password |
| :--- | :--- | :--- | :--- |
| Student | Main Campus | `student@campusassist.edu` | `Student@123` |
| Admin | Main Campus | `admin@campusassist.edu` | `Admin@123` |
| Staff (Academic) | Main Campus | `academics@campusassist.edu` | `Staff@123` |
| Staff (Accounts) | Main Campus | `accounts@campusassist.edu` | `Staff@123` |
| Student | North Campus | `student.north@campusassist.edu` | `Student@123` |

---

## 7-Scenario Live Jury Walkthrough

### Scenario A & B — Grounded Answer with Clickable Source Citations
1. Open `http://127.0.0.1:5173/` → showcase the SaaS Landing Page (Hero, Features, How It Works, Security, FAQ).
2. Click **Sign In** → select **Student (Main)** autofill → sign in.
3. Open **AI Assistant** and ask: `"What is the fee payment deadline?"`
4. **Expected Result:** Grounded answer stating **15 January 2027** (no late fee) with clickable PDF citation card pointing to `Fee Circular — Spring 2027 Semester, p. 1 (v1, Active)`. Notice the expired 2025 circular is **never** returned.

### Scenario C & D — Unsupported Query Abstention & Smart Ticket Escalation
1. In **AI Assistant**, ask: `"What is the secret cafeteria recipe for unicorn pasta on Mars?"`
2. **Expected Result:** The assistant **abstains** (`"I couldn't find sufficient verified information in the available university documents."`) instead of hallucinating, and displays a **Forward to Department** button.
3. Alternatively, go to **My Tickets → New Ticket**, enter `"Attendance correction needed for CS202 Tuesday lab"`, click **Preview Auto-Route** → predicts **Academic Department (`Attendance`)**. Submit ticket.

### Scenario E — Department Staff Resolution & Private Internal Notes
1. Sign out and sign in as **Staff — Academic** (`academics@campusassist.edu`).
2. Open the newly created ticket in **Department Queue**.
3. Post a note with **Internal note (hidden from student)** checked, then change status to **Resolved** and post a public reply.
4. Sign back in as Student → verify the resolution reply and notification are visible, while the internal staff note stays completely private.

### Scenario F — Gemini Unavailable Graceful Fallback
- Automatically verified by `test_gemini_unavailable_graceful_fallback`: when the Gemini API fails at runtime, the backend returns a strictly extractive answer from retrieved verified documents with `degraded_mode: true` and valid PDF citations rather than failing or fabricating policy.

### Scenario G — Multi-Campus Isolation
1. Sign in as **Student (Main)** → open **Documents** → confirm `North Campus Exclusive Shuttle Notice` is **not** listed, and asking `"What is the North Campus Shuttle Fee?"` does **not** leak `Rs. 4,200`.
2. Sign in as **Student (North)** (`student.north@campusassist.edu`) → confirm `North Campus Exclusive Shuttle Notice` **is** visible only to North Campus users.
3. Verified server-side via `test_multi_campus_isolation` and `test_cross_campus_ticket_isolation` (direct ID access returns `404`).

### Bonus — Document Version Update & Cache Invalidation
1. Sign in as **Admin (Main)** → open **Documents** → click **New Ver** on `Fee Circular — Spring 2027 Semester`.
2. Upload an updated PDF with a revised deadline.
3. `v1` is automatically marked **`superseded`**, FAQ caches are invalidated, and subsequent student queries immediately return **`v2`**.
4. Also show **Departments** (Department Mapping Editor for keywords & SLA hours) and **Overview** (live Recharts analytics from real database queries).
