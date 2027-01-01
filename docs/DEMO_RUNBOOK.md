# CampusAssist AI — 5–7 Minute Demo Runbook

**Competition:** The Unforeseen | Chubb AI Case Competition — IIT Hyderabad (Elan & nVision 2027)

> All seeded circulars, fees, and dates are **clearly labelled synthetic demonstration data** and do not represent actual university policy.

---

## 1. Startup & Verification
Double-click `CampusAssist-AI\start_demo.bat` (or run from PowerShell):
```powershell
cd "CampusAssist-AI"
.\start_demo.bat
```
- **Web App:** `http://127.0.0.1:5173/`
- **API Docs (Swagger):** `http://127.0.0.1:8000/docs`
- **Health Check:** `http://127.0.0.1:8000/health` (confirms `"embedding_mode": "gemini"` and `"llm_mode": "gemini"` when `backend\.env` contains a valid key)

To stop both servers cleanly: run `stop_demo.bat`.

---

## 2. Demo Credentials (One-Click Autofill on Login Page)
| Role | Campus | Email | Password |
| :--- | :--- | :--- | :--- |
| Student | Main Campus | `student@campusassist.edu` | `Student@123` |
| Staff (Academic) | Main Campus | `academics@campusassist.edu` | `Staff@123` |
| Staff (Accounts) | Main Campus | `accounts@campusassist.edu` | `Staff@123` |
| Admin | Main Campus | `admin@campusassist.edu` | `Admin@123` |
| Student (Isolation Demo) | North Campus | `student.north@campusassist.edu` | `Student@123` |

---

## 3. Recommended 5–7 Minute Live Sequence

1. **0:00–0:45 — Problem & Landing Page (`/`):**
   Briefly frame the problem: students hunt across scattered PDFs for fee deadlines, hostel rules, scholarships, and attendance corrections. Scroll through the landing page (Hero, Features, How It Works, Security & FAQ).
2. **0:45–2:00 — Student AI Assistant (Option A — Grounded RAG):**
   Sign in as **Student (Main)** → open **AI Assistant**.  
   Ask: **`"What is the fee payment deadline?"`**  
   *Expected:* Concise answer citing **15 January 2027** with clickable PDF citation card (`Fee Circular — Spring 2027 Semester, p. 1, v1 Active`). Emphasize the expired 2025 circular is automatically excluded.
3. **2:00–3:00 — Hallucination Prevention & Escalation:**
   Ask: **`"What is the secret cafeteria recipe for unicorn pasta on Mars?"`**  
   *Expected:* Honest abstention (`"I couldn't find sufficient verified information..."`) and a one-click **Forward to Department** button.
4. **3:00–4:00 — Smart Query Routing (Option B):**
   Go to **My Tickets → New Ticket**.  
   Subject: **`"Attendance correction for CS202 lab"`**  
   Click **Preview Auto-Route** → predicts **Academic Department (`Attendance`)**. Submit ticket.
5. **4:00–5:00 — Department Staff Resolution & Privacy:**
   Sign out → sign in as **Staff — Academic** (`academics@campusassist.edu`).  
   Open the ticket → add a private **Internal Note** → set status to **Resolved** → post a public reply.  
   (Optional: switch back to Student to confirm only the public reply is visible.)
6. **5:00–6:00 — Admin Knowledge Hub & Analytics:**
   Sign in as **Admin (Main)** (`admin@campusassist.edu`).  
   Show **Overview** (live DB metrics + Recharts), **Documents** (PDF upload & **New Ver** version superseding), and **Departments** (editable routing keywords & SLA hours).
7. **6:00–6:30 — Multi-Campus Isolation & Resilience:**
   Highlight that North Campus exclusive documents are hidden from Main Campus users at the API/DB layer (`404` on direct access), and if Gemini goes down, the backend automatically serves a verified extractive fallback with citations (`degraded_mode: true`).

---

## 4. Recovery & Troubleshooting
- **If Gemini API is slow/unavailable or offline:** CampusAssist AI automatically falls back to deterministic local semantic embeddings + strictly grounded extractive answers with PDF citations. No crash, no hallucination.
- **To reset demo data between judge rounds:** Run `stop_demo.bat`, then `reset_demo_data.bat` (type `RESET`), then `start_demo.bat`.
- **Port already in use:** Run `stop_demo.bat` to kill any stray listeners on ports `8000` and `5173`.
