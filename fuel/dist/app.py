"""
Fuel Distribution Management System
====================================
Run:  python app.py
Open: http://127.0.0.1:5000
Admin: admin@gmail.com / admin123

Dependencies: Flask, Werkzeug  (both ship with a plain `pip install flask`)
NO Flask-SQLAlchemy / NO SQLAlchemy needed.
"""

import os
import sqlite3
from datetime import datetime
from functools import wraps

from flask import (Flask, render_template, request, redirect,
                   url_for, session, flash, jsonify, g)
from werkzeug.security import generate_password_hash, check_password_hash

# ─────────────────────────────────────────────
#  App Configuration
# ─────────────────────────────────────────────
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH  = os.path.join(BASE_DIR, 'instance', 'fuel.db')

os.makedirs(os.path.join(BASE_DIR, 'instance'), exist_ok=True)

app = Flask(__name__)
app.config['SECRET_KEY'] = 'fueldist_super_secret_2024_xK9mN'


# ─────────────────────────────────────────────
#  Database helpers  (pure sqlite3)
# ─────────────────────────────────────────────

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exc=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()


def query(sql, params=(), one=False):
    cur = get_db().execute(sql, params)
    rv  = cur.fetchall()
    return rv[0] if (one and rv) else (None if one else rv)


def execute(sql, params=()):
    db  = get_db()
    cur = db.execute(sql, params)
    db.commit()
    return cur.lastrowid


def row_or_404(sql, params=()):
    from flask import abort
    row = query(sql, params, one=True)
    if row is None:
        abort(404)
    return row


# ─────────────────────────────────────────────
#  Database Initialisation
# ─────────────────────────────────────────────

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS admin (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    email    VARCHAR(120) NOT NULL UNIQUE,
    password VARCHAR(256) NOT NULL
);

CREATE TABLE IF NOT EXISTS distributer (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name     VARCHAR(100) NOT NULL,
    email    VARCHAR(120) NOT NULL UNIQUE,
    phone    VARCHAR(20)  NOT NULL,
    city     VARCHAR(100) NOT NULL,
    pincode  VARCHAR(10)  NOT NULL,
    address  TEXT         NOT NULL,
    password VARCHAR(256) NOT NULL
);

CREATE TABLE IF NOT EXISTS customer (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name     VARCHAR(100) NOT NULL,
    email    VARCHAR(120) NOT NULL UNIQUE,
    phone    VARCHAR(20)  NOT NULL,
    address  TEXT         NOT NULL,
    password VARCHAR(256) NOT NULL
);

CREATE TABLE IF NOT EXISTS fuel_price (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    distributer_id  INTEGER NOT NULL REFERENCES distributer(id) ON DELETE CASCADE,
    fuel_type       VARCHAR(20) NOT NULL,
    price_per_litre REAL        NOT NULL,
    UNIQUE (distributer_id, fuel_type)
);

