@app.route('/admin_dashboard')
def admin_dashboard():
    return render_template('admin_dashboard.html')

from flask import Flask, request, render_template, redirect, url_for
import pymysql, os, traceback, time

DB_HOST = os.getenv('DB_HOST', 'db')
DB_USER = os.getenv('DB_USER', 'root')
DB_PASS = os.getenv('DB_PASS', 'rootpass')
DB_NAME = os.getenv('DB_NAME', 'challenge_db')
DB_PORT = int(os.getenv('DB_PORT', '3306'))

app = Flask(__name__)
app.config['SECRET_KEY'] = 'devkey_complex'

def get_conn():
    return pymysql.connect(host=DB_HOST, user=DB_USER, password=DB_PASS, database=DB_NAME, port=DB_PORT, cursorclass=pymysql.cursors.DictCursor)

@app.route('/')
def index():
    return render_template('index.html')

# Challenge 1: Login bypass (basic SQLi)
@app.route('/login', methods=['GET','POST'])
def login():
    msg = ''
    if request.method == 'POST':
        username = request.form.get('username','')
        password = request.form.get('password','')
        # VULNERABLE: direct string formatting into SQL
        query = f"SELECT id, name FROM users WHERE name = '{username}' AND password = '{password}' LIMIT 1;"
        try:
            conn = get_conn()
            with conn.cursor() as cur:
                cur.execute(query)
                row = cur.fetchone()
            if row:
                return redirect(url_for('admin_dashboard'))
            else:
                msg = 'Invalid credentials.'
        except Exception as e:
            msg = 'Error: ' + str(e)
            traceback.print_exc()
    return render_template('login.html', msg=msg)

# Challenge 2: Union-based /search (like earlier)
@app.route('/search', methods=['GET'])
def search():
    q = request.args.get('q','').strip()
    # VULNERABLE: LIKE concat
    query = f"SELECT name, email FROM users WHERE name LIKE '%{q}%';"
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute(query)
            rows = cur.fetchall()
    except Exception as e:
        rows = []
        return render_template('result.html', q=q, rows=rows, error=str(e), query=query)
    return render_template('result.html', q=q, rows=rows, error=None, query=query)

# Challenge 3: Error-based SQLi via numeric id parameter - shows SQL error messages
@app.route('/user')
def user():
    uid = request.args.get('id','1')
    # VULNERABLE: not validating numeric input
    query = f"SELECT id, name, email FROM users WHERE id = {uid};"
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute(query)
            row = cur.fetchone()
        if row:
            return render_template('user.html', row=row)
        else:
            return render_template('user.html', row=None)
    except Exception as e:
        # expose error (intentional for the challenge)
        return f"<h3>SQL Error</h3><pre>{e}</pre><hr><small>Query: {query}</small>"

# Challenge 4: Blind boolean via /blind (no direct output, but true/false alters response length)
@app.route('/blind', methods=['GET'])
def blind():
    q = request.args.get('q','')
    # VULNERABLE: the result set count determines page text length
    query = f"SELECT id FROM users WHERE name LIKE '%{q}%';"
    conn = get_conn()
    with conn.cursor() as cur:
        cur.execute(query)
        rows = cur.fetchall()
    count = len(rows)
    # Response varies subtly by count (learners can infer true/false)
    if count > 0:
        msg = f"Found {count} entries."
    else:
        msg = "No entries found."
    return f"<html><body><p>{msg}</p></body></html>"

# Challenge 5: Time-based using MySQL SLEEP (endpoint demonstrates measurable delay)
@app.route('/time', methods=['GET'])
def time_challenge():
    q = request.args.get('q','')
    # VULNERABLE: injected into SELECT SLEEP(...) if crafted by attacker
    # This query intentionally uses MySQL SLEEP to allow time-based injection payloads.
    query = f"SELECT id FROM users WHERE name = '{q}';"
    start = time.time()
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            # execute whatever the attacker sends (vulnerable on purpose)
            cur.execute(query)
            _ = cur.fetchall()
    except Exception as e:
        # return error and time for debugging learners
        elapsed = time.time() - start
        return f"<h4>Error</h4><pre>{e}</pre><p>Elapsed: {elapsed:.2f}s</p><small>Query: {query}</small>"
    elapsed = time.time() - start
    return f"<p>Query executed in {elapsed:.2f} seconds. Result count: {_ and len(_)} </p>"

# Challenge 6: Stored procedure route (calls a stored proc that concatenates input inside SQL) - demonstrates stored-proc injection
@app.route('/stored', methods=['GET','POST'])
def stored():
    msg = ''
    if request.method == 'POST':
        param = request.form.get('param','')
        # CALL a stored procedure that uses dynamic SQL internally - vulnerable at the DB layer
        query = f"CALL search_proc('{param}');"
        try:
            conn = get_conn()
            with conn.cursor() as cur:
                cur.execute(query)
                rows = cur.fetchall()
            return render_template('stored.html', rows=rows, param=param)
        except Exception as e:
            return f"<h3>Error</h3><pre>{e}</pre><small>Query: {query}</small>"
    return render_template('stored.html', rows=None, param=None)

# Second-order endpoint: store input then later vulnerable rendering executes it
@app.route('/comment', methods=['GET','POST'])
def comment():
    msg = ''
    if request.method == 'POST':
        c = request.form.get('comment','')
        conn = get_conn()
        with conn.cursor() as cur:
            # store user-supplied text directly
            cur.execute(f"INSERT INTO comments (content) VALUES ('{c}');")
            conn.commit()
        return redirect(url_for('comment'))
    # display comments (later another endpoint may use them unsafely)
    conn = get_conn()
    with conn.cursor() as cur:
        cur.execute("SELECT id, content FROM comments ORDER BY id DESC LIMIT 50;")
        rows = cur.fetchall()
    return render_template('comments.html', rows=rows)

@app.route('/dangerous_view/<int:id>')
def dangerous_view(id):
    # This route naively takes stored comment content and uses it inside a query unsafely
    conn = get_conn()
    with conn.cursor() as cur:
        cur.execute(f"SELECT content FROM comments WHERE id = {id};")
        row = cur.fetchone()
    content = row['content'] if row else ''
    # Now use content inside a new query (second-order)
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute(f"SELECT id, name FROM users WHERE name LIKE '%{content}%';")
            results = cur.fetchall()
        return render_template('danger.html', content=content, results=results)
    except Exception as e:
        return f"<h3>Error</h3><pre>{e}</pre><small>Content used: {content}</small>"

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
