# Farm2Home

Farm2Home is a local produce marketplace built with Flask, SQLAlchemy, Flask-Security-Too, VueJS, and Axios.

## Overview
The app connects buyers and sellers in a simple fresh-food commerce workflow with products and orders.

## Features
- Buyer and seller registration
- JWT-based login and protected API routes
- CRUD for product listings
- Order creation and status tracking
- Ready for stock alerts and order processing jobs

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
- `GET /api/products`
- `POST /api/products`
- `PUT /api/products/<id>`
- `DELETE /api/products/<id>`
- `GET /api/orders`
- `POST /api/orders`
- `PUT /api/orders/<id>`
- `DELETE /api/orders/<id>`
