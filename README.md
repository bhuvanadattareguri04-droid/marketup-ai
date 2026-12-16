# MarketUp AI

**Tagline:** *Smarter Marketing. Better Growth.*

MarketUp AI is an AI-powered marketing assistant MVP built for small businesses, local shops, startups, and entrepreneurs. It connects MongoDB user accounts and business profiles directly with the Groq API to generate tailored social media content, plan weekly and monthly content calendars, design budget-capped marketing campaigns, and track live dashboard metrics.

---

## Architecture & Tech Stack

- **Frontend:** HTML5, CSS3, Vanilla JavaScript (ES Modules), Bootstrap 5, Bootstrap Icons, Chart.js
- **Backend:** Python 3.10+, FastAPI, Pydantic, PyMongo, PyJWT, bcrypt, httpx
- **Database:** MongoDB (`users`, `businesses`, `contents`, `content_plans`, `campaigns`)
- **AI Integration:** Groq Chat Completions API (structured JSON mode, configurable via `GROQ_MODEL`)

---

## Setup & Running Locally

### 1. Create and activate the Python virtual environment

```powershell
cd c:\Users\Bhuvan\Documents\MarketUp
python -m venv backend\.venv
.\backend\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
```

### 2. Configure environment variables

Copy `backend/.env.example` to `backend/.env` and set:

- `MONGODB_URI`: MongoDB Atlas or local MongoDB connection string
- `MONGODB_DB_NAME`: `marketup`
- `JWT_SECRET`: Strong random secret key
- `GROQ_API_KEY`: Your Groq API key (`gsk_...`)
- `GROQ_MODEL`: e.g. `openai/gpt-oss-120b`

### 3. Seed the three Buildathon test business accounts (idempotent)

```powershell
.\backend\.venv\Scripts\python.exe -m backend.seed
```

> **Development & Buildathon Testing Only:** The pre-created accounts below are for local development and academic/Buildathon demonstration only. Do not use these credentials in production.

| Business | Owner | Email | Password |
| :--- | :--- | :--- | :--- |
| Sweet Cravings Bakery | Ananya Rao | `bakery@marketup.test` | `Bakery@123` |
| Brew & Bean Café | Rahul Sharma | `cafe@marketup.test` | `Cafe@123` |
| Spice Garden Restaurant | Priya Reddy | `restaurant@marketup.test` | `Restaurant@123` |

Running `python -m backend.seed` multiple times is safe and idempotent—it never deletes existing data or duplicates accounts/records.

### 4. Start the backend & frontend server

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000** in your browser.

---

## Running Automated Tests

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend\tests\test_marketup_api.py -v
```
