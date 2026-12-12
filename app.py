import os
import re
import sqlite3
import html
import io
import secrets
from functools import wraps
from datetime import datetime, date, timedelta
from flask import Flask, request, redirect, url_for, session, flash, render_template_string, abort, jsonify
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get('MOVIERIDE_SECRET', 'replace-this-with-a-random-secret')
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, 'movie_data.db')
TICKET_PRICE = 150
ROWS = ['A', 'B', 'C', 'D', 'E', 'F']
SEATS = {f'{row}{number}' for row in ROWS for number in range(1, 9)}
THEATRES = [
    {'name': 'AGS Cinemas - Erode', 'area': 'Erode', 'type': 'Premium screens'},
    {'name': 'Srinivasa Cinemas - Erode', 'area': 'Erode', 'type': 'Family theatre'},
    {'name': 'Abirami Theatre - Erode', 'area': 'Erode', 'type': 'Classic cinema'},
]
SHOWTIMES = ['10:00 AM', '01:30 PM', '04:30 PM', '07:30 PM', '10:00 PM']
MOVIES = [
    {'id': 1, 'name': 'Leo', 'language': 'Tamil', 'genre': 'Action Thriller', 'rating': 'UA', 'art': 'leo', 'description': 'A quiet life meets a dangerous past.', 'duration': '2h 44m'},
    {'id': 2, 'name': 'Vikram', 'language': 'Tamil', 'genre': 'Action', 'rating': 'UA', 'art': 'vikram', 'description': 'A gripping action investigation.', 'duration': '2h 54m'},
    {'id': 3, 'name': 'Jailer', 'language': 'Tamil', 'genre': 'Action Drama', 'rating': 'UA', 'art': 'jailer', 'description': 'A retired officer faces a new challenge.', 'duration': '2h 48m'},
    {'id': 4, 'name': 'Avatar', 'language': 'English', 'genre': 'Sci-Fi Adventure', 'rating': 'UA', 'art': 'avatar', 'description': 'An extraordinary journey across a distant world.', 'duration': '2h 42m'},
    {'id': 5, 'name': 'Master', 'language': 'Tamil', 'genre': 'Action Drama', 'rating': 'UA', 'art': 'master', 'description': 'A teacher takes on a powerful opponent.', 'duration': '2h 59m'},
    {'id': 6, 'name': 'Interstellar', 'language': 'English', 'genre': 'Sci-Fi', 'rating': 'UA', 'art': 'interstellar', 'description': 'A journey beyond the stars.', 'duration': '2h 49m'},
]


FOOD_ITEMS = [
 {'id':1,'name':'Masala Dosa','category':'South Indian','price':90,'rating':'4.5','desc':'Crispy dosa with potato masala, sambar and chutney','image':'https://images.unsplash.com/photo-1668236543090-82eba5ee5976?auto=format&fit=crop&w=900&q=85','badge':'Bestseller'},
 {'id':2,'name':'Ghee Roast Dosa','category':'South Indian','price':110,'rating':'4.6','desc':'Golden crisp dosa finished with rich ghee','image':'https://images.unsplash.com/photo-1630383249896-424e482df921?auto=format&fit=crop&w=900&q=85','badge':'Popular'},
 {'id':3,'name':'Idli (2 pcs)','category':'South Indian','price':45,'rating':'4.3','desc':'Soft idlis served with sambar and chutney','image':'https://images.unsplash.com/photo-1589301760014-d929f3979dbc?auto=format&fit=crop&w=900&q=85','badge':'Light bite'},
 {'id':4,'name':'Poori Masala','category':'South Indian','price':80,'rating':'4.4','desc':'Fluffy pooris with potato masala','image':'https://images.unsplash.com/photo-1626132647523-66f5bf380027?auto=format&fit=crop&w=900&q=85','badge':'Popular'},
 {'id':5,'name':'Veg Meals','category':'Meals & Rice','price':140,'rating':'4.2','desc':'South Indian meals with rice and sides','image':'https://images.unsplash.com/photo-1546833999-b9f581a1996d?auto=format&fit=crop&w=900&q=85','badge':'Full meal'},
 {'id':6,'name':'Chicken Biriyani','category':'Meals & Rice','price':190,'rating':'4.6','desc':'Aromatic biriyani served with onion raita','image':'https://images.unsplash.com/photo-1563379091339-03246963d51a?auto=format&fit=crop&w=900&q=85','badge':'Bestseller'},
 {'id':7,'name':'Veg Fried Rice','category':'Meals & Rice','price':130,'rating':'4.1','desc':'Wok tossed rice with fresh vegetables','image':'https://images.unsplash.com/photo-1603133872878-684f208fb84b?auto=format&fit=crop&w=900&q=85','badge':'Quick meal'},
 {'id':8,'name':'Parotta (2 pcs)','category':'Snacks','price':60,'rating':'4.4','desc':'Flaky layered parotta with salna','image':'https://images.unsplash.com/photo-1626500155537-93690c24099e?auto=format&fit=crop&w=900&q=85','badge':'Local favourite'},
 {'id':9,'name':'Paneer Burger','category':'Snacks','price':120,'rating':'4.2','desc':'Paneer patty, lettuce and house sauce','image':'https://images.unsplash.com/photo-1568901346375-23c9450c58cd?auto=format&fit=crop&w=900&q=85','badge':'New'},
 {'id':10,'name':'Fresh Lime Soda','category':'Drinks','price':50,'rating':'4.3','desc':'Refreshing sweet or salted lime soda','image':'https://images.unsplash.com/photo-1513558161293-cdaf765edfd4?auto=format&fit=crop&w=900&q=85','badge':'Chilled'},
]


def db():
    con = sqlite3.connect(DB_NAME, timeout=20)
    con.row_factory = sqlite3.Row
    con.execute('PRAGMA foreign_keys = ON')
    return con


