import os
from functools import wraps
from urllib.parse import quote_plus

from flask import Flask, render_template, request, redirect, flash, session, url_for, jsonify
from flask_sqlalchemy import SQLAlchemy
import requests
import feedparser
import yfinance as yf
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv("SECRET_KEY", "your_secret_key")

# ------------------------------
# DATABASE CONFIG
# ------------------------------
DB_USER = os.getenv("DB_USER", "root")
DB_PASS = os.getenv("DB_PASS", "User@121")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_NAME = os.getenv("DB_NAME", "financial_hub")

DB_PASS_ESC = quote_plus(DB_PASS)
app.config["SQLALCHEMY_DATABASE_URI"] = f"mysql+pymysql://{DB_USER}:{DB_PASS_ESC}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# ------------------------------
# DATABASE MODELS
# ------------------------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)

# ------------------------------
# LOGIN REQUIRED DECORATOR
# ------------------------------
def login_required(f):
    @wraps(f)
    def check(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please login to continue.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return check

# ------------------------------
# HELPER FUNCTIONS
# ------------------------------
def get_crypto_prices(coins):
    try:
        url = "https://api.coingecko.com/api/v3/coins/markets"
        params = {"vs_currency": "usd", "ids": ",".join(coins)}
        r = requests.get(url, params=params, timeout=8)
        return r.json()
    except Exception as e:
        return {"error": str(e)}

def get_stock_prices(tickers):
    out = {}
    for t in tickers:
        try:
            tk = yf.Ticker(t)
            hist = tk.history(period="1d")
            if not hist.empty:
                price = float(hist["Close"].iloc[-1])
            else:
                info = tk.info
                price = info.get("regularMarketPrice") or info.get("previousClose")
            out[t] = {"price": price}
        except Exception as e:
            out[t] = {"error": str(e)}
    return out

def convert_currency(frm, to, amt):
    try:
        url = f"https://open.er-api.com/v6/latest/{frm}"
        data = requests.get(url, timeout=8).json()

        if data.get("result") != "success":
            return {"error": "API failed"}

        rate = data["rates"].get(to.upper())
        if not rate:
            return {"error": "Invalid currency"}

        return {"converted": round(float(amt) * rate, 4), "rate": rate}
    except Exception as e:
        return {"error": str(e)}

def calculate_emi(P, R, Y):
    try:
        P = float(P)
        R = float(R)
        months = int(float(Y) * 12)

        m = R / (12 * 100)
        if months <= 0:
            return {"error": "Invalid tenure"}

        if m == 0:
            emi = P / months
        else:
            emi = P * m * (1 + m)**months / ((1 + m)**months - 1)

        return {"emi": round(emi, 2)}
    except Exception as e:
        return {"error": str(e)}

def invest_logic(body):
    risk = (body.get("risk") or "medium").lower()
    if risk == "low":
        return {"profile": "Low Risk", "ideas": ["FD/Bonds 60%", "Index Funds 40%"]}
    if risk == "high":
        return {"profile": "High Risk", "ideas": ["Growth Stocks 60%", "Crypto 25%", "ETFs 15%"]}
    return {"profile": "Medium Risk", "ideas": ["Index Funds 50%", "Large Cap 30%", "Mid Cap 20%"]}

def get_news():
    FEEDS = [
        "https://economictimes.indiatimes.com/rssfeeds/105273285.cms",
        "https://www.business-standard.com/rss/latest.rss",
        "https://www.moneycontrol.com/rss/latestnews.xml",
        "https://www.livemint.com/rss/news"
    ]
    items = []
    for URL in FEEDS:
        feed = feedparser.parse(URL)
        for e in feed.entries[:5]:
            items.append({
                "title": e.title,
                "link": e.link,
                "source": URL.split("//")[1].split("/")[0]
            })
    return items

# -------------------------------------------
# AUTH ROUTES
# -------------------------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        u = request.form.get("username")
        e = request.form.get("email")
        p = request.form.get("password")

        if not(u and e and p):
            flash("All fields are required.", "danger")
            return redirect(url_for("register"))

        if User.query.filter_by(email=e).first():
            flash("Email already registered.", "danger")
            return redirect(url_for("register"))

        hashed = generate_password_hash(p)
        user = User(username=u, email=e, password=hashed)
        db.session.add(user)
        db.session.commit()

        flash("Account created successfully!", "success")
        return redirect(url_for("login"))

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        e = request.form.get("email")
        p = request.form.get("password")

        user = User.query.filter_by(email=e).first()
        if user and check_password_hash(user.password, p):
            session["user_id"] = user.id
            session["username"] = user.username
            session["email"] = user.email
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "danger")
        return redirect(url_for("login"))

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "info")
    return redirect(url_for("login"))

# -------------------------------------------
# UI ROUTES
# -------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html")

@app.route("/crypto")
@login_required
def crypto_page():
    return render_template("crypto.html")

@app.route("/stocks")
@login_required
def stocks_page():
    return render_template("stocks.html")

@app.route("/currency")
@login_required
def currency_page():
    return render_template("currency.html")

@app.route("/emi")
@login_required
def emi_page():
    return render_template("emi.html")

@app.route("/invest")
@login_required
def invest_page():
    return render_template("invest.html")

