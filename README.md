# SSRA Health Ray — Blood Donation Management System

Full-stack academic MVP: FastAPI + SQLAlchemy + PostgreSQL + responsive HTML/CSS/JS frontend.

## Features
- Donor, patient, doctor and admin roles.
- Password hashing (PBKDF2-HMAC-SHA256), JWT authentication and role-protected APIs.
- Donor profile fields, blood group, city, last donation date and availability.
- Patient blood requests: component, units, urgency, hospital and required date.
- Preliminary donor search by red-cell group filter and city.
- Donor accept/decline responses.
- Doctor signup awaiting admin verification; doctor request review/recommendation.
- Admin doctor verification and user list.
- Responsive public landing page and dashboards.

## Run locally (Windows PowerShell)
Install Python 3.11+. Open this folder in VS Code terminal:
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:SECRET_KEY="replace-with-a-long-random-secret"
$env:ADMIN_EMAIL="your-admin-email@example.com"
$env:ADMIN_PASSWORD="Choose-A-Strong-Unique-Password"
uvicorn main:app --reload
```
Open http://127.0.0.1:8000 and API docs at http://127.0.0.1:8000/docs.
Local default database is SQLite. Set DATABASE_URL to PostgreSQL for production.

## Deploy to Render
1. Create a GitHub repository and upload all files/folders from this project.
2. In Render select New + → Blueprint, connect the repository.
3. Render reads render.yaml and proposes a web service plus PostgreSQL database.
4. Enter ADMIN_EMAIL and a strong ADMIN_PASSWORD when prompted. Keep these secret.
5. Apply and wait for deployment. Open the generated HTTPS URL; test `/health`.
6. Register a donor and patient account. Register a doctor, then log in as admin to verify the doctor.

If a free PostgreSQL database plan is not available, create a supported PostgreSQL database separately and set DATABASE_URL in the web service environment. Free web services can sleep when idle, so the first request may be slow.

## Admin account
On startup, if ADMIN_EMAIL and ADMIN_PASSWORD are configured, the app creates an admin account if that email does not already exist. Changing the environment password later does not reset an existing admin password.

## Important
This is a deployable academic MVP, not a certified clinical service. Before real public patient use, obtain hospital/legal/privacy review; add email/OTP verification, rate limiting, audit logs, monitoring, backups, retention controls and formal donor/doctor verification. Donor phone numbers and exact addresses are not shown in public donor search. The blood group filter is a preliminary search aid only. Component-specific compatibility, eligibility checks, antibody screening and crossmatching must be performed by a licensed blood bank and qualified clinicians. Never rely on this site for emergency care; contact a hospital/blood bank directly.