def init_db():
    con = db()
    con.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        created_at TEXT NOT NULL
    )''')
    con.execute('''CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        movie_id INTEGER NOT NULL,
        movie TEXT NOT NULL,
        theatre TEXT NOT NULL,
        show_date TEXT NOT NULL,
        show_time TEXT NOT NULL,
        seats TEXT NOT NULL,
        total INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'Reserved',
        created_at TEXT NOT NULL,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )''')
    con.execute('''CREATE TABLE IF NOT EXISTS wishlists (
        user_id INTEGER NOT NULL, movie_id INTEGER NOT NULL, created_at TEXT NOT NULL,
        PRIMARY KEY(user_id, movie_id), FOREIGN KEY(user_id) REFERENCES users(id)
    )''')
    con.execute('''CREATE TABLE IF NOT EXISTS coupons (
        code TEXT PRIMARY KEY, discount_percent INTEGER NOT NULL, active INTEGER NOT NULL DEFAULT 1,
        expires_on TEXT
    )''')
    con.execute('''CREATE TABLE IF NOT EXISTS food_orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, items TEXT NOT NULL,
        total INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'Order placed',
        payment_status TEXT NOT NULL DEFAULT 'Awaiting verification', created_at TEXT NOT NULL,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )''')
    con.execute('''CREATE TABLE IF NOT EXISTS friend_requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT, sender_id INTEGER NOT NULL, receiver_id INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending', created_at TEXT NOT NULL,
        FOREIGN KEY(sender_id) REFERENCES users(id), FOREIGN KEY(receiver_id) REFERENCES users(id),
        UNIQUE(sender_id, receiver_id), CHECK(sender_id <> receiver_id)
    )''')
    con.execute('''CREATE TABLE IF NOT EXISTS conversations (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user1_id INTEGER NOT NULL, user2_id INTEGER NOT NULL,
        created_at TEXT NOT NULL, FOREIGN KEY(user1_id) REFERENCES users(id), FOREIGN KEY(user2_id) REFERENCES users(id),
        UNIQUE(user1_id, user2_id), CHECK(user1_id < user2_id)
    )''')
    con.execute('''CREATE TABLE IF NOT EXISTS chat_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id INTEGER NOT NULL, sender_id INTEGER NOT NULL,
        body TEXT NOT NULL, created_at TEXT NOT NULL,
        FOREIGN KEY(conversation_id) REFERENCES conversations(id), FOREIGN KEY(sender_id) REFERENCES users(id)
    )''')
    # Safe schema upgrades for databases created by earlier MovieRide versions.
    user_cols = {r['name'] for r in con.execute('PRAGMA table_info(users)').fetchall()}
    if 'is_admin' not in user_cols:
        con.execute('ALTER TABLE users ADD COLUMN is_admin INTEGER NOT NULL DEFAULT 0')
    if 'district' not in user_cols:
        con.execute("ALTER TABLE users ADD COLUMN district TEXT NOT NULL DEFAULT 'Erode'")
    # Starter coupons are demo discounts; admins can deactivate them.
    con.execute("INSERT OR IGNORE INTO coupons(code,discount_percent,active) VALUES('MOVIE10',10,1)")
    con.execute("INSERT OR IGNORE INTO coupons(code,discount_percent,active) VALUES('RIDE20',20,1)")
    # Create a local demo administrator once. Change these credentials before any public deployment.
    admin_phone = os.environ.get('MOVIERIDE_ADMIN_PHONE', '9999999999')
    admin_password = os.environ.get('MOVIERIDE_ADMIN_PASSWORD', 'admin1234')
    existing_admin = con.execute('SELECT id FROM users WHERE phone=?', (admin_phone,)).fetchone()
    if not existing_admin:
        con.execute('INSERT INTO users(name,phone,password_hash,created_at,is_admin) VALUES(?,?,?,?,1)',
                    ('MovieRide Admin', admin_phone, generate_password_hash(admin_password), datetime.now().isoformat(timespec='seconds')))
    else:
        con.execute('UPDATE users SET is_admin=1 WHERE phone=?', (admin_phone,))
    con.commit()
    con.close()


def current_user():
    user_id = session.get('user_id')
    if not user_id:
        return None
    con = db()
    user = con.execute('SELECT id, name, phone, district FROM users WHERE id=?', (user_id,)).fetchone()
    con.close()
    return user


def get_movie(movie_id):
    return next((movie for movie in MOVIES if movie['id'] == movie_id), None)


def login_required():
    if not session.get('user_id'):
        flash('Please login to continue.')
        return False
    return True


BASE = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ title }} | MovieRide</title>
<style>
:root{--bg:#090d18;--panel:#121a2b;--panel2:#19243a;--gold:#f5c518;--red:#f84464;--muted:#9ba8bd;--white:#f6f7fb;--line:#28354d;--green:#31c48d}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:#090d18;color:var(--white);font-family:Inter,Arial,sans-serif;min-height:100vh}a{color:inherit;text-decoration:none}button,input,select{font:inherit}
.topbar{height:72px;position:sticky;top:0;z-index:20;background:#090d18ee;backdrop-filter:blur(16px);border-bottom:1px solid #202b40}.navinner{max-width:1200px;height:100%;margin:auto;padding:0 22px;display:flex;align-items:center;justify-content:space-between;gap:20px}.brand{font-size:25px;font-weight:950;letter-spacing:-1px}.brand span{color:var(--gold)}.navlinks{display:flex;align-items:center;gap:25px;color:#d7deea;font-size:14px}.navlinks a:hover{color:var(--gold)}.navpill{padding:10px 15px;border:1px solid #39465d;border-radius:9px}.wrap{max-width:1200px;margin:30px auto;padding:0 22px}.hero{min-height:300px;border:1px solid #34415a;border-radius:22px;padding:42px;display:flex;align-items:center;position:relative;overflow:hidden;background:radial-gradient(circle at 78% 35%,#8b4d39 0,#402b3b 22%,transparent 48%),linear-gradient(110deg,#1b2942,#101827 68%);margin-bottom:35px}.hero:after{content:'MOVIE NIGHT';position:absolute;right:3%;bottom:-30px;font-size:clamp(48px,9vw,115px);font-weight:1000;letter-spacing:-7px;color:#ffffff09;white-space:nowrap}.hero-copy{max-width:650px;position:relative;z-index:1}.eyebrow,.tag{font-size:11px;letter-spacing:2.5px;font-weight:900;color:var(--gold);text-transform:uppercase}.hero h1{font-size:clamp(32px,5vw,58px);line-height:1.04;margin:13px 0}.hero p{color:#c1cada;line-height:1.7}.hero-actions{display:flex;gap:12px;flex-wrap:wrap;margin-top:23px}.btn,button{display:inline-flex;align-items:center;justify-content:center;border:0;border-radius:9px;background:var(--gold);color:#151923;font-weight:900;padding:13px 18px;cursor:pointer;font-size:13px;transition:.2s}.btn:hover,button:hover{transform:translateY(-2px);filter:brightness(1.06)}.btn.dark{background:#26344c;color:white;border:1px solid #46536b}.btn.red{background:var(--red);color:white}.btn.full{width:100%}.sectionhead{display:flex;justify-content:space-between;align-items:end;gap:15px;margin:30px 0 18px}.sectionhead h2{font-size:25px;margin:0}.muted{color:var(--muted)}.small{font-size:12px}.moviegrid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px}.moviecard{background:linear-gradient(160deg,#18243a,#101827);border:1px solid var(--line);border-radius:16px;padding:12px;overflow:hidden;transition:.2s}.moviecard:hover{transform:translateY(-5px);border-color:#68758b;box-shadow:0 18px 38px #0005}.poster{height:300px;border-radius:11px;position:relative;overflow:hidden;display:flex;align-items:end;padding:20px;background:linear-gradient(145deg,#394d70,#101629)}.poster:before{content:'';position:absolute;inset:0;background:radial-gradient(circle at 65% 24%,#ffffff55,transparent 27%),linear-gradient(0deg,#050914f2,transparent 78%)}.poster:after{content:'';position:absolute;inset:12px;border:1px solid #ffffff28;border-radius:7px}.postername{position:relative;z-index:1;font-size:34px;font-weight:1000;letter-spacing:-1px;text-shadow:0 3px 15px #000}.poster small{display:block;font-size:10px;letter-spacing:3px;color:#ffffffc9;margin-bottom:6px}.leo{background:radial-gradient(circle at 70% 25%,#c87545,#502b2a 38%,#101827 78%)}.vikram{background:radial-gradient(circle at 50% 20%,#8795a5,#354153 40%,#101827 80%)}.jailer{background:radial-gradient(circle at 70% 25%,#bd8b4d,#59402d 42%,#101827 80%)}.avatar{background:radial-gradient(circle at 55% 25%,#5bd4db,#176a83 42%,#101827 80%)}.master{background:radial-gradient(circle at 70% 25%,#d05b49,#71302f 42%,#101827 80%)}.interstellar{background:radial-gradient(circle at 55% 25%,#8297d6,#34416e 42%,#101827 80%)}.movieinfo{padding:14px 5px 4px}.movieinfo h3{font-size:19px;margin:9px 0 5px}.chips{display:flex;gap:6px;flex-wrap:wrap}.chip{font-size:10px;padding:5px 8px;border:1px solid #3c4a62;border-radius:20px;color:#cbd4e3}.movieinfo p{font-size:12px;line-height:1.5;min-height:34px;color:var(--muted)}.moviefoot{display:flex;align-items:center;justify-content:space-between;gap:10px}.moviefoot .btn{padding:11px 13px}.searchbar{display:flex;gap:10px;margin:18px 0 24px}.searchbar input{flex:1;min-width:0}.field{margin:15px 0}.field label{display:block;color:#dce3f2;font-size:13px;margin-bottom:7px}.field input,.field select,.searchbar input{width:100%;padding:14px;border-radius:9px;border:1px solid #394862;background:#0c1424;color:white;outline:none}.field input:focus,.field select:focus,.searchbar input:focus{border-color:var(--gold)}.card{background:linear-gradient(160deg,#18243a,#101827);border:1px solid var(--line);border-radius:17px;padding:23px;box-shadow:0 14px 35px #0002}.form{max-width:490px;margin:35px auto}.form h1{margin:8px 0 6px}.flash{padding:13px 16px;background:#4a2632;border:1px solid #a4475b;border-radius:9px;margin:12px 0;color:#ffe5eb}.screen{max-width:520px;margin:28px auto 34px;text-align:center;padding:13px;border-radius:50% 50% 8px 8px;background:#dce8ff;color:#14203a;box-shadow:0 7px 24px #8cb8ff55;letter-spacing:4px;font-weight:950;font-size:12px}.seatgrid{display:flex;justify-content:center;gap:8px;margin:10px 0;flex-wrap:wrap}.seat{width:48px;height:43px;border:1px solid #52658d;background:#263a62;color:white;border-radius:8px;display:flex;align-items:center;justify-content:center;cursor:pointer;font-size:12px}.seat input{display:none}.seat:has(input:checked){background:var(--gold);color:#111827;border-color:var(--gold)}.seat.taken{background:#50596b;color:#aeb5c1;cursor:not-allowed;opacity:.55}.legend{display:flex;justify-content:center;gap:18px;color:var(--muted);font-size:12px;margin:18px}.dot{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:5px;background:#263a62}.dot.sel{background:var(--gold)}.dot.taken{background:#50596b}.summary{display:flex;justify-content:space-between;gap:15px;padding:14px 0;border-bottom:1px solid var(--line);font-size:14px}.summary b{max-width:60%;text-align:right}.theatre{padding:17px;border:1px solid var(--line);border-radius:12px;background:#111b2d;margin:12px 0}.theatre h3{margin:0 0 5px}.row{display:flex;gap:12px;flex-wrap:wrap;align-items:center}table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;padding:11px;border-bottom:1px solid #29364b;white-space:nowrap}th{color:var(--gold)}.footer{text-align:center;color:#7f8ca4;padding:38px 15px;font-size:11px;border-top:1px solid #1c273b;margin-top:50px}.empty{text-align:center;padding:45px 15px}.accounttop{display:flex;align-items:center;gap:17px}.avatarcircle{width:58px;height:58px;border-radius:50%;display:grid;place-items:center;background:#293b59;color:var(--gold);font-weight:900;font-size:23px}.notice{font-size:12px;color:#aab7cb;line-height:1.6;padding:12px;border:1px dashed #43516a;border-radius:9px;margin-top:16px}
@media(max-width:850px){.moviegrid{grid-template-columns:repeat(2,minmax(0,1fr))}.poster{height:260px}.navlinks{gap:13px}}
@media(max-width:600px){.topbar{height:auto;min-height:66px}.navinner{padding:13px 15px;align-items:flex-start}.brand{font-size:21px}.navlinks{gap:9px;font-size:11px;flex-wrap:wrap;justify-content:flex-end}.navpill{padding:8px}.wrap{padding:0 14px;margin:20px auto}.hero{padding:26px 22px;min-height:270px}.hero:after{font-size:52px;letter-spacing:-3px}.moviegrid{grid-template-columns:repeat(2,minmax(0,1fr));gap:11px}.moviecard{padding:8px}.poster{height:210px;padding:12px}.postername{font-size:23px}.movieinfo{padding:10px 3px 3px}.movieinfo h3{font-size:16px}.movieinfo p{font-size:11px;min-height:48px}.moviefoot{align-items:stretch;flex-direction:column}.moviefoot .btn{width:100%;padding:10px 7px;font-size:10px}.chip{font-size:9px}.card{padding:17px}.seat{width:37px;height:38px}.sectionhead h2{font-size:21px}}
</style></head><body>
<header class="topbar"><div class="navinner"><a class="brand" href="{{ url_for('home') if session.get('user_id') else url_for('login') }}">MOVIE<span>RIDE</span></a><nav class="navlinks">{% if session.get('user_id') %}<a href="{{ url_for('home') }}">Movies</a><a href="{{ url_for('food') }}">Food</a><a href="{{ url_for('food_cart') }}">Cart ({{ session.get('food_cart', {})|length }})</a><a href="{{ url_for('profile') }}">My Bookings</a><a href="{{ url_for('wishlist') }}">Wishlist</a><a href="{{ url_for('friends') }}">Friends & Chat</a>{% if session.get('is_admin') %}<a href="{{ url_for('admin_dashboard') }}">Admin</a>{% endif %}<a class="navpill" href="{{ url_for('logout') }}">Logout</a>{% else %}<a href="{{ url_for('login') }}">Login</a><a class="navpill" href="{{ url_for('register') }}">Create Account</a>{% endif %}</nav></div></header>
<main class="wrap">{% with messages=get_flashed_messages() %}{% for message in messages %}<div class="flash">{{ message }}</div>{% endfor %}{% endwith %}{{ content|safe }}</main>
<footer class="footer">MOVIERIDE · Student project demonstration · Reservations are simulated and are not theatre-issued tickets. No online payment is collected.</footer>
</body></html>'''