CREATE TABLE IF NOT EXISTS booking (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    date             VARCHAR(20) NOT NULL,
    customer_id      INTEGER NOT NULL REFERENCES customer(id)     ON DELETE CASCADE,
    distributer_id   INTEGER NOT NULL REFERENCES distributer(id)  ON DELETE CASCADE,
    fuel_type        VARCHAR(20) NOT NULL,
    quantity         REAL        NOT NULL,
    price_per_litre  REAL        NOT NULL,
    total_price      REAL        NOT NULL,
    delivery_pincode VARCHAR(10) NOT NULL,
    delivery_address TEXT        NOT NULL,
    payment_method   VARCHAR(30) NOT NULL DEFAULT 'Cash on Delivery (COD)',
    status           VARCHAR(20) NOT NULL DEFAULT 'Pending',
    created_at       DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS feedback (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL REFERENCES customer(id) ON DELETE CASCADE,
    message     TEXT    NOT NULL,
    rating      INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def init_db():
    con = sqlite3.connect(DB_PATH)
    con.executescript(SCHEMA)
    exists = con.execute("SELECT 1 FROM admin WHERE email = 'admin@gmail.com'").fetchone()
    if not exists:
        con.execute(
            "INSERT INTO admin (email, password) VALUES (?, ?)",
            ('admin@gmail.com', generate_password_hash('admin123'))
        )
        con.commit()
        print('[INIT] Default admin created -> admin@gmail.com / admin123')
    else:
        print('[INIT] Database already initialised.')
    con.close()


# ─────────────────────────────────────────────
#  Auth Decorators
# ─────────────────────────────────────────────

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'admin_id' not in session:
            flash('Admin login required.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def distributer_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'distributer_id' not in session:
            flash('Distributer login required.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def customer_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'customer_id' not in session:
            flash('Please login to continue.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def validate_fields(*fields):
    return all(str(f).strip() for f in fields)


# ─────────────────────────────────────────────
#  Public Routes
# ─────────────────────────────────────────────

@app.route('/')
def home():
    total_dist = query("SELECT COUNT(*) AS c FROM distributer", one=True)['c']
    total_cust = query("SELECT COUNT(*) AS c FROM customer",    one=True)['c']
    total_book = query("SELECT COUNT(*) AS c FROM booking",     one=True)['c']
    return render_template('home.html',
                           total_dist=total_dist,
                           total_cust=total_cust,
                           total_book=total_book)


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/viewfeedbacks')
def view_feedbacks():
    feedbacks = query("""
        SELECT f.*, c.name AS customer_name
        FROM   feedback f
        JOIN   customer c ON c.id = f.customer_id
        ORDER  BY f.created_at DESC
    """)
    return render_template('view_feedbacks.html', feedbacks=feedbacks)


# ─────────────────────────────────────────────
#  Auth Routes
# ─────────────────────────────────────────────

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'admin_id'       in session: return redirect(url_for('admin_view_distributers'))
    if 'distributer_id' in session: return redirect(url_for('dist_view_fuel_price'))
    if 'customer_id'    in session: return redirect(url_for('cust_view_distributers'))

    if request.method == 'POST':
        login_type = request.form.get('login_type', '').strip()
        email      = request.form.get('email',      '').strip().lower()
        password   = request.form.get('password',   '').strip()

        if not validate_fields(login_type, email, password):
            flash('All fields are required.', 'danger')
            return render_template('login.html', login_type=login_type, email=email)

        if login_type == 'ADMIN':
            user = query("SELECT * FROM admin WHERE email = ?", (email,), one=True)
            if user and check_password_hash(user['password'], password):
                session.clear()
                session['admin_id']    = user['id']
                session['admin_email'] = user['email']
                flash('Welcome, Admin!', 'success')
                return redirect(url_for('admin_view_distributers'))
            flash('Invalid admin credentials.', 'danger')

        elif login_type == 'DISTRIBUTER':
            user = query("SELECT * FROM distributer WHERE email = ?", (email,), one=True)
            if user and check_password_hash(user['password'], password):
                session.clear()
                session['distributer_id']   = user['id']
                session['distributer_name'] = user['name']
                flash(f"Welcome, {user['name']}!", 'success')
                return redirect(url_for('dist_view_fuel_price'))
            flash('Invalid distributer credentials.', 'danger')

        elif login_type == 'CUSTOMER':
            user = query("SELECT * FROM customer WHERE email = ?", (email,), one=True)
            if user and check_password_hash(user['password'], password):
                session.clear()
                session['customer_id']   = user['id']
                session['customer_name'] = user['name']
                flash(f"Welcome, {user['name']}!", 'success')
                return redirect(url_for('cust_view_distributers'))
            flash('Invalid customer credentials.', 'danger')

        else:
            flash('Please select a valid login type.', 'danger')

        return render_template('login.html', login_type=login_type, email=email)

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name     = request.form.get('name',     '').strip()
        email    = request.form.get('email',    '').strip().lower()
        phone    = request.form.get('phone',    '').strip()
        address  = request.form.get('address',  '').strip()
        password = request.form.get('password', '').strip()
        confirm  = request.form.get('confirm',  '').strip()

        errors = []
        if not validate_fields(name, email, phone, address, password):
            errors.append('All fields are required.')
        if password != confirm:
            errors.append('Passwords do not match.')
        if len(password) < 6:
            errors.append('Password must be at least 6 characters.')
        if query("SELECT 1 FROM customer WHERE email = ?", (email,), one=True):
            errors.append('Email already registered. Please login.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('register.html',
                                   name=name, email=email, phone=phone, address=address)

        execute(
            "INSERT INTO customer (name, email, phone, address, password) VALUES (?,?,?,?,?)",
            (name, email, phone, address, generate_password_hash(password))
        )
        flash('Registration successful! You can now login.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('home'))


# ─────────────────────────────────────────────
#  Admin Routes
# ─────────────────────────────────────────────

@app.route('/adddistributerpage', methods=['GET', 'POST'])
@admin_required
def admin_add_distributer():
    if request.method == 'POST':
        name     = request.form.get('name',     '').strip()
        email    = request.form.get('email',    '').strip().lower()
        phone    = request.form.get('phone',    '').strip()
        city     = request.form.get('city',     '').strip()
        pincode  = request.form.get('pincode',  '').strip()
        address  = request.form.get('address',  '').strip()
        password = request.form.get('password', '').strip()

        if not validate_fields(name, email, phone, city, pincode, address, password):
            flash('All fields are required.', 'danger')
            return render_template('admin/add_distributer.html',
                                   name=name, email=email, phone=phone,
                                   city=city, pincode=pincode, address=address)

        if query("SELECT 1 FROM distributer WHERE email = ?", (email,), one=True):
            flash('A distributer with this email already exists.', 'danger')
            return render_template('admin/add_distributer.html',
                                   name=name, email=email, phone=phone,
                                   city=city, pincode=pincode, address=address)

        execute(
            "INSERT INTO distributer (name, email, phone, city, pincode, address, password) VALUES (?,?,?,?,?,?,?)",
            (name, email, phone, city, pincode, address, generate_password_hash(password))
        )
        flash(f'Distributer "{name}" added successfully!', 'success')
        return redirect(url_for('admin_view_distributers'))

    return render_template('admin/add_distributer.html')


@app.route('/aviewdistributers')
@admin_required
def admin_view_distributers():
    distributers = query("SELECT * FROM distributer ORDER BY id DESC")
    return render_template('admin/view_distributers.html', distributers=distributers)


@app.route('/delete_distributer/<int:did>')
@admin_required
def delete_distributer(did):
    dist = row_or_404("SELECT * FROM distributer WHERE id = ?", (did,))
    execute("DELETE FROM distributer WHERE id = ?", (did,))
    flash(f'Distributer "{dist["name"]}" deleted.', 'info')
    return redirect(url_for('admin_view_distributers'))


@app.route('/aviewcustomerspage')
@admin_required
def admin_view_customers():
    rows = query("SELECT * FROM customer ORDER BY id DESC")
    customers = []
    for c in rows:
        c = dict(c)
        c['bookings'] = query("SELECT id FROM booking WHERE customer_id = ?", (c['id'],))
        customers.append(c)
    return render_template('admin/view_customers.html', customers=customers)


@app.route('/delete_customer/<int:cid>')
@admin_required
def delete_customer(cid):
    cust = row_or_404("SELECT * FROM customer WHERE id = ?", (cid,))
    execute("DELETE FROM customer WHERE id = ?", (cid,))
    flash(f'Customer "{cust["name"]}" deleted.', 'info')
    return redirect(url_for('admin_view_customers'))


@app.route('/admin_all_bookings')
@admin_required
def admin_all_bookings():
    bookings = query("""
        SELECT b.*, c.name AS customer_name, d.name AS distributer_name
        FROM   booking b
        JOIN   customer    c ON c.id = b.customer_id
        JOIN   distributer d ON d.id = b.distributer_id
        ORDER  BY b.created_at DESC
    """)
    return render_template('admin/all_bookings.html', bookings=bookings)


# ─────────────────────────────────────────────
#  Distributer Routes
# ─────────────────────────────────────────────

@app.route('/daddfuelprice', methods=['GET', 'POST'])
@distributer_required
def dist_add_fuel_price():
    dist_id = session['distributer_id']

    if request.method == 'POST':
        fuel_type = request.form.get('fuel_type', '').strip()
        price_str = request.form.get('price',     '').strip()

        if not validate_fields(fuel_type, price_str):
            flash('All fields are required.', 'danger')
            return render_template('distributer/add_fuel_price.html')

        try:
            price = float(price_str)
            if price <= 0:
                raise ValueError
        except ValueError:
            flash('Please enter a valid positive price.', 'danger')
            return render_template('distributer/add_fuel_price.html', fuel_type=fuel_type)

        existing = query(
            "SELECT * FROM fuel_price WHERE distributer_id = ? AND fuel_type = ?",
            (dist_id, fuel_type), one=True
        )
        if existing:
            execute("UPDATE fuel_price SET price_per_litre = ? WHERE id = ?",
                    (price, existing['id']))
            flash(f'{fuel_type} price updated to Rs.{price}/litre.', 'success')
        else:
            execute(
                "INSERT INTO fuel_price (distributer_id, fuel_type, price_per_litre) VALUES (?,?,?)",
                (dist_id, fuel_type, price)
            )
            flash(f'{fuel_type} price set to Rs.{price}/litre.', 'success')

        return redirect(url_for('dist_view_fuel_price'))

    return render_template('distributer/add_fuel_price.html')


@app.route('/dviewfuelpricepage')
@distributer_required
def dist_view_fuel_price():
    dist_id = session['distributer_id']
    prices  = query("SELECT * FROM fuel_price WHERE distributer_id = ?", (dist_id,))
    return render_template('distributer/view_fuel_price.html', prices=prices)


@app.route('/update_fuel_price/<int:pid>', methods=['POST'])
@distributer_required
def update_fuel_price(pid):
    fp        = row_or_404("SELECT * FROM fuel_price WHERE id = ?", (pid,))
    price_str = request.form.get('price', '').strip()
    try:
        price = float(price_str)
        if price <= 0:
            raise ValueError
        execute("UPDATE fuel_price SET price_per_litre = ? WHERE id = ?", (price, pid))
        flash(f'{fp["fuel_type"]} price updated to Rs.{price}/litre.', 'success')
    except ValueError:
        flash('Invalid price value.', 'danger')
    return redirect(url_for('dist_view_fuel_price'))


@app.route('/delete_fuel_price/<int:pid>')
@distributer_required
def delete_fuel_price(pid):
    row_or_404("SELECT 1 FROM fuel_price WHERE id = ?", (pid,))
    execute("DELETE FROM fuel_price WHERE id = ?", (pid,))
    flash('Fuel price entry removed.', 'info')
    return redirect(url_for('dist_view_fuel_price'))


@app.route('/dviewbookingspage')
@distributer_required
def dist_view_bookings():
    dist_id = session['distributer_id']
    status  = request.args.get('status', '')

    if status:
        bookings = query(
            """SELECT b.*,
                      c.name  AS customer_name,
                      c.email AS customer_email,
                      c.phone AS customer_phone
               FROM   booking b
               JOIN   customer c ON c.id = b.customer_id
               WHERE  b.distributer_id = ? AND b.status = ?
               ORDER  BY b.created_at DESC""",
            (dist_id, status)
        )
    else:
        bookings = query(
            """SELECT b.*,
                      c.name  AS customer_name,
                      c.email AS customer_email,
                      c.phone AS customer_phone
               FROM   booking b
               JOIN   customer c ON c.id = b.customer_id
               WHERE  b.distributer_id = ?
               ORDER  BY b.created_at DESC""",
            (dist_id,)
        )
    return render_template('distributer/view_bookings.html',
                           bookings=bookings, status_filter=status)


@app.route('/accept_booking/<int:bid>')
@distributer_required
def accept_booking(bid):
    booking = row_or_404("SELECT * FROM booking WHERE id = ?", (bid,))
    if booking['distributer_id'] != session['distributer_id']:
        flash('Unauthorized action.', 'danger')
        return redirect(url_for('dist_view_bookings'))
    execute("UPDATE booking SET status = 'Accepted' WHERE id = ?", (bid,))
    flash('Booking accepted. Customer will be notified.', 'success')
    return redirect(url_for('dist_view_bookings'))


@app.route('/reject_booking/<int:bid>')
@distributer_required
def reject_booking(bid):
    booking = row_or_404("SELECT * FROM booking WHERE id = ?", (bid,))
    if booking['distributer_id'] != session['distributer_id']:
        flash('Unauthorized action.', 'danger')
        return redirect(url_for('dist_view_bookings'))
    execute("UPDATE booking SET status = 'Rejected' WHERE id = ?", (bid,))
    flash('Booking rejected.', 'info')
    return redirect(url_for('dist_view_bookings'))


@app.route('/dviewrevenuepage')
@distributer_required
def dist_view_revenue():
    dist_id  = session['distributer_id']
    accepted = query(
        "SELECT * FROM booking WHERE distributer_id = ? AND status = 'Accepted' ORDER BY date DESC",
        (dist_id,)
    )

    revenue_map = {}
    for b in accepted:
        key = (b['date'], b['fuel_type'])
        if key not in revenue_map:
            revenue_map[key] = {
                'date': b['date'], 'fuel_type': b['fuel_type'],
                'qty': 0.0, 'total': 0.0, 'orders': 0
            }
        revenue_map[key]['qty']    += b['quantity']
        revenue_map[key]['total']  += b['total_price']
        revenue_map[key]['orders'] += 1

    revenue     = sorted(revenue_map.values(), key=lambda x: x['date'], reverse=True)
    grand_total = sum(r['total'] for r in revenue)
    return render_template('distributer/view_revenue.html',
                           revenue=revenue, grand_total=grand_total)


# ─────────────────────────────────────────────
#  Customer Routes
# ─────────────────────────────────────────────

@app.route('/cviewdistributers')
@customer_required
def cust_view_distributers():
    search = request.args.get('q', '').strip()
    if search:
        like = f'%{search}%'
        rows = query(
            """SELECT * FROM distributer
               WHERE pincode LIKE ? OR city LIKE ? OR address LIKE ? OR name LIKE ?""",
            (like, like, like, like)
        )
    else:
        rows = query("SELECT * FROM distributer")

    # Attach fuel_prices list to each distributor (replaces SQLAlchemy relationship)
    distributers = []
    for d in rows:
        d = dict(d)
        d['fuel_prices'] = query(
            "SELECT * FROM fuel_price WHERE distributer_id = ?", (d['id'],)
        )
        distributers.append(d)

    return render_template('customer/view_distributers.html',
                           distributers=distributers, search=search)


@app.route('/bookfuel', methods=['GET', 'POST'])
@customer_required
def book_fuel():
    dist_id = request.args.get('id') or request.form.get('distributer_id')
    if not dist_id:
        flash('No distributer selected.', 'danger')
        return redirect(url_for('cust_view_distributers'))

    distributer = row_or_404("SELECT * FROM distributer WHERE id = ?", (dist_id,))
    fuel_prices = query("SELECT * FROM fuel_price WHERE distributer_id = ?", (dist_id,))

    if not fuel_prices:
        flash('This distributer has not set fuel prices yet.', 'warning')
        return redirect(url_for('cust_view_distributers'))

    VALID_PAYMENT_METHODS = {
        'Cash on Delivery (COD)',
        'UPI',
        'Credit / Debit Card',
        'Net Banking',
    }

    if request.method == 'POST':
        fuel_type        = request.form.get('fuel_type',        '').strip()
        quantity_str     = request.form.get('quantity',         '').strip()
        delivery_pincode = request.form.get('delivery_pincode', '').strip()
        delivery_address = request.form.get('delivery_address', '').strip()
        payment_method   = request.form.get('payment_method',  '').strip()

        errors = []
        if not validate_fields(fuel_type, quantity_str, delivery_pincode, delivery_address):
            errors.append('All fields are required.')
        if payment_method not in VALID_PAYMENT_METHODS:
            errors.append('Please select a valid payment method.')

        qty = 0.0
        if quantity_str:
            try:
                qty = float(quantity_str)
                if qty <= 0:
                    errors.append('Quantity must be greater than 0.')
            except ValueError:
                errors.append('Invalid quantity.')

        fp = query(
            "SELECT * FROM fuel_price WHERE distributer_id = ? AND fuel_type = ?",
            (dist_id, fuel_type), one=True
        )
        if not fp:
            errors.append('Selected fuel type is not available.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('customer/book_fuel.html',
                                   distributer=distributer, fuel_prices=fuel_prices)

        total = round(fp['price_per_litre'] * qty, 2)
        today = datetime.now().strftime('%d-%m-%Y')

        execute(
            """INSERT INTO booking
               (date, customer_id, distributer_id, fuel_type, quantity,
                price_per_litre, total_price, delivery_pincode, delivery_address,
                payment_method, status)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (today, session['customer_id'], int(dist_id), fuel_type, qty,
             fp['price_per_litre'], total, delivery_pincode, delivery_address,
             payment_method, 'Pending')
        )
        flash('Booking confirmed! Payment via ' + payment_method + '. '
              'The distributer will accept/reject shortly.', 'success')
        return redirect(url_for('cust_view_bookings'))

    return render_template('customer/book_fuel.html',
                           distributer=distributer, fuel_prices=fuel_prices)


@app.route('/cviewbookingspage')
@customer_required
def cust_view_bookings():
    cust_id  = session['customer_id']
    bookings = query(
        """SELECT b.*,
                  d.name    AS distributer_name,
                  d.email   AS distributer_email,
                  d.phone   AS distributer_phone,
                  d.address AS distributer_address
           FROM   booking b
           JOIN   distributer d ON d.id = b.distributer_id
           WHERE  b.customer_id = ?
           ORDER  BY b.created_at DESC""",
        (cust_id,)
    )
    return render_template('customer/view_bookings.html', bookings=bookings)


@app.route('/givefeedback', methods=['GET', 'POST'])
@customer_required
def give_feedback():
    if request.method == 'POST':
        message    = request.form.get('message', '').strip()
        rating_str = request.form.get('rating',  '').strip()

        errors = []
        if not message:
            errors.append('Please write your feedback.')
        rating = 0
        if not rating_str:
            errors.append('Please select a rating.')
        else:
            try:
                rating = int(rating_str)
                if not 1 <= rating <= 5:
                    raise ValueError
            except ValueError:
                errors.append('Invalid rating.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('customer/give_feedback.html', message=message)

        execute(
            "INSERT INTO feedback (customer_id, message, rating) VALUES (?,?,?)",
            (session['customer_id'], message, rating)
        )
        flash('Thank you for your feedback!', 'success')
        return redirect(url_for('cust_view_distributers'))

    return render_template('customer/give_feedback.html')


# ─────────────────────────────────────────────
#  API – fuel price lookup (used by book form JS)
# ─────────────────────────────────────────────

@app.route('/api/fuel_price')
@customer_required
def api_fuel_price():
    dist_id   = request.args.get('dist_id')
    fuel_type = request.args.get('fuel_type')
    fp = query(
        "SELECT * FROM fuel_price WHERE distributer_id = ? AND fuel_type = ?",
        (dist_id, fuel_type), one=True
    )
    if fp:
        return jsonify({'price': fp['price_per_litre']})
    return jsonify({'price': 0}), 404


# ─────────────────────────────────────────────
#  Error Handlers
# ─────────────────────────────────────────────

@app.errorhandler(404)
def page_not_found(e):
    return render_template('errors/404.html'), 404


@app.errorhandler(500)
def server_error(e):
    return render_template('errors/500.html'), 500


# ─────────────────────────────────────────────
#  Entry Point
# ─────────────────────────────────────────────

if __name__ == '__main__':
    init_db()
    print('\n' + '='*50)
    print('  Fuel Distribution Management System')
    print('  URL  : http://127.0.0.1:5000')
    print('  Admin: admin@gmail.com / admin123')
    print('='*50 + '\n')
    app.run(debug=True, port=5000)