@app.route("/news")
@login_required
def news_page():
    return render_template("news.html")

@app.route("/profile")
@login_required
def profile():
    return render_template("profile.html")

@app.route("/settings")
@login_required
def settings():
    return render_template("settings.html")

# -------------------------------------------
# API ROUTES
# -------------------------------------------
@app.route("/api/crypto")
@login_required
def api_crypto():
    coins = request.args.get("coins", "bitcoin,ethereum,solana,dogecoin,cardano,binancecoin").split(",")
    return jsonify({"status": "ok", "data": get_crypto_prices(coins)})

@app.route("/api/stocks")
@login_required
def api_stocks():
    tickers = request.args.get("tickers", "RELIANCE.NS,TCS.NS,INFY.NS,SBI.NS,AAPL,GOOG,MSFT").split(",")
    return jsonify({"status": "ok", "data": get_stock_prices(tickers)})

@app.route("/api/currency")
@login_required
def api_currency():
    frm = request.args.get("from", "USD")
    to = request.args.get("to", "INR")
    amt = request.args.get("amount", 1)

    out = convert_currency(frm, to, amt)
    if "error" in out:
        return jsonify({"status": "error", "message": out["error"]}), 400

    return jsonify({"status": "ok", "from": frm, "to": to, "converted": out["converted"], "rate": out["rate"]})

@app.route("/api/emi")
@login_required
def api_emi():
    P = request.args.get("P", 0)
    R = request.args.get("R", 0)
    Y = request.args.get("Y", 0)

    out = calculate_emi(P, R, Y)
    if "error" in out:
        return jsonify({"status": "error", "message": out["error"]}), 400

    return jsonify({"status": "ok", "emi": out["emi"]})

@app.route("/api/invest", methods=["POST"])
@login_required
def api_invest():
    return jsonify({"status": "ok", "data": invest_logic(request.json)})

@app.route("/api/news")
@login_required
def api_news():
    return jsonify({"status": "ok", "results": get_news()})

# -------------------------------------------
# RUN SERVER
# -------------------------------------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5500)
















# from flask import Flask, render_template , url_for, request,redirect,flash,jasonify
# from flask_sqlalchemy import SQLAlchemy
# from flask import session
# from functools import wraps



# app = Flask(__name__)

# # Secret key is needed for session management (if you add login logic later)
# app.config['SECRET_KEY'] = 'your_secret_key_here'

# app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:User%40121@localhost/financial_hub'

# app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# db = SQLAlchemy(app)

# # --- USER MODEL (Same as before) ---

# class User(db.Model):
#     id = db.Column(db.Integer, primary_key=True)
#     username = db.Column(db.String(20), unique = True, nullable = False)
#     email = db.Column(db.String(120), unique = True, nullable = False)
#     password = db.Column(db.String(60), nullable = False)

#     def __repr__(self):
#         return f"User('{self.username}', '{self.email}')"
    

# #----Routes-----

# def login_required(f):
#     @wraps(f)
#     def wrapped(*args, **kwargs):
#         if not session.get('user_id'):
#             flash("Please Login first.", "warning")
#             return redirect(url_for('login'))
#         return f(*args, **kwargs)
#     return wrapped
    

# @app.route('/')
# def index():
#     return render_template('index.html', title="Home")

# @app.route('/dashboard')
# @login_required
# def dashboard():
#     return render_template('dashboard.html', title="Dashboard")

# @app.route('/register' , methods = ['GET' , 'POST'])
# def register():
#     if request.method == 'POST':
#         username = request.form.get('username')
#         email = request.form.get('email')
#         password = request.form.get('password')

#         user = User.query.filter_by(email=email).first()
#         if user:
#             flash('Email already exists!', 'danger')
#             return redirect(url_for('register'))
#         new_user = User(username=username, email=email, password=password)
#         db.session.add(new_user)
#         db.session.commit()

#         flash('Account created! You can now login.', 'success')
#         return redirect(url_for('login'))
    
#     return render_template('register.html', title = "Register")
# @app.route('/login', methods = ['GET', 'POST'])
# def login():
#     if request.method == 'POST':
#         email = request.form.get('email')
#         password = request.form.get('password')

#         user = User.query.filter_by(email=email, password=password).first()

#         if user:
#             session['user_id'] = user.id
#             session['username'] = user.username
#             session['email'] = user.email

#             flash('Login successfull!',"success")
#             return redirect(url_for('index'))
#         else:
#             flash('Invalid email or password', 'danger')
#             return redirect(url_for('login'))
        
#     return render_template('login.html', title = 'Login')
# @app.route('/profile')
# def profile():
#     if not session.get('user_id'):
#         return redirect(url_for('login'))
#     return render_template('profile.html')

# @app.route('/settings')
# def settings():
#     if not session.get('user_id'):
#         return redirect(url_for('login'))
#     return render_template('settings.html')

# @app.route('/logout')
# def logout():
#     session.clear()
#     flash("Logged out successfully!", "info")
#     return redirect(url_for('login'))


# if __name__ == '__main__':
#     # this willl create the tables inside the 'financial_hub' database
#     with app.app_context():
#         db.create_all()
#     app.run(port=5500, debug=True)