def page(content, title='Movie booking'):
    return render_template_string(BASE, content=content, title=title)


@app.route('/')
def index():
    return redirect(url_for('home') if session.get('user_id') else url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        phone = re.sub(r'\D', '', request.form.get('phone', ''))
        password = request.form.get('password', '')
        district = request.form.get('district', 'Erode').strip()
        if not name or len(name) > 60 or len(phone) != 10 or len(password) < 6 or district not in {'Erode','Tiruppur','Coimbatore','Salem','Chennai','Other'}:
            flash('Enter your name, a valid 10-digit phone number and a password of at least 6 characters.')
        else:
            con = db()
            try:
                con.execute('INSERT INTO users(name,phone,password_hash,created_at,district) VALUES(?,?,?,?,?)',
                            (name, phone, generate_password_hash(password), datetime.now().isoformat(timespec='seconds'), district))
                con.commit()
                user_id = con.execute('SELECT id FROM users WHERE phone=?', (phone,)).fetchone()['id']
                session.clear()
                session['user_id'] = user_id
                session['is_admin'] = False
                return redirect(url_for('home'))
            except sqlite3.IntegrityError:
                flash('This phone number already has an account. Please login.')
            finally:
                con.close()
    content = '''<section class="card form"><p class="tag">JOIN MOVIERIDE</p><h1>Create your account</h1><p class="muted">One account to discover movies and manage your reservations.</p><form method="post"><div class="field"><label>Your name</label><input name="name" required maxlength="60" placeholder="Enter your name"></div><div class="field"><label>10-digit phone number</label><input name="phone" required inputmode="numeric" pattern="[0-9]{10}" maxlength="10" placeholder="9876543210"></div><div class="field"><label>District</label><select name="district" required><option>Erode</option><option>Tiruppur</option><option>Coimbatore</option><option>Salem</option><option>Chennai</option><option>Other</option></select></div><div class="field"><label>Password (minimum 6 characters)</label><input name="password" type="password" required minlength="6" placeholder="Create a password"></div><button class="btn full">CREATE ACCOUNT</button></form><p class="muted small">Already have an account? <a href="/login" style="color:var(--gold)">Login</a></p></section>'''
    return page(content, 'Create account')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        phone = re.sub(r'\D', '', request.form.get('phone', ''))
        password = request.form.get('password', '')
        con = db()
        user = con.execute('SELECT * FROM users WHERE phone=?', (phone,)).fetchone()
        con.close()
        if user and check_password_hash(user['password_hash'], password):
            session.clear()
            session['user_id'] = user['id']
            session['is_admin'] = bool(user['is_admin']) if 'is_admin' in user.keys() else False
            return redirect(url_for('home'))
        flash('Phone number or password is incorrect.')
    content = '''<section class="card form"><p class="tag">WELCOME BACK</p><h1>Login to MovieRide</h1><p class="muted">Continue to explore movies and book your seats.</p><form method="post"><div class="field"><label>Phone number</label><input name="phone" required inputmode="numeric" pattern="[0-9]{10}" maxlength="10" placeholder="9876543210"></div><div class="field"><label>Password</label><input name="password" type="password" required placeholder="Your password"></div><button class="btn full">LOGIN</button></form><p class="muted small">New to MovieRide? <a href="/register" style="color:var(--gold)">Create an account</a></p></section>'''
    return page(content, 'Login')


@app.route('/home')
def home():
    if not login_required():
        return redirect(url_for('login'))
    user = current_user()
    safe_name = html.escape(user['name'] if user else 'there')
    cards = ''
    for movie in MOVIES:
        cards += f'''<article class="moviecard" data-name="{movie['name'].lower()}" data-language="{movie['language'].lower()}" data-genre="{movie['genre'].lower()}">
        <div class="poster {movie['art']}"><div class="postername"><small>MOVIERIDE FEATURE</small>{movie['name']}</div></div>
        <div class="movieinfo"><div class="chips"><span class="chip">{movie['rating']}</span><span class="chip">{movie['language']}</span><span class="chip">{movie['duration']}</span></div><h3>{movie['name']}</h3><div class="muted small">{movie['genre']}</div><p>{movie['description']}</p><div class="moviefoot"><span class="muted small">From ₹{TICKET_PRICE}</span><a class="btn" href="{url_for('booking', movie_id=movie['id'])}">BOOK TICKETS</a><a class="btn dark" href="{url_for('movie_details', movie_id=movie['id'])}">TRAILER / DETAILS</a><form method="post" action="{url_for('wishlist_toggle', movie_id=movie['id'])}"><button class="btn dark" type="submit">♡ WISHLIST</button></form></div></div></article>'''
    content = f'''<section class="hero"><div class="hero-copy"><p class="eyebrow">YOUR CINEMA. YOUR MOMENT.</p><h1>Hey {safe_name},<br>what are we watching?</h1><p>Discover movies, choose a theatre in Erode and reserve your favourite seats.</p><div class="hero-actions"><a class="btn" href="#now-showing">EXPLORE MOVIES</a><a class="btn dark" href="{url_for('profile')}">MY BOOKINGS</a></div></div></section>
    <div class="sectionhead" id="now-showing"><div><p class="tag">FIND YOUR NEXT SHOW</p><h2>Now Showing</h2></div><span class="muted small">{len(MOVIES)} movies · Erode</span></div>
    <div class="searchbar"><input id="movieSearch" type="search" placeholder="Search movie, language or genre..."></div>
    <section class="moviegrid" id="movieGrid">{cards}</section><p id="noMovies" class="muted empty" style="display:none">No movies found. Try another search.</p>'''
    content += '''<script>const search=document.getElementById('movieSearch');const cards=[...document.querySelectorAll('.moviecard')];search.addEventListener('input',()=>{const q=search.value.toLowerCase().trim();let shown=0;cards.forEach(c=>{const match=(c.dataset.name+' '+c.dataset.language+' '+c.dataset.genre).includes(q);c.style.display=match?'':'none';if(match)shown++;});document.getElementById('noMovies').style.display=shown?'none':'block';});</script>'''
    return page(content, 'Now Showing')


@app.route('/booking/<int:movie_id>', methods=['GET', 'POST'])
def booking(movie_id):
    if not login_required():
        return redirect(url_for('login'))
    movie = get_movie(movie_id)
    if not movie:
        abort(404)
    if request.method == 'POST':
        theatre = request.form.get('theatre', '')
        showtime = request.form.get('showtime', '')
        show_date = request.form.get('show_date', '')
        try:
            parsed = date.fromisoformat(show_date)
        except ValueError:
            parsed = None
        allowed_theatres = [t['name'] for t in THEATRES]
        if theatre not in allowed_theatres or showtime not in SHOWTIMES or not parsed or parsed < date.today() or parsed > date.today() + timedelta(days=30):
            flash('Choose a valid theatre, showtime and date within the next 30 days.')
        else:
            coupon_code = request.form.get('coupon', '').strip().upper()
            discount_percent = 0
            if coupon_code:
                con = db()
                coupon = con.execute('SELECT * FROM coupons WHERE code=? AND active=1', (coupon_code,)).fetchone()
                con.close()
                if not coupon:
                    flash('Coupon code is invalid or inactive.')
                    return redirect(url_for('booking', movie_id=movie_id))
                if coupon['expires_on'] and coupon['expires_on'] < date.today().isoformat():
                    flash('This coupon has expired.')
                    return redirect(url_for('booking', movie_id=movie_id))
                discount_percent = int(coupon['discount_percent'])
            session['pending'] = {'movie_id': movie['id'], 'movie': movie['name'], 'theatre': theatre, 'date': show_date, 'time': showtime, 'coupon': coupon_code, 'discount_percent': discount_percent}
            return redirect(url_for('seats'))
    min_date = date.today().isoformat()
    theatre_options = ''.join(f'<option value="{html.escape(t["name"])}">{html.escape(t["name"])} · {html.escape(t["type"])}</option>' for t in THEATRES)
    time_options = ''.join(f'<option value="{t}">{t}</option>' for t in SHOWTIMES)
    content = f'''<section class="card form"><p class="tag">CHOOSE YOUR SHOW</p><h1>{movie['name']}</h1><p class="muted">{movie['language']} · {movie['genre']} · {movie['duration']}</p><form method="post"><div class="field"><label>Select theatre</label><select name="theatre" required>{theatre_options}</select></div><div class="field"><label>Select date</label><input type="date" name="show_date" min="{min_date}" max="{(date.today()+timedelta(days=30)).isoformat()}" value="{min_date}" required></div><div class="field"><label>Select showtime</label><select name="showtime" required>{time_options}</select></div><div class="field"><label>Offer coupon (optional)</label><input name="coupon" placeholder="MOVIE10 or RIDE20" maxlength="20"></div><div class="summary"><span>Ticket price</span><b>₹{TICKET_PRICE} / seat</b></div><button class="btn full" style="margin-top:18px">CONTINUE TO SEATS</button></form><p class="muted small"><a href="/home">← Back to movies</a></p></section>'''
    return page(content, 'Choose theatre')


@app.route('/seats', methods=['GET', 'POST'])
def seats():
    if not login_required():
        return redirect(url_for('login'))
    pending = session.get('pending')
    if not pending or not get_movie(int(pending.get('movie_id', 0))):
        return redirect(url_for('home'))
    con = db()
    taken_rows = con.execute("SELECT seats FROM bookings WHERE movie_id=? AND theatre=? AND show_date=? AND show_time=? AND status='Reserved'",
                             (pending['movie_id'], pending['theatre'], pending['date'], pending['time'])).fetchall()
    taken = {seat for row in taken_rows for seat in row['seats'].split(',') if seat}
    con.close()
    if request.method == 'POST':
        chosen = request.form.getlist('seats')
        if not chosen or len(chosen) > 8 or len(set(chosen)) != len(chosen) or any(seat not in SEATS for seat in chosen):
            flash('Choose between 1 and 8 valid seats.')
        else:
            con = db()
            try:
                con.execute('BEGIN IMMEDIATE')
                latest = con.execute("SELECT seats FROM bookings WHERE movie_id=? AND theatre=? AND show_date=? AND show_time=? AND status='Reserved'",
                                     (pending['movie_id'], pending['theatre'], pending['date'], pending['time'])).fetchall()
                now_taken = {seat for row in latest for seat in row['seats'].split(',') if seat}
                if now_taken.intersection(chosen):
                    con.rollback()
                    flash('One or more seats were just reserved. Please select again.')
                    taken = now_taken
                else:
                    subtotal = len(chosen) * TICKET_PRICE
                    discount = round(subtotal * int(pending.get('discount_percent', 0)) / 100)
                    total = subtotal - discount
                    cur = con.execute('''INSERT INTO bookings(user_id,movie_id,movie,theatre,show_date,show_time,seats,total,status,created_at)
                        VALUES(?,?,?,?,?,?,?,?,?,?)''',
                        (session['user_id'], pending['movie_id'], pending['movie'], pending['theatre'], pending['date'], pending['time'], ','.join(chosen), total, 'Reserved', datetime.now().isoformat(timespec='seconds')))
                    booking_id = cur.lastrowid
                    con.commit()
                    session.pop('pending', None)
                    return redirect(url_for('ticket', booking_id=booking_id))
            finally:
                con.close()
    seat_html = ''
    for row in ROWS:
        seat_html += '<div class="seatgrid">'
        for number in range(1, 9):
            seat = f'{row}{number}'
            if seat in taken:
                seat_html += f'<label class="seat taken" title="Already reserved">{seat}</label>'
            else:
                seat_html += f'<label class="seat"><input type="checkbox" name="seats" value="{seat}">{seat}</label>'
        seat_html += '</div>'
    content = f'''<section class="card"><p class="tag">SELECT YOUR SEATS</p><h1>{html.escape(pending['movie'])}</h1><p class="muted">{html.escape(pending['theatre'])} · {pending['date']} · {pending['time']}</p><div class="screen">SCREEN THIS SIDE</div><div class="legend"><span><i class="dot"></i>Available</span><span><i class="dot sel"></i>Selected</span><span><i class="dot taken"></i>Reserved</span></div><form method="post" id="seatForm">{seat_html}<div class="summary"><span>Selected seats</span><b id="seatCount">0</b></div><div class="summary"><span>Total amount {('('+str(pending.get('discount_percent'))+'% coupon discount)') if pending.get('discount_percent') else ''}</span><b id="seatTotal">₹0</b></div><p class="muted small">Choose up to 8 seats. Demo price: ₹{TICKET_PRICE} per seat.</p><button class="btn full">CONFIRM RESERVATION</button></form></section>
    <script>const boxes=[...document.querySelectorAll('input[name="seats"]')];function updateSeats(){{const selected=boxes.filter(x=>x.checked);document.getElementById('seatCount').textContent=selected.map(x=>x.value).join(', ')||'0';document.getElementById('seatTotal').textContent='₹'+Math.round(selected.length*{TICKET_PRICE}*(1-{int(pending.get('discount_percent',0))}/100));boxes.forEach(x=>x.disabled=!x.checked&&selected.length>=8);}}boxes.forEach(x=>x.addEventListener('change',updateSeats));updateSeats();document.getElementById('seatForm').addEventListener('submit',e=>{{if(!boxes.some(x=>x.checked)){{e.preventDefault();alert('Please select at least one seat.');}}}});</script>'''
    return page(content, 'Select seats')


@app.route('/ticket/<int:booking_id>')
def ticket(booking_id):
    if not login_required():
        return redirect(url_for('login'))
    con = db()
    booking_row = con.execute('SELECT * FROM bookings WHERE id=? AND user_id=?', (booking_id, session['user_id'])).fetchone()
    con.close()
    if not booking_row:
        abort(404)
    b = booking_row
    content = f'''<section class="card" style="max-width:680px;margin:20px auto"><p class="tag">MOVIERIDE · RESERVATION CONFIRMED</p><h1>{html.escape(b['movie'])}</h1><div class="summary"><span>Booking ID</span><b>MR-{b['id']:06d}</b></div><div class="summary"><span>Theatre</span><b>{html.escape(b['theatre'])}</b></div><div class="summary"><span>Date</span><b>{b['show_date']}</b></div><div class="summary"><span>Showtime</span><b>{b['show_time']}</b></div><div class="summary"><span>Seats</span><b>{html.escape(b['seats'])}</b></div><div class="summary"><span>Total</span><b style="color:var(--gold)">₹{b['total']}</b></div><div class="hero-actions"><a class="btn" href="{url_for('ticket_qr', booking_id=b['id'])}">VIEW QR CODE</a><a class="btn dark" href="{url_for('ticket_pdf', booking_id=b['id'])}">DOWNLOAD PDF</a></div><div class="notice">Your reservation has been saved in the MovieRide demo database. This is not a real theatre-issued ticket. No payment was collected and the booking is not sent to the theatre.</div><div class="hero-actions"><a class="btn" href="/home">BROWSE MOVIES</a><a class="btn dark" href="/profile">MY BOOKINGS</a></div></section>'''
    return page(content, 'Reservation confirmed')


@app.route('/profile')
def profile():
    if not login_required():
        return redirect(url_for('login'))
    con = db()
    user = con.execute('SELECT name,phone FROM users WHERE id=?', (session['user_id'],)).fetchone()
    rows = con.execute('SELECT * FROM bookings WHERE user_id=? ORDER BY id DESC', (session['user_id'],)).fetchall()
    con.close()
    if not user:
        session.clear()
        return redirect(url_for('login'))
    safe_name = html.escape(user['name'])
    history = ''
    for b in rows:
        history += f'''<article class="theatre"><div class="row" style="justify-content:space-between"><div><span class="tag">MR-{b['id']:06d}</span><h3>{html.escape(b['movie'])}</h3></div><span class="chip">{html.escape(b['status'])}</span></div><p class="muted small">{html.escape(b['theatre'])} · {b['show_date']} · {b['show_time']}</p><p class="small">Seats: <b>{html.escape(b['seats'])}</b> &nbsp; · &nbsp; Total: <b>₹{b['total']}</b></p><a class="btn dark" href="{url_for('ticket', booking_id=b['id'])}">VIEW RESERVATION</a></article>'''
    if not history:
        history = '<div class="card empty"><h3>No bookings yet</h3><p class="muted">Your movie reservations will appear here.</p><a class="btn" href="/home">EXPLORE MOVIES</a></div>'
    initial = safe_name[:1].upper() if safe_name else 'U'
    content = f'''<section class="card"><div class="accounttop"><div class="avatarcircle">{initial}</div><div><p class="tag">MY ACCOUNT</p><h1 style="margin:5px 0">{safe_name}</h1><p class="muted small">Phone: {html.escape(user['phone'])}</p></div></div></section><div class="hero-actions"><a class="btn dark" href="{url_for('food_tracking')}">FOOD ORDER HISTORY</a><a class="btn dark" href="{url_for('wishlist')}">MY WISHLIST</a></div><div class="sectionhead"><div><p class="tag">YOUR ACTIVITY</p><h2>Booking History</h2></div><span class="muted small">{len(rows)} reservation(s)</span></div>{history}'''
    return page(content, 'My Account')


@app.route('/food')
def food():
    if not login_required():
        return redirect(url_for('login'))
    cart = session.get('food_cart', {})
    count = sum(int(qty) for qty in cart.values())
    cards = ''
    for item in FOOD_ITEMS:
        cards += f'''<article class="food-card" data-name="{item['name'].lower()}" data-category="{item['category'].lower()}">
          <div class="food-photo" style="background-image:url('{item['image']}')"><span class="food-badge">{item['badge']}</span></div>
          <div class="food-info"><div class="food-title"><h3>{html.escape(item['name'])}</h3><span class="food-rating">★ {item['rating']}</span></div>
          <p>{html.escape(item['desc'])}</p><div class="food-bottom"><strong>₹{item['price']}</strong>
          <form method="post" action="{url_for('food_add', item_id=item['id'])}"><button class="add-food">ADD +</button></form></div></div></article>'''
    content = f'''<style>
    .food-hero{{background:linear-gradient(110deg,#4b1721,#9b2638 58%,#e94b5b);border-radius:22px;padding:34px;margin-bottom:28px;position:relative;overflow:hidden}}
    .food-hero:after{{content:'FOOD';position:absolute;right:18px;bottom:-36px;font-size:120px;font-weight:1000;color:#ffffff16;letter-spacing:-8px}}
    .food-hero h1{{font-size:clamp(30px,5vw,48px);margin:8px 0}}.food-hero p{{color:#ffe2e5;max-width:560px;line-height:1.6}}
    .food-search{{display:flex;gap:10px;margin:20px 0}}.food-search input{{width:100%;padding:15px 17px;border-radius:12px;border:1px solid #39465d;background:#121a2b;color:white}}
    .food-cats{{display:flex;gap:10px;flex-wrap:wrap;margin:18px 0 25px}}.food-cat{{padding:10px 16px;border-radius:25px;border:1px solid #3b465a;background:#141e30;color:#e8edf5;cursor:pointer;font-weight:700;font-size:12px}}.food-cat.active,.food-cat:hover{{background:#f0445c;border-color:#f0445c;color:white}}
    .food-grid{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px}}.food-card{{border:1px solid #29364b;background:#131d2e;border-radius:16px;overflow:hidden;transition:.2s}}.food-card:hover{{transform:translateY(-4px);box-shadow:0 14px 32px #0005;border-color:#59677f}}
    .food-photo{{height:180px;background-size:cover;background-position:center;position:relative;background-color:#28364b}}.food-photo:after{{content:'';position:absolute;inset:0;background:linear-gradient(0deg,#0005,transparent 65%)}}.food-badge{{position:absolute;z-index:1;top:12px;left:12px;background:#fff;color:#ad263b;border-radius:6px;padding:6px 9px;font-size:10px;font-weight:900}}
    .food-info{{padding:15px}}.food-title{{display:flex;justify-content:space-between;gap:8px;align-items:start}}.food-title h3{{font-size:17px;margin:0}}.food-rating{{white-space:nowrap;background:#198754;color:white;border-radius:6px;padding:4px 6px;font-size:11px;font-weight:900}}.food-info p{{font-size:12px;color:#aab6c9;line-height:1.5;min-height:36px;margin:9px 0 14px}}.food-bottom{{display:flex;justify-content:space-between;align-items:center}}.food-bottom strong{{font-size:18px}}.add-food{{background:#fff;color:#d9364d;border:1px solid #e6a1aa;padding:8px 17px;border-radius:8px;font-weight:900}}.cart-strip{{display:flex;justify-content:space-between;align-items:center;gap:12px;background:#1c293d;border:1px solid #3b4a63;padding:14px 17px;border-radius:12px;margin:20px 0}}
    @media(max-width:850px){{.food-grid{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}@media(max-width:560px){{.food-grid{{grid-template-columns:1fr 1fr;gap:10px}}.food-photo{{height:130px}}.food-info{{padding:10px}}.food-title{{display:block}}.food-title h3{{font-size:14px;margin-bottom:7px}}.food-info p{{font-size:11px;min-height:50px}}.food-bottom strong{{font-size:15px}}.add-food{{padding:7px 10px;font-size:11px}}.food-hero{{padding:24px 20px}}.food-hero:after{{font-size:70px}}}}
    </style>
    <section class="food-hero"><p class="tag" style="color:#ffd5da">MOVIERIDE FOOD</p><h1>Good food. Great movie.</h1><p>Order your favourites before the show. Browse South Indian tiffin, meals, snacks and drinks.</p></section>
    <div class="cart-strip"><div><b>{count} item(s) in your cart</b><div class="muted small">Add snacks for your movie time</div></div><a class="btn red" href="{url_for('food_cart')}">VIEW CART →</a></div>
    <div class="sectionhead"><div><p class="tag">TASTY PICKS</p><h2>Explore the menu</h2></div><span class="muted small">Demo food menu</span></div>
    <div class="food-search"><input id="foodSearch" type="search" placeholder="Search dosa, biriyani, parotta..."></div>
    <div class="food-cats"><button class="food-cat active" data-filter="all">All</button><button class="food-cat" data-filter="south indian">South Indian</button><button class="food-cat" data-filter="meals & rice">Meals & Rice</button><button class="food-cat" data-filter="snacks">Snacks</button><button class="food-cat" data-filter="drinks">Drinks</button></div>
    <section class="food-grid" id="foodGrid">{cards}</section><p id="noFood" class="muted empty" style="display:none">No food found. Try another search.</p>
    <script>
    const foodSearch=document.getElementById('foodSearch');const foodCards=[...document.querySelectorAll('.food-card')];let activeFood='all';
    function filterFood(){{const q=foodSearch.value.toLowerCase().trim();let n=0;foodCards.forEach(c=>{{const ok=(c.dataset.name+' '+c.dataset.category).includes(q)&&(activeFood==='all'||c.dataset.category===activeFood);c.style.display=ok?'':'none';if(ok)n++;}});document.getElementById('noFood').style.display=n?'none':'block';}}
    foodSearch.addEventListener('input',filterFood);document.querySelectorAll('.food-cat').forEach(b=>b.addEventListener('click',()=>{{document.querySelectorAll('.food-cat').forEach(x=>x.classList.remove('active'));b.classList.add('active');activeFood=b.dataset.filter;filterFood();}}));
    </script>'''
    return page(content, 'Food & Drinks')


@app.route('/food/add/<int:item_id>', methods=['POST'])
def food_add(item_id):
    if not login_required():
        return redirect(url_for('login'))
    item = next((x for x in FOOD_ITEMS if x['id'] == item_id), None)
    if not item:
        abort(404)
    cart = session.get('food_cart', {})
    key = str(item_id)
    cart[key] = min(int(cart.get(key, 0)) + 1, 20)
    session['food_cart'] = cart
    flash(item['name'] + ' added to your cart.')
    return redirect(url_for('food'))


@app.route('/food/cart', methods=['GET', 'POST'])
def food_cart():
    if not login_required():
        return redirect(url_for('login'))
    cart = session.get('food_cart', {})
    if request.method == 'POST':
        action = request.form.get('action', '')
        item_id = request.form.get('item_id', '')
        if action == 'remove':
            cart.pop(item_id, None)
        elif action == 'update' and item_id in cart:
            try:
                qty = int(request.form.get('quantity', '1'))
                if qty <= 0: cart.pop(item_id, None)
                else: cart[item_id] = min(qty, 20)
            except ValueError:
                flash('Please enter a valid quantity.')
        session['food_cart'] = cart
        return redirect(url_for('food_cart'))
    rows = []
    total = 0
    for key, qty in cart.items():
        item = next((x for x in FOOD_ITEMS if str(x['id']) == key), None)
        if item:
            subtotal = item['price'] * int(qty)
            total += subtotal
            rows.append((item, int(qty), subtotal))
    if not rows:
        body = '<div class="card empty"><h2>Your cart is empty</h2><p class="muted">Add dosa, biriyani or your favourite snacks.</p><a class="btn red" href="/food">EXPLORE FOOD</a></div>'
    else:
        lines = ''
        for item, qty, subtotal in rows:
            lines += f'''<article class="theatre"><div class="row" style="justify-content:space-between"><div><h3>{html.escape(item['name'])}</h3><span class="muted small">₹{item['price']} each</span></div><b>₹{subtotal}</b></div><div class="row" style="justify-content:space-between;margin-top:12px"><form method="post" class="row"><input type="hidden" name="item_id" value="{item['id']}"><input type="hidden" name="action" value="update"><input name="quantity" type="number" min="0" max="20" value="{qty}" style="width:75px;padding:9px;border-radius:8px;border:1px solid #394862;background:#0c1424;color:white"><button class="btn dark">UPDATE</button></form><form method="post"><input type="hidden" name="item_id" value="{item['id']}"><input type="hidden" name="action" value="remove"><button class="btn dark">REMOVE</button></form></div></article>'''
        body = f'''{lines}<section class="card" style="margin-top:18px"><div class="summary"><span>Subtotal</span><b>₹{total}</b></div><div class="summary"><span>Delivery / service</span><b>₹0</b></div><div class="summary"><strong>Total</strong><b style="color:#ff7182;font-size:20px">₹{total}</b></div><form method="post" action="{url_for('food_checkout')}"><button class="btn red full" style="margin-top:18px">PLACE DEMO ORDER · ₹{total}</button></form></section>'''
    content = f'''<div class="sectionhead"><div><p class="tag">YOUR FOOD ORDER</p><h1>My Cart</h1></div><a class="btn dark" href="/food">ADD MORE</a></div>{body}'''
    return page(content, 'Food Cart')


@app.route('/food/checkout', methods=['POST'])
def food_checkout():
    if not login_required():
        return redirect(url_for('login'))
    cart = session.get('food_cart', {})
    order_lines = []
    total = 0
    for key, qty in cart.items():
        item = next((x for x in FOOD_ITEMS if str(x['id']) == key), None)
        if item:
            subtotal = item['price'] * int(qty)
            total += subtotal
            order_lines.append(f"{item['name']} × {qty} — ₹{subtotal}")
    if not order_lines:
        flash('Your cart is empty.')
        return redirect(url_for('food'))
    session['pending_food_order'] = {'lines': order_lines, 'total': total, 'time': datetime.now().strftime('%d %b %Y, %I:%M %p')}
    return redirect(url_for('food_payment'))


@app.route('/food/payment')
def food_payment():
    if not login_required():
        return redirect(url_for('login'))
    order = session.get('pending_food_order')
    if not order:
        return redirect(url_for('food_cart'))
    upi_id = os.environ.get('MOVIERIDE_UPI_ID', '').strip()
    amount = int(order['total'])
    if upi_id:
        from urllib.parse import urlencode
        params = urlencode({'pa': upi_id, 'pn': 'MovieRide', 'am': f'{amount:.2f}', 'cu': 'INR', 'tn': 'MovieRide Food Order'})
        gpay_link = 'gpay://upi/pay?' + params
        upi_link = 'upi://pay?' + params
        payment_area = f'''<a class="btn full" style="background:#fff;color:#202124;margin:8px 0" href="{html.escape(gpay_link, quote=True)}">GOOGLE PAY</a><a class="btn dark full" href="{html.escape(upi_link, quote=True)}">OTHER UPI APPS</a><p class="muted small">Your UPI app will open with the amount and merchant details. Check the receiver name and amount in the app before approving.</p>'''
    else:
        payment_area = '''<div class="notice">GPay is ready to connect, but the merchant UPI ID has not been configured. Set the MOVIERIDE_UPI_ID environment variable to your own merchant UPI ID. Do not enter a UPI PIN or OTP on this website.</div>'''
    content = f'''<section class="card form"><p class="tag">SECURE PAYMENT</p><h1>Choose payment method</h1><p class="muted">MovieRide Food Order</p><div class="summary"><span>Order total</span><b style="font-size:24px;color:#ff7182">₹{amount}</b></div>{payment_area}<form method="post" action="{url_for('food_payment_submitted')}"><button class="btn red full" style="margin-top:14px">I HAVE COMPLETED PAYMENT</button></form><p class="notice">Student project integration: this demo cannot verify UPI transactions automatically. Selecting the button above records the order as awaiting payment verification, not as paid.</p><a class="muted small" href="{url_for('food_cart')}">← Return to cart</a></section>'''
    return page(content, 'Food payment')


@app.route('/food/payment-submitted', methods=['POST'])
def food_payment_submitted():
    if not login_required():
        return redirect(url_for('login'))
    order = session.get('pending_food_order')
    if not order:
        return redirect(url_for('food'))
    order['payment_status'] = 'Awaiting verification'
    con = db()
    cur = con.execute('INSERT INTO food_orders(user_id,items,total,status,payment_status,created_at) VALUES(?,?,?,?,?,?)',
                      (session['user_id'], '\n'.join(order['lines']), int(order['total']), 'Order placed', 'Awaiting verification', datetime.now().isoformat(timespec='seconds')))
    order['id'] = cur.lastrowid
    con.commit()
    con.close()
    session['last_food_order'] = order
    session.pop('pending_food_order', None)
    session['food_cart'] = {}
    return redirect(url_for('food_order_done'))


@app.route('/food/order-confirmed')
def food_order_done():
    if not login_required():
        return redirect(url_for('login'))
    order = session.get('last_food_order')
    if not order:
        return redirect(url_for('food'))
    lines = ''.join(f'<div class="summary"><span>{html.escape(line)}</span></div>' for line in order['lines'])
    content = f'''<section class="card" style="max-width:650px;margin:20px auto"><p class="tag">MOVIERIDE FOOD</p><h1>Order placed! ✓</h1><p class="muted">Your demo food order has been created.</p>{lines}<div class="summary"><b>Total</b><b style="color:#ff7182">₹{order['total']}</b></div><p class="notice">Demo order only. Payment status: {html.escape(order.get("payment_status", "Not paid"))}. UPI payments are not automatically verified and this order is not sent to a real restaurant.</p><a class="btn red" href="/food">ORDER MORE</a> <a class="btn dark" href="{url_for('food_tracking')}">TRACK ORDER</a> <a class="btn dark" href="/home">BACK TO MOVIES</a></section>'''
    return page(content, 'Food order confirmed')


# -------------------- MOVIERIDE FEATURE ADD-ONS --------------------
def admin_required():
    if not session.get('user_id'):
        flash('Please login first.')
        return redirect(url_for('login'))
    con = db()
    row = con.execute('SELECT is_admin FROM users WHERE id=?', (session['user_id'],)).fetchone()
    con.close()
    if not row or not row['is_admin']:
        abort(403)
    return None


@app.route('/movie/<int:movie_id>')
def movie_details(movie_id):
    if not login_required(): return redirect(url_for('login'))
    movie = get_movie(movie_id)
    if not movie: abort(404)
    from urllib.parse import quote_plus
    search_url = 'https://www.youtube.com/results?search_query=' + quote_plus(movie['name'] + ' official trailer')
    content = f'''<section class="card"><p class="tag">MOVIERIDE EXCLUSIVE</p><h1>{html.escape(movie['name'])}</h1><p class="muted">{html.escape(movie['language'])} · {html.escape(movie['genre'])} · {html.escape(movie['duration'])}</p><p>{html.escape(movie['description'])}</p><div class="hero-actions"><a class="btn" href="{search_url}" target="_blank" rel="noopener">WATCH TRAILER ON YOUTUBE</a><a class="btn dark" href="{url_for('booking',movie_id=movie_id)}">BOOK TICKETS</a></div><p class="notice">Trailer opens YouTube search results so the current official trailer can be selected. MovieRide does not host copyrighted trailers.</p></section>'''
    return page(content, 'Movie details')


@app.route('/wishlist')
def wishlist():
    if not login_required(): return redirect(url_for('login'))
    con = db()
    rows = con.execute('SELECT movie_id FROM wishlists WHERE user_id=? ORDER BY created_at DESC', (session['user_id'],)).fetchall()
    con.close()
    saved = [get_movie(r['movie_id']) for r in rows]
    saved = [m for m in saved if m]
    cards = ''.join(f'''<article class="theatre"><h3>{html.escape(m['name'])}</h3><p class="muted small">{html.escape(m['language'])} · {html.escape(m['genre'])}</p><div class="hero-actions"><a class="btn" href="{url_for('booking',movie_id=m['id'])}">BOOK NOW</a><form method="post" action="{url_for('wishlist_toggle',movie_id=m['id'])}"><button class="btn dark">REMOVE</button></form></div></article>''' for m in saved)
    if not cards: cards='<div class="card empty"><h3>Your wishlist is empty</h3><p class="muted">Save movies you want to watch.</p><a class="btn" href="/home">EXPLORE MOVIES</a></div>'
    return page(f'<div class="sectionhead"><div><p class="tag">SAVED MOVIES</p><h1>My Wishlist ♡</h1></div></div>{cards}', 'Wishlist')


@app.route('/wishlist/toggle/<int:movie_id>', methods=['POST'])
def wishlist_toggle(movie_id):
    if not login_required(): return redirect(url_for('login'))
    if not get_movie(movie_id): abort(404)
    con = db()
    exists = con.execute('SELECT 1 FROM wishlists WHERE user_id=? AND movie_id=?', (session['user_id'], movie_id)).fetchone()
    if exists:
        con.execute('DELETE FROM wishlists WHERE user_id=? AND movie_id=?', (session['user_id'], movie_id))
        flash('Movie removed from wishlist.')
    else:
        con.execute('INSERT INTO wishlists(user_id,movie_id,created_at) VALUES(?,?,?)', (session['user_id'], movie_id, datetime.now().isoformat(timespec='seconds')))
        flash('Movie added to wishlist.')
    con.commit(); con.close()
    return redirect(request.referrer or url_for('wishlist'))


@app.route('/ticket/<int:booking_id>/qr')
def ticket_qr(booking_id):
    if not login_required(): return redirect(url_for('login'))
    con=db(); b=con.execute('SELECT * FROM bookings WHERE id=? AND user_id=?',(booking_id,session['user_id'])).fetchone(); con.close()
    if not b: abort(404)
    try:
        import qrcode
        from flask import send_file
        payload=f"MOVIERIDE DEMO TICKET | MR-{b['id']:06d} | {b['movie']} | {b['theatre']} | {b['show_date']} {b['show_time']} | Seats {b['seats']}"
        img=qrcode.make(payload); output=io.BytesIO(); img.save(output,format='PNG'); output.seek(0)
        return send_file(output,mimetype='image/png',download_name=f"MovieRide_QR_{b['id']}.png")
    except ImportError:
        return page('<section class="card"><h2>QR package not installed</h2><p>Run: <code>py -m pip install qrcode[pil]</code></p></section>', 'QR setup')


@app.route('/ticket/<int:booking_id>/pdf')
def ticket_pdf(booking_id):
    if not login_required(): return redirect(url_for('login'))
    con=db(); b=con.execute('SELECT * FROM bookings WHERE id=? AND user_id=?',(booking_id,session['user_id'])).fetchone(); con.close()
    if not b: abort(404)
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
        from flask import send_file
        output=io.BytesIO(); pdf=canvas.Canvas(output,pagesize=A4)
        pdf.setTitle(f"MovieRide Ticket MR-{b['id']:06d}")
        pdf.setFont('Helvetica-Bold',22); pdf.drawString(55,790,'MOVIERIDE')
        pdf.setFont('Helvetica-Bold',16); pdf.drawString(55,745,'MOVIE RESERVATION')
        pdf.setFont('Helvetica',12)
        lines=[f"Booking ID: MR-{b['id']:06d}",f"Movie: {b['movie']}",f"Theatre: {b['theatre']}",f"Date: {b['show_date']}",f"Showtime: {b['show_time']}",f"Seats: {b['seats']}",f"Total: INR {b['total']}",f"Status: {b['status']}"]
        y=705
        for line in lines: pdf.drawString(60,y,line); y-=28
        pdf.setFont('Helvetica-Oblique',9); pdf.drawString(55,480,'Student project demo reservation only. Not a theatre-issued ticket; no payment verified.')
        pdf.save(); output.seek(0)
        return send_file(output,mimetype='application/pdf',as_attachment=True,download_name=f"MovieRide_Ticket_{b['id']}.pdf")
    except ImportError:
        return page('<section class="card"><h2>PDF package not installed</h2><p>Run: <code>py -m pip install reportlab</code></p></section>', 'PDF setup')


@app.route('/food/tracking')
def food_tracking():
    if not login_required(): return redirect(url_for('login'))
    con=db(); orders=con.execute('SELECT * FROM food_orders WHERE user_id=? ORDER BY id DESC',(session['user_id'],)).fetchall(); con.close()
    cards=''
    for o in orders:
        cards+=f'''<article class="theatre"><div class="row" style="justify-content:space-between"><h3>Food Order #{o['id']:05d}</h3><span class="chip">{html.escape(o['status'])}</span></div><p class="muted small">{html.escape(o['created_at'])}</p><p>{html.escape(o['items']).replace(chr(10),'<br>')}</p><div class="summary"><span>Total</span><b>₹{o['total']}</b></div><p class="muted small">Payment: {html.escape(o['payment_status'])}</p></article>'''
    if not cards: cards='<div class="card empty"><h3>No food orders yet</h3><a class="btn red" href="/food">ORDER FOOD</a></div>'
    return page(f'<div class="sectionhead"><div><p class="tag">ORDER UPDATES</p><h1>Food Order Tracking</h1></div></div>{cards}<p class="notice">Demo tracking: order status is updated by the MovieRide admin. No real restaurant delivery partner is connected.</p>', 'Food tracking')


@app.route('/admin')
def admin_dashboard():
    denied=admin_required()
    if denied: return denied
    con=db()
    users=con.execute('SELECT COUNT(*) n FROM users').fetchone()['n']
    bookings=con.execute('SELECT COUNT(*) n FROM bookings').fetchone()['n']
    orders=con.execute('SELECT COUNT(*) n FROM food_orders').fetchone()['n']
    booking_rows=con.execute('SELECT b.*,u.name customer FROM bookings b JOIN users u ON u.id=b.user_id ORDER BY b.id DESC LIMIT 30').fetchall()
    food_rows=con.execute('SELECT f.*,u.name customer FROM food_orders f JOIN users u ON u.id=f.user_id ORDER BY f.id DESC LIMIT 30').fetchall()
    coupon_rows=con.execute('SELECT * FROM coupons ORDER BY code').fetchall()
    con.close()
    br=''.join(f'''<tr><td>MR-{b['id']:06d}</td><td>{html.escape(b['customer'])}</td><td>{html.escape(b['movie'])}</td><td>{b['show_date']}</td><td>₹{b['total']}</td><td>{html.escape(b['status'])}</td></tr>''' for b in booking_rows)
    fr=''.join(f'''<tr><td>#{o['id']}</td><td>{html.escape(o['customer'])}</td><td>₹{o['total']}</td><td>{html.escape(o['status'])}</td><td><form method="post" action="{url_for('admin_food_status',order_id=o['id'])}" class="row"><select name="status"><option>Order placed</option><option>Preparing</option><option>Ready for pickup</option><option>Completed</option><option>Cancelled</option></select><button class="btn">UPDATE</button></form></td></tr>''' for o in food_rows)
    cr=''.join(f'''<tr><td>{html.escape(c['code'])}</td><td>{c['discount_percent']}%</td><td>{'Active' if c['active'] else 'Inactive'}</td></tr>''' for c in coupon_rows)
    content=f'''<div class="sectionhead"><div><p class="tag">CONTROL CENTRE</p><h1>Admin Dashboard</h1></div></div><div class="moviegrid"><div class="card"><p class="tag">USERS</p><h1>{users}</h1></div><div class="card"><p class="tag">MOVIE BOOKINGS</p><h1>{bookings}</h1></div><div class="card"><p class="tag">FOOD ORDERS</p><h1>{orders}</h1></div></div><div class="sectionhead"><h2>Food order status</h2></div><div class="card" style="overflow:auto"><table><tr><th>Order</th><th>Customer</th><th>Total</th><th>Status</th><th>Update</th></tr>{fr or '<tr><td colspan="5">No food orders</td></tr>'}</table></div><div class="sectionhead"><h2>Movie bookings</h2></div><div class="card" style="overflow:auto"><table><tr><th>ID</th><th>Customer</th><th>Movie</th><th>Date</th><th>Total</th><th>Status</th></tr>{br or '<tr><td colspan="6">No bookings</td></tr>'}</table></div><div class="sectionhead"><h2>Coupons</h2></div><div class="card"><table><tr><th>Code</th><th>Discount</th><th>Status</th></tr>{cr}</table><form method="post" action="{url_for('admin_coupon_add')}" class="row" style="margin-top:16px"><input name="code" placeholder="NEWCODE" required maxlength="20"><input name="discount" type="number" min="1" max="80" placeholder="Discount %" required><button class="btn">ADD COUPON</button></form></div>'''
    return page(content,'Admin dashboard')


@app.route('/admin/food/<int:order_id>/status', methods=['POST'])
def admin_food_status(order_id):
    denied=admin_required()
    if denied: return denied
    status=request.form.get('status','')
    allowed={'Order placed','Preparing','Ready for pickup','Completed','Cancelled'}
    if status not in allowed: abort(400)
    con=db(); con.execute('UPDATE food_orders SET status=? WHERE id=?',(status,order_id)); con.commit(); con.close()
    flash('Food order status updated.')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/coupon/add', methods=['POST'])
def admin_coupon_add():
    denied=admin_required()
    if denied: return denied
    code=re.sub(r'[^A-Z0-9]','',request.form.get('code','').upper())
    try: discount=int(request.form.get('discount','0'))
    except ValueError: discount=0
    if not code or not 1<=discount<=80:
        flash('Enter a coupon code and discount between 1 and 80%.')
    else:
        con=db(); con.execute('INSERT OR REPLACE INTO coupons(code,discount_percent,active) VALUES(?,?,1)',(code,discount)); con.commit(); con.close(); flash('Coupon saved.')
    return redirect(url_for('admin_dashboard'))



@app.route('/friends')
def friends():
    if not login_required():
        return redirect(url_for('login'))
    me = current_user()
    con = db()
    people = con.execute('SELECT id,name,district FROM users WHERE id<>? AND COALESCE(district,\'Erode\')=? ORDER BY name LIMIT 60', (session['user_id'], me['district'])).fetchall()
    incoming = con.execute("SELECT fr.id,u.name,fr.created_at FROM friend_requests fr JOIN users u ON u.id=fr.sender_id WHERE fr.receiver_id=? AND fr.status='pending' ORDER BY fr.id DESC", (session['user_id'],)).fetchall()
    outgoing = con.execute("SELECT receiver_id FROM friend_requests WHERE sender_id=? AND status='pending'", (session['user_id'],)).fetchall()
    accepted = con.execute('''SELECT c.id AS conversation_id, CASE WHEN c.user1_id=? THEN c.user2_id ELSE c.user1_id END AS friend_id, u.name AS friend_name FROM conversations c JOIN users u ON u.id=CASE WHEN c.user1_id=? THEN c.user2_id ELSE c.user1_id END WHERE c.user1_id=? OR c.user2_id=? ORDER BY u.name''', (session['user_id'],session['user_id'],session['user_id'],session['user_id'])).fetchall()
    con.close()
    outgoing_ids={r['receiver_id'] for r in outgoing}
    accepted_ids={r['friend_id'] for r in accepted}
    request_cards=''
    for r in incoming:
        request_cards += f'''<article class="theatre"><div class="row" style="justify-content:space-between"><div><h3>{html.escape(r['name'])}</h3><p class="muted small">Friend request · {html.escape(r['created_at'][:16])}</p></div><form method="post" action="{url_for('friend_respond',request_id=r['id'])}" class="row"><button name="action" value="accept" class="btn">ACCEPT</button><button name="action" value="decline" class="btn dark">DECLINE</button></form></div></article>'''
    if not request_cards:
        request_cards='<p class="muted small">No new friend requests.</p>'
    friend_cards=''
    for person in people:
        pid=person['id']; pname=html.escape(person['name'])
        if pid in accepted_ids:
            conv=next(x['conversation_id'] for x in accepted if x['friend_id']==pid)
            action=f'<a class="btn" href="{url_for("chat_room",conversation_id=conv)}">OPEN CHAT</a>'
            status='<span class="chip">Connected</span>'
        elif pid in outgoing_ids:
            action='<span class="chip">Request pending</span>'; status=''
        else:
            action=f'<form method="post" action="{url_for("friend_request",user_id=pid)}"><button class="btn dark">ADD FRIEND</button></form>'
            status=''
        friend_cards += f'''<article class="theatre"><div class="row" style="justify-content:space-between"><div><h3>{pname}</h3><p class="muted small">{html.escape(person['district'])} district · MovieRide member</p></div><div>{status}{action}</div></div></article>'''
    if not friend_cards:
        friend_cards='<div class="card empty"><h3>No members found in your district yet</h3><p class="muted">Other accounts in your district will appear here.</p></div>'
    connected=''.join(f'''<article class="theatre"><div class="row" style="justify-content:space-between"><h3>{html.escape(f['friend_name'])}</h3><a class="btn" href="{url_for('chat_room',conversation_id=f['conversation_id'])}">MESSAGE</a></div></article>''' for f in accepted)
    if not connected: connected='<p class="muted small">You have no accepted connections yet.</p>'
    content=f'''<div class="sectionhead"><div><p class="tag">MOVIERIDE COMMUNITY</p><h1>Friends & Chat</h1><p class="muted">Connect only with people you know. Profiles show district only; phone numbers and exact locations are never displayed.</p></div></div><section class="card"><h2>Friend requests</h2>{request_cards}</section><div class="sectionhead"><div><p class="tag">YOUR CONNECTIONS</p><h2>Friends</h2></div></div>{connected}<div class="sectionhead"><div><p class="tag">SAME DISTRICT</p><h2>MovieRide members · {html.escape(me['district'])}</h2></div></div>{friend_cards}<p class="notice">Safety reminder: do not share passwords, OTPs, phone numbers, home addresses or live location in chat. This is a student-project demo; connect only with people you personally know.</p>'''
    return page(content,'Friends & Chat')


@app.route('/friends/request/<int:user_id>', methods=['POST'])
def friend_request(user_id):
    if not login_required(): return redirect(url_for('login'))
    if user_id == session['user_id']: abort(400)
    con=db()
    me=con.execute('SELECT district FROM users WHERE id=?',(session['user_id'],)).fetchone()
    other=con.execute('SELECT id,district FROM users WHERE id=?',(user_id,)).fetchone()
    if not other or not me or other['district'] != me['district']:
        con.close(); flash('You can only connect with members in your district.'); return redirect(url_for('friends'))
    existing=con.execute("SELECT * FROM friend_requests WHERE (sender_id=? AND receiver_id=?) OR (sender_id=? AND receiver_id=?) ORDER BY id DESC LIMIT 1",(session['user_id'],user_id,user_id,session['user_id'])).fetchone()
    if existing and existing['status']=='accepted':
        flash('You are already connected.')
    elif existing and existing['status']=='pending':
        flash('A friend request is already pending.')
    else:
        row=con.execute('SELECT id FROM friend_requests WHERE sender_id=? AND receiver_id=?',(session['user_id'],user_id)).fetchone()
        if row:
            con.execute("UPDATE friend_requests SET status='pending',created_at=? WHERE id=?",(datetime.now().isoformat(timespec='seconds'),row['id']))
        else:
            con.execute('INSERT INTO friend_requests(sender_id,receiver_id,status,created_at) VALUES(?,?,?,?)',(session['user_id'],user_id,'pending',datetime.now().isoformat(timespec='seconds')))
        flash('Friend request sent.')
    con.commit(); con.close()
    return redirect(url_for('friends'))


@app.route('/friends/respond/<int:request_id>', methods=['POST'])
def friend_respond(request_id):
    if not login_required(): return redirect(url_for('login'))
    action=request.form.get('action','')
    if action not in {'accept','decline'}: abort(400)
    con=db()
    req=con.execute("SELECT * FROM friend_requests WHERE id=? AND receiver_id=? AND status='pending'",(request_id,session['user_id'])).fetchone()
    if not req:
        con.close(); abort(404)
    if action=='accept':
        con.execute("UPDATE friend_requests SET status='accepted' WHERE id=?",(request_id,))
        a,b=sorted((req['sender_id'],req['receiver_id']))
        con.execute('INSERT OR IGNORE INTO conversations(user1_id,user2_id,created_at) VALUES(?,?,?)',(a,b,datetime.now().isoformat(timespec='seconds')))
        flash('Friend request accepted. You can now chat.')
    else:
        con.execute("UPDATE friend_requests SET status='declined' WHERE id=?",(request_id,))
        flash('Friend request declined.')
    con.commit(); con.close()
    return redirect(url_for('friends'))


def get_conversation_for_user(conversation_id, user_id):
    con=db()
    row=con.execute('SELECT * FROM conversations WHERE id=? AND (user1_id=? OR user2_id=?)',(conversation_id,user_id,user_id)).fetchone()
    con.close()
    return row


@app.route('/chat/<int:conversation_id>')
def chat_room(conversation_id):
    if not login_required(): return redirect(url_for('login'))
    convo=get_conversation_for_user(conversation_id,session['user_id'])
    if not convo: abort(404)
    other_id=convo['user2_id'] if convo['user1_id']==session['user_id'] else convo['user1_id']
    con=db()
    other=con.execute('SELECT name FROM users WHERE id=?',(other_id,)).fetchone()
    rows=con.execute('SELECT m.*,u.name sender_name FROM chat_messages m JOIN users u ON u.id=m.sender_id WHERE m.conversation_id=? ORDER BY m.id',(conversation_id,)).fetchall()
    con.close()
    items=''.join(f'''<div class="theatre" data-message-id="{m['id']}"><b>{html.escape(m['sender_name'])}</b><p style="margin:7px 0">{html.escape(m['body'])}</p><span class="muted small">{html.escape(m['created_at'][11:16])}</span></div>''' for m in rows)
    if not items: items='<p id="emptyChat" class="muted small">No messages yet. Say hello!</p>'
    title=html.escape(other['name'] if other else 'Friend')
    send_url=url_for("chat_send", conversation_id=conversation_id)
    updates_url=url_for("chat_updates", conversation_id=conversation_id)
    content='''<div class="sectionhead"><div><p class="tag">PRIVATE FRIEND CHAT</p><h1>__TITLE__</h1><p class="muted small">Chat is available only after a friend request is accepted.</p></div><a class="btn dark" href="/friends">BACK TO FRIENDS</a></div><section class="card"><div id="chatMessages" style="max-height:430px;overflow:auto">__ITEMS__</div><form id="chatForm" class="row" style="margin-top:16px"><input id="chatText" name="body" maxlength="1000" required placeholder="Write a message..." style="flex:1;min-width:180px;padding:13px;border-radius:9px;border:1px solid #394862;background:#0c1424;color:white"><button class="btn">SEND</button></form><p class="notice">Keep personal information private. Do not share phone numbers, passwords, OTPs, home addresses or live location.</p></section><script>
const box=document.getElementById('chatMessages'), form=document.getElementById('chatForm'), input=document.getElementById('chatText');let lastId=Math.max(0,...[...box.querySelectorAll('[data-message-id]')].map(x=>Number(x.dataset.messageId)||0));
function addMessage(m){const empty=document.getElementById('emptyChat');if(empty)empty.remove();const card=document.createElement('div');card.className='theatre';card.dataset.messageId=m.id;const who=document.createElement('b');who.textContent=m.sender;const body=document.createElement('p');body.style.margin='7px 0';body.textContent=m.body;const time=document.createElement('span');time.className='muted small';time.textContent=m.time;card.append(who,body,time);box.append(card);box.scrollTop=box.scrollHeight;lastId=Math.max(lastId,m.id)}
form.addEventListener('submit',async e=>{e.preventDefault();const body=input.value.trim();if(!body)return;const data=new URLSearchParams({body});const res=await fetch('__SEND_URL__',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:data});if(res.ok){const m=await res.json();addMessage(m);input.value='';}});
async function poll(){try{const res=await fetch('__UPDATES_URL__?after='+lastId);if(res.ok){const data=await res.json();data.messages.forEach(addMessage);}}catch(e){}}setInterval(poll,3000);box.scrollTop=box.scrollHeight;
</script>'''
    content=content.replace('__TITLE__',title).replace('__ITEMS__',items).replace('__SEND_URL__',send_url).replace('__UPDATES_URL__',updates_url)
    return page(content,'Chat')


@app.route('/chat/<int:conversation_id>/send', methods=['POST'])
def chat_send(conversation_id):
    if not login_required(): return jsonify({'error':'login required'}),401
    if not get_conversation_for_user(conversation_id,session['user_id']): return jsonify({'error':'not found'}),404
    body=request.form.get('body','').strip()
    if not body or len(body)>1000: return jsonify({'error':'Message must be 1 to 1000 characters.'}),400
    created=datetime.now().isoformat(timespec='seconds')
    con=db(); cur=con.execute('INSERT INTO chat_messages(conversation_id,sender_id,body,created_at) VALUES(?,?,?,?)',(conversation_id,session['user_id'],body,created)); message_id=cur.lastrowid; con.commit(); con.close()
    me=current_user()
    return jsonify({'id':message_id,'sender':me['name'],'body':body,'time':created[11:16]})


@app.route('/chat/<int:conversation_id>/updates')
def chat_updates(conversation_id):
    if not login_required(): return jsonify({'error':'login required'}),401
    if not get_conversation_for_user(conversation_id,session['user_id']): return jsonify({'error':'not found'}),404
    try: after=max(0,int(request.args.get('after','0')))
    except ValueError: after=0
    con=db(); rows=con.execute('SELECT m.id,m.body,m.created_at,u.name sender FROM chat_messages m JOIN users u ON u.id=m.sender_id WHERE m.conversation_id=? AND m.id>? ORDER BY m.id LIMIT 100',(conversation_id,after)).fetchall(); con.close()
    return jsonify({'messages':[{'id':r['id'],'body':r['body'],'sender':r['sender'],'time':r['created_at'][11:16]} for r in rows]})


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


@app.errorhandler(404)
def not_found(_error):
    return page('<section class="card empty"><h1>Page not found</h1><p class="muted">The page you are looking for is unavailable.</p><a class="btn" href="/home">GO TO MOVIES</a></section>', 'Not found'), 404


if __name__ == '__main__':
    init_db()
    print('MovieRide database:', DB_NAME)
    print('Open http://127.0.0.1:5000 in your browser')
    app.run(debug=True)
