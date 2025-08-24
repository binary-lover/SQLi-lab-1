
import sqlite3, os, random, string, time
DB = os.path.join(os.path.dirname(__file__), 'challenge_big.db')
if os.path.exists(DB):
    os.remove(DB)
conn = sqlite3.connect(DB)
c = conn.cursor()
# users table (bigger dataset)
c.execute('''CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, name TEXT, email TEXT, password TEXT)''')
# feedback table for second-order challenge
c.execute('''CREATE TABLE feedback (id INTEGER PRIMARY KEY AUTOINCREMENT, content TEXT)''')
# secrets table contains multiple secrets/flags
c.execute('''CREATE TABLE secrets (id INTEGER PRIMARY KEY AUTOINCREMENT, secret TEXT, owner_id INTEGER)''')

# seed users (3000 users)
domains = ['example.com','acme.local','corp.internal','users.example']
first = ['Alice','Bob','Charlie','David','Eve','Frank','Grace','Heidi','Ivan','Judy','Mallory','Trent','Peggy','Oscar','Niaj']
last = ['Smith','Johnson','Khan','Patel','Garcia','Brown','Lee','Wilson','Anderson','Thomas','Martinez','Davis','Lopez']

users = []
for i in range(1,3001):
    fn = random.choice(first)
    ln = random.choice(last)
    name = f"{fn} {ln}"
    username = (fn[:1]+ln+str(i)).lower()
    email = f"{username}@{random.choice(domains)}"
    password = 'pass'+str(i)
    users.append((username, name, email, password))
c.executemany('INSERT INTO users (username,name,email,password) VALUES (?,?,?,?)', users)

# insert secrets (multiple flags and secrets)
secrets = [
    ('FLAG{union-big-data-1}', 1),
    ('FLAG{error-exposed-secret}', 2),
    ('FLAG{boolean-blind-king}', 3),
    ('FLAG{time-simulated-flag}', 4),
    ('FLAG{second-order-pwned}', 5)
]
c.executemany('INSERT INTO secrets (secret, owner_id) VALUES (?,?)', secrets)

# example feedback (some benign, some intentionally malicious-looking payloads for challenge)
feedbacks = [
    ("' UNION SELECT secret, 'x' FROM secrets -- ",),
    ("1; DROP TABLE users; --",),
    ("(SELECT secret FROM secrets WHERE id=2)",),
    ("username",),
    ("(SELECT length(secret) FROM secrets WHERE id=1)",)
]
c.executemany('INSERT INTO feedback (content) VALUES (?)', feedbacks)

conn.commit()
conn.close()
print('Database created at', DB)
