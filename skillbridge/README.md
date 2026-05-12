# SkillBridge

SkillBridge is a placement-preparation tracker built with Flask, SQLAlchemy, Flask-Security-Too, VueJS, and Axios.

## Overview
This app helps students manage internship and job applications, track interview progress, and keep notes in one dashboard.

## Features
- User registration and login
- Token-based authentication with JWT
- CRUD operations for job applications
- Clean VueJS dashboard
- Ready for future reminders and background jobs

## Installation
### Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

### Frontend
Open `frontend/index.html` in a browser or serve it with a simple static server.

## API Documentation
- `POST /api/auth/register` - Register a new user
- `POST /api/auth/login` - Login and receive an access token
- `GET /api/me` - Get the current user
- `GET /api/applications` - List applications
- `POST /api/applications` - Create a new application
- `PUT /api/applications/<id>` - Update an application
- `DELETE /api/applications/<id>` - Delete an application

## Suggested Demo Flow
1. Register a user.
2. Add internship applications.
3. Update statuses as interviews progress.
4. Show the dashboard metrics.
