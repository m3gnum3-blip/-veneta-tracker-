# Veneta Vector Disease Tracker

A full-stack web application for real-time vector-borne disease risk prediction using spatial AI, machine learning, and GIS data — now with **user authentication**.

## Architecture

```
Browser (Frontend)  →  Flask API (Python)  →  SQLite Database
        ↑                      ↓
   Login/Signup            Risk Scoring
   Session Cookies         ML Formula
```

## What You Get

- **Frontend**: Modern dark-themed dashboard with slideshow, real-time Canvas charts, data tables, interactive map, and responsive design
- **Backend**: Python Flask API with SQLite database, ML-based risk scoring, session authentication, and full CRUD operations
- **Authentication**: Register/Login with password hashing (Werkzeug), session cookies, protected routes
- **Features**:
  - Secure login/signup page
  - Auto-playing slideshow
  - Real-time data charts (line, bar, horizontal bar)
  - Data input form with automatic risk calculation
  - Searchable data tables with creator attribution
  - Interactive map with risk zone markers
  - CSV export
  - Toast notifications
  - Mobile responsive

## Project Files

```
veneta-tracker/
├── app.py              # Flask backend (API + auth + database)
├── index.html          # Frontend dashboard with login
├── requirements.txt    # Python dependencies
├── Procfile            # Deployment config for Render/Heroku
└── veneta.db           # SQLite database (auto-created on first run)
```

## Quick Start

### 1. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the backend

```bash
python app.py
```

The server starts on `http://localhost:5000`

### 3. Open in browser

Navigate to `http://localhost:5000` — the login page loads automatically.

### Demo Accounts

| Username | Password | Role |
|----------|----------|------|
| `admin` | `admin123` | Admin |
| `analyst1` | `demo123` | Analyst |

Or create your own account via the "Create account" tab.

## How Authentication Works

1. **Register**: Password is hashed with Werkzeug (industry standard) and stored in the `users` table
2. **Login**: Backend verifies password hash, creates a **session cookie** stored in your browser
3. **Protected routes**: Every API call (`/api/data`, `/api/charts`, etc.) checks the session cookie
4. **Logout**: Clears session, redirects to login page

## Database Schema

```
users                    surveillance_data
─────                    ─────────────────
id (PK)        ┌──────  id (PK)
username       │        region_id → regions
email          │        disease
password_hash  │        risk_level
role           │        rainfall_mm
               └──────  created_by → users
```

## API Endpoints

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/` | GET | No | Serves the frontend |
| `/api/register` | POST | No | Create new account |
| `/api/login` | POST | No | Login, sets session cookie |
| `/api/logout` | POST | Yes | Clear session |
| `/api/me` | GET | No | Check current user |
| `/api/stats` | GET | Yes | Dashboard statistics |
| `/api/data` | GET | Yes | All surveillance data |
| `/api/data` | POST | Yes | Add new data point |
| `/api/charts` | GET | Yes | Chart data |
| `/api/reports` | GET | Yes | All reports |
| `/api/map-points` | GET | Yes | Latest data per region |
| `/api/export` | GET | Yes | Download CSV |

## How Risk Scoring Works

```
risk_score = (rainfall / 3) + (temperature - 20) * 3 + (humidity / 5) + (1 - vegetation) * 20 - (elevation / 100)
```

- **High risk**: score > 70
- **Medium risk**: score > 45
- **Low risk**: score <= 45

## Deploy Online

### Option 1: Render (Recommended)

1. Push all files to a GitHub repo
2. Go to [render.com](https://render.com) → New Web Service
3. Connect your GitHub repo
4. Settings:
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app`
5. Click Create — done!

### Option 2: PythonAnywhere

1. Upload `app.py`, `index.html`, `requirements.txt`
2. In Web tab, set WSGI file to:
   ```python
   import sys
   path = '/home/yourusername/veneta-tracker'
   if path not in sys.path:
       sys.path.append(path)
   from app import app as application
   ```
3. Reload

## Tech Stack

- **Backend**: Python 3, Flask, SQLite, Werkzeug (password hashing)
- **Frontend**: Vanilla HTML5, CSS3, JavaScript (Canvas API)
- **Auth**: Server-side sessions with secure cookies
- **Charts**: Custom Canvas rendering
