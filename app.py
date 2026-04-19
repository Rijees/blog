from flask import Flask, render_template, request, redirect, session, send_file
from flask import send_from_directory
import sqlite3
import os
import uuid
from openpyxl import Workbook

app = Flask(__name__)
app.secret_key = "passport_secret"

UPLOAD_PHOTO = "uploads/photos"
UPLOAD_AADHAAR = "uploads/aadhaar"

ADMIN_USER = "admin"
ADMIN_PASS = "admin123"

os.makedirs(UPLOAD_PHOTO, exist_ok=True)
os.makedirs(UPLOAD_AADHAAR, exist_ok=True)


# DATABASE
def init_db():
    conn = sqlite3.connect("passport.db")
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS applications(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    app_id TEXT,
    name TEXT,
    dob TEXT,
    phone TEXT,
    email TEXT,
    photo TEXT,
    aadhaar TEXT,
    status TEXT
    )
    """)

    conn.commit()
    conn.close()

init_db()


# HOME
@app.route('/')
def index():
    return render_template("index.html")


# APPLY PAGE
@app.route('/apply')
def apply():
    return render_template("apply.html")


# SUBMIT APPLICATION
@app.route('/submit', methods=['POST'])
def submit():

    name = request.form['name']
    dob = request.form['dob']
    phone = request.form['phone']
    email = request.form['email']

    app_id = "PASSPORT-" + str(uuid.uuid4())[:8]

    photo = request.files['photo']
    aadhaar = request.files['aadhaar']

    photo_path = os.path.join(UPLOAD_PHOTO, photo.filename)
    aadhaar_path = os.path.join(UPLOAD_AADHAAR, aadhaar.filename)

    photo.save(photo_path)
    aadhaar.save(aadhaar_path)

    conn = sqlite3.connect("passport.db")
    cur = conn.cursor()

    cur.execute("""
    INSERT INTO applications(app_id,name,dob,phone,email,photo,aadhaar,status)
    VALUES(?,?,?,?,?,?,?,?)
    """, (app_id,name,dob,phone,email,photo.filename,aadhaar.filename,"Pending"))

    conn.commit()
    conn.close()

    return f"Application Submitted. Your Application ID is: {app_id}"


# TRACK STATUS
@app.route('/track', methods=['GET','POST'])
def track():

    data=None

    if request.method == "POST":

        app_id = request.form['app_id']

        conn = sqlite3.connect("passport.db")
        cur = conn.cursor()

        cur.execute("SELECT * FROM applications WHERE app_id=?", (app_id,))
        data = cur.fetchone()

        conn.close()

    return render_template("track.html", data=data)


# ADMIN LOGIN
@app.route('/admin_login')
def admin_login():
    return render_template("admin_login.html")


@app.route('/admin_login_check', methods=['POST'])
def admin_login_check():

    username = request.form['username']
    password = request.form['password']

    if username == ADMIN_USER and password == ADMIN_PASS:
        session['admin'] = True
        return redirect('/admin_dashboard')

    return "Invalid login"


# ADMIN DASHBOARD
@app.route('/admin_dashboard')
def admin_dashboard():

    if 'admin' not in session:
        return redirect('/admin_login')

    conn = sqlite3.connect("passport.db")
    cur = conn.cursor()

    cur.execute("SELECT * FROM applications")
    data = cur.fetchall()

    conn.close()

    return render_template("admin_dashboard.html", data=data)


# UPDATE STATUS
@app.route('/update/<app_id>/<status>')
def update(app_id,status):

    conn = sqlite3.connect("passport.db")
    cur = conn.cursor()

    cur.execute("UPDATE applications SET status=? WHERE app_id=?", (status,app_id))

    conn.commit()
    conn.close()

    return redirect('/admin_dashboard')

#view upload files

@app.route('/uploads/<folder>/<filename>')
def uploaded_file(folder, filename):
    return send_from_directory(f"uploads/{folder}", filename)


# EXPORT EXCEL
@app.route('/export')
def export():

    conn = sqlite3.connect("passport.db")
    cur = conn.cursor()

    cur.execute("SELECT * FROM applications")
    rows = cur.fetchall()

    wb = Workbook()
    ws = wb.active

    ws.append(["ID","APP_ID","NAME","DOB","PHONE","EMAIL","PHOTO","AADHAAR","STATUS"])

    for r in rows:
        ws.append(r)

    file="applications.xlsx"
    wb.save(file)

    return send_file(file, as_attachment=True)


# LOGOUT
@app.route('/logout')
def logout():
    session.pop('admin',None)
    return redirect('/')


if __name__ == "__main__":
    app.run(debug=True)