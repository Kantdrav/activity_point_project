# CivicConnect

CivicConnect is a civic engagement and community event platform built with Flask, SQLAlchemy, Flask-Security-Too, VueJS, and Axios.

## Overview
It supports community events, volunteer registrations, and organizer-controlled CRUD operations.

## Features
- Authentication with JWT-based API access
- Event creation, updates, and deletion
- Event registration and cancellation
- Role-aware user profiles
- Designed for reminders and approval jobs with Celery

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
Open `frontend/index.html` in a browser or serve it statically.

## API Documentation
- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/me`
- `GET /api/events`
- `POST /api/events`
- `PUT /api/events/<id>`
- `DELETE /api/events/<id>`
- `GET /api/registrations`
- `POST /api/registrations`
- `DELETE /api/registrations/<id>`
