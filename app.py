
from flask import Flask, request, render_template, g, jsonify, redirect, url_for
import sqlite3, os, time

DB_PATH = os.path.join(os.path.dirname(__file__), 'challenge_big.db')
app = Flask(__name__)
app.config['SECRET_KEY'] = 'complexdevkey'

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DB_PATH)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

@app.route('/')
def index():
    challenges = [
        ('union', 'Union-based extraction (search)'),
        ('login', 'Login bypass (auth)'),
        ('error', 'Error-based extraction (user detail)'),
        ('blind', 'Boolean blind (boolean responses)'),
        ('time', 'Time-based (simulated)'),
        ('second', 'Second-order (feedback -> admin view)'),
        ('api', 'Large dataset API (pagination)'),
    ]
    return render_template('index.html', challenges=challenges)

# ---------- Challenge: UNION (search) ----------
@app.route('/challenge/union', methods=['GET','POST'])
def union_challenge():
    q = request.values.get('q','').strip()
    rows = []
    error = None
    query = ""
    if q:
        db = get_db()
        # intentionally vulnerable
        query = "SELECT name, email FROM users WHERE name LIKE '%{}%';".format(q)
        try:
            cur = db.execute(query)
            rows = cur.fetchall()
        except Exception as e:
            error = str(e)
    return render_template('union.html', q=q, rows=rows, error=error, query=query)

# ---------- Challenge: Login bypass ----------
@app.route('/challenge/login', methods=['GET','POST'])
def login_challenge():
    msg = None
    if request.method == 'POST':
        u = request.form.get('username','')
        p = request.form.get('password','')
        db = get_db()
        # intentionally vulnerable to classic ' OR '1'='1
        query = "SELECT id, name FROM users WHERE username='{}' AND password='{}';".format(u,p)
        try:
            cur = db.execute(query)
            row = cur.fetchone()
            if row:
                msg = f"Welcome back, {row['name']} (id={row['id']})."
            else:
                msg = "Invalid credentials."
        except Exception as e:
            msg = f"Error: {e} -- Query: {query}"
    return render_template('login.html', msg=msg)

# ---------- Challenge: Error-based ----------
@app.route('/challenge/error', methods=['GET','POST'])
def error_challenge():
    q = request.values.get('q','').strip()
    result = []
    error = None
    query = ""
    if q:
        db = get_db()
        # intentionally vulnerable - will surface SQL errors to user
        query = "SELECT id, email FROM users WHERE email = '{}';".format(q)
        try:
            cur = db.execute(query)
            result = cur.fetchall()
        except Exception as e:
            error = str(e)
    return render_template('error.html', q=q, result=result, error=error, query=query)

# ---------- Challenge: Boolean Blind ----------
@app.route('/challenge/blind', methods=['GET','POST'])
def blind_challenge():
    q = request.values.get('q','').strip()
    info = None
    query = ""
    if q:
        db = get_db()
        # we force numeric context to make boolean injections easier for learners
        # the query will return rows if the expression evaluates to true (non-zero)
        query = "SELECT id FROM users WHERE id = {};".format(q)
        try:
            cur = db.execute(query)
            rows = cur.fetchall()
            if rows:
                info = "FOUND (true)"
            else:
                info = "NOT FOUND (false)"
        except Exception as e:
            info = f"ERROR: {e}"
    return render_template('blind.html', q=q, info=info, query=query)

# ---------- Challenge: Simulated Time-based ----------
@app.route('/challenge/time', methods=['GET','POST'])
def time_challenge():
    q = request.values.get('q','').strip()
    info = None
    query = ""
    if q:
        db = get_db()
        # Vulnerable construction: when user injects a special SLEEP marker we'll simulate delay.
        # Educational: teaches students to use time delays to extract information.
        query = "SELECT name FROM users WHERE name LIKE '%{}%';".format(q)
        # if the payload contains our "/*SLEEP:n*/" token, parse and sleep
        if "/*SLEEP:" in q.upper():
            try:
                # extract number between SLEEP: and */
                start = q.upper().index("/*SLEEP:") + len("/*SLEEP:")
                end = q.upper().index("*/", start)
                sec = int(q[start:end])
                # simulate heavy query by sleeping
                time.sleep(sec)
                info = f"Server delayed by {sec} seconds (simulated sleep)."
            except Exception as e:
                info = f"Failed to parse SLEEP token: {e}"
        else:
            try:
                cur = db.execute(query)
                rows = cur.fetchall()
                info = f"Returned {len(rows)} rows."
            except Exception as e:
                info = f"Error: {e}"
    return render_template('time.html', q=q, info=info, query=query)

# ---------- Challenge: Second-order (feedback stored, then admin view executes) ----------
@app.route('/challenge/second', methods=['GET','POST'])
def second_challenge():
    msg = None
    if request.method == 'POST':
        fb = request.form.get('feedback','')
        db = get_db()
        db.execute("INSERT INTO feedback (content) VALUES (?);", (fb,))
        db.commit()
        msg = "Thanks for your feedback! It will be reviewed by admin."
    return render_template('second.html', msg=msg)

@app.route('/admin/view_feedback')
def admin_view_feedback():
    db = get_db()
    rows = db.execute("SELECT id, content FROM feedback ORDER BY id DESC LIMIT 50;").fetchall()
    # Intentionally vulnerable: admin_view executes stored feedback as SQL when a query param run=1 is given
    run = request.args.get('run','0')
    exec_result = None
    if run == '1':
        # execute each feedback content as part of a query (dangerous) - educational only
        exec_result = []
        for r in rows:
            try:
                q = "SELECT {} FROM users LIMIT 1;".format(r['content'])
                cur = db.execute(q)
                exec_result.append((r['id'], q, cur.fetchone()))
            except Exception as e:
                exec_result.append((r['id'], q, f"ERR: {e}"))
    return render_template('admin_feedback.html', rows=rows, exec_result=exec_result)

# ---------- Big dataset API ----------
@app.route('/api/users')
def api_users():
    # Simple paginated API to demonstrate big-data pagination and to provide more surface for enumeration
    db = get_db()
    page = int(request.args.get('page','1') or 1)
    per = int(request.args.get('per','50') or 50)
    offset = (page-1)*per
    cur = db.execute("SELECT id, username, name, email FROM users ORDER BY id LIMIT ? OFFSET ?;", (per, offset))
    rows = [dict(r) for r in cur.fetchall()]
    return jsonify(page=page, per=per, results=rows)

# ---------- Helper: simple profile view (safe) ----------
@app.route('/profile/<int:uid>')
def profile(uid):
    db = get_db()
    row = db.execute("SELECT id, username, name, email FROM users WHERE id = ?;", (uid,)).fetchone()
    if not row:
        return "User not found", 404
    return render_template('profile.html', user=row)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
