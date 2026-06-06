# ⛽ Fuel Distribution Management System

## 🚀 Quick Start

### Option A — Double-click (Windows)
Double-click **`START.bat`** — it installs everything and opens the app automatically.

### Option B — Command line
```bash
pip install Flask Flask-SQLAlchemy SQLAlchemy Werkzeug --upgrade
python app.py
```
Then open **http://127.0.0.1:5000**

---

## 🔑 Default Login

| Role        | Login Type   | Email                 | Password |
|-------------|--------------|-----------------------|----------|
| Admin       | ADMIN        | admin@gmail.com       | admin123 |
| Distributer | DISTRIBUTER  | (set by admin)        | (set by admin) |
| Customer    | CUSTOMER     | (register first)      | (chosen by user) |

---

## ❌ Fixing the SQLAlchemy / Python 3.12 Error

If you see this error:
```
TypeError: Can't replace canonical symbol for '__firstlineno__'
```

**Your Anaconda has an old SQLAlchemy version.** Fix with:

```bash
pip install SQLAlchemy --upgrade
pip install Flask-SQLAlchemy --upgrade
pip install Werkzeug --upgrade
```

Or use the setup script:
```bash
python setup.py
```

---

## 📋 How to Use

### Admin Workflow
1. Login as ADMIN → `admin@gmail.com` / `admin123`
2. **Add Distributer** → enter their details and set login password
3. **View Distributers** → see/delete distributors
4. **View Customers** → see all registered customers
5. **All Bookings** → overview of every order

### Distributer Workflow
1. Admin creates your account
2. Login → **DISTRIBUTER** → your email/password
3. **Add Fuel Price** → set Petrol/Diesel price per litre
4. **View Fuel Price** → update prices inline
5. **View Bookings** → **ACCEPT** or **REJECT** orders
6. **View Revenue** → see earnings from accepted bookings

### Customer Workflow
1. **Register** on the home page
2. Login → **CUSTOMER**
3. **View Distributers** → search by pin code or city
4. Click **BOOK FUEL** → select fuel, enter litres (total auto-calculates)
5. Payment: **Cash on Delivery only** — pay when fuel arrives
6. **My Bookings** → track order status (Pending / Accepted / Rejected)
7. **Give Feedback** → rate your experience

---

## 📁 Project Structure

```
fuel_dist_v3/
├── app.py                 ← Main Flask app (models + all routes)
├── requirements.txt       ← Python packages
├── START.bat              ← Windows one-click launcher
├── setup.py               ← Cross-platform setup script
├── schema.sql             ← DB schema reference
├── README.md
│
├── instance/
│   └── fuel.db            ← SQLite database (auto-created)
│
├── static/
│   ├── css/style.css      ← Full responsive stylesheet
│   └── js/main.js         ← Nav, calc, validation, alerts
│
└── templates/
    ├── base.html
    ├── home.html
    ├── login.html
    ├── register.html
    ├── view_feedbacks.html
    ├── about.html
    ├── admin/             ← add_distributer, view_distributers, view_customers, all_bookings
    ├── distributer/       ← add_fuel_price, view_fuel_price, view_bookings, view_revenue
    ├── customer/          ← view_distributers, book_fuel, view_bookings, give_feedback
    └── errors/            ← 404, 500
```

---

## 🛠 Troubleshooting

**Reset database:**
```bash
del instance\fuel.db     # Windows
python app.py            # re-creates with admin seeded
```

**Port in use:**
```bash
python app.py            # or change port=5000 to 5001 in app.py last line
```

**Still failing after pip upgrade?**
Create a virtual environment:
```bash
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
python app.py
```
