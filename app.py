import os, sqlite3, uuid
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from werkzeug.utils import secure_filename

app = Flask(__name__, template_folder=".")
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-before-deploying")
DB = os.environ.get("DATABASE_PATH", "orders.db")
UPLOAD_DIR = os.path.join("receipts")
os.makedirs(UPLOAD_DIR, exist_ok=True)

PRODUCTS = {
    "p1": {"name": "Telegram Premium 1 ខែ", "price": 4.50},
    "p3": {"name": "Telegram Premium 3 ខែ", "price": 13.00},
    "p6": {"name": "Telegram Premium 6 ខែ", "price": 16.75},
    "p12": {"name": "Telegram Premium 1 ឆ្នាំ", "price": 29.75},
}
QR_IMAGE = os.environ.get("QR_IMAGE_URL", "https://res.cloudinary.com/fdvap2mv/image/upload/f_auto,q_auto/2263")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "change-me-now")

def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS orders (
            id TEXT PRIMARY KEY, customer TEXT NOT NULL, telegram TEXT NOT NULL,
            product_id TEXT NOT NULL, product_name TEXT NOT NULL, amount REAL NOT NULL,
            receipt TEXT, status TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT NOT NULL
        )""")

def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapped

@app.route("/")
def home():
    return render_template("index.html", products=PRODUCTS)

@app.route("/checkout", methods=["POST"])
def checkout():
    pid = request.form.get("product_id", "")
    if pid not in PRODUCTS:
        abort(400)
    return render_template("checkout.html", product=PRODUCTS[pid], product_id=pid, qr=QR_IMAGE)

@app.route("/submit-order", methods=["POST"])
def submit_order():
    pid = request.form.get("product_id", "")
    customer = request.form.get("customer", "").strip()
    telegram = request.form.get("telegram", "").strip()
    receipt = request.files.get("receipt")
    if pid not in PRODUCTS or not customer or not telegram or not receipt or not receipt.filename:
        flash("សូមបំពេញព័ត៌មាន និងផ្ញើរូប Screenshot បង់ប្រាក់។", "error")
        return redirect(url_for("home"))
    ext = os.path.splitext(secure_filename(receipt.filename))[1].lower()
    if ext not in {".jpg", ".jpeg", ".png", ".webp"}:
        flash("អនុញ្ញាតតែ JPG, PNG ឬ WEBP ប៉ុណ្ណោះ។", "error")
        return redirect(url_for("home"))
    order_id = "JN" + uuid.uuid4().hex[:8].upper()
    filename = order_id + ext
    receipt.save(os.path.join(UPLOAD_DIR, filename))
    p = PRODUCTS[pid]
    with db() as c:
        c.execute("""INSERT INTO orders
            (id, customer, telegram, product_id, product_name, amount, receipt, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?)""",
            (order_id, customer, telegram, pid, p["name"], p["price"], filename,
             datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    return render_template("success.html", order_id=order_id)

@app.route("/receipt/<filename>")\ndef receipt_file(filename):\n    from flask import send_from_directory\n    return send_from_directory(UPLOAD_DIR, filename)\n\n@app.route("/style.css")\ndef style_file():\n    from flask import send_from_directory\n    return send_from_directory(".", "style.css")\n\n@app.route("/order/<order_id>")
def order_status(order_id):
    with db() as c:
        order = c.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
    if not order:
        abort(404)
    return render_template("status.html", order=order)

@app.route("/admin", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session["admin"] = True
            return redirect(url_for("admin_orders"))
        flash("ពាក្យសម្ងាត់មិនត្រឹមត្រូវ។", "error")
    return render_template("admin_login.html")

@app.route("/admin/orders")
@admin_required
def admin_orders():
    with db() as c:
        orders = c.execute("SELECT * FROM orders ORDER BY created_at DESC").fetchall()
    return render_template("admin_orders.html", orders=orders)

@app.route("/admin/order/<order_id>/<action>", methods=["POST"])
@admin_required
def update_order(order_id, action):
    if action not in {"approve", "reject"}:
        abort(400)
    status = "approved" if action == "approve" else "rejected"
    with db() as c:
        c.execute("UPDATE orders SET status=? WHERE id=?", (status, order_id))
    flash("បានធ្វើបច្ចុប្បន្នភាព Order។", "success")
    return redirect(url_for("admin_orders"))

@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("home"))

@app.errorhandler(404)
def not_found(_):
    return render_template("404.html"), 404

init_db()
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
