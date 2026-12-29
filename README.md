# DeliveryOps

Open-source delivery & fleet management system for small delivery companies.
Built for beginners: React frontend, Python FastAPI backend, SQLite database.

## Features
- Login / register with JWT, admin/user roles
- Dashboard: employees, vehicles, orders, income, expenses, profit
- CRUD: employees/drivers, vehicles/motorcycles, daily orders, fuel, maintenance, salaries, attendance
- Monthly income/expense/profit report
- CSV export (opens in Excel)
- Mobile-friendly interface
- SQLite database file = easy backup (copy `backend/deliveryops.db`)

## Run on Windows (beginner)
### 1. Backend (terminal 1)
```powershell
cd deliveryops\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```
Backend: http://localhost:8000/docs

### 2. Frontend (terminal 2)
```powershell
cd deliveryops\frontend
npm.cmd install
npm.cmd run dev
```
Open: http://localhost:5173 — create account, then login.

## Tests
```powershell
cd backend
python -m pytest -q
```

## Backup
Stop backend, copy `backend/deliveryops.db` to a safe place. Restore = copy it back.

## Security note
Before putting online, set a strong `SECRET_KEY` environment variable and use HTTPS.
Never commit passwords or real customer data to GitHub.

## Licence
No licence chosen yet. A licence will be added after the maintainer understands the options.
Until then, default copyright applies.
