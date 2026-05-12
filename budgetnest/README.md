# BudgetNest

BudgetNest is a personal finance and expense planner built with Flask, SQLAlchemy, Flask-Security-Too, VueJS, and Axios.

## Overview
The app helps users manage income, expenses, and monthly budget targets through a dashboard-style UI.

## Features
- User registration and login
- JWT-protected API endpoints
- CRUD for transactions and budgets
- Finance summary cards and filters
- Ready for Celery reminders and monthly reporting jobs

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
Open `frontend/index.html` directly in a browser or serve it statically.

## API Documentation
- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/me`
- `GET /api/transactions`
- `POST /api/transactions`
- `PUT /api/transactions/<id>`
- `DELETE /api/transactions/<id>`
- `GET /api/budgets`
- `POST /api/budgets`
- `PUT /api/budgets/<id>`
- `DELETE /api/budgets/<id>`
