import sqlite3,hashlib

def connect(path):
 c=sqlite3.connect(path,timeout=30)
 c.execute('PRAGMA journal_mode=WAL')
 c.executescript('''CREATE TABLE IF NOT EXISTS masters(kind TEXT,alias TEXT,canonical TEXT,PRIMARY KEY(kind,alias));
 CREATE TABLE IF NOT EXISTS imports(hash TEXT PRIMARY KEY,filename TEXT,records INTEGER);
 CREATE TABLE IF NOT EXISTS quotes(id INTEGER PRIMARY KEY,hash TEXT,code TEXT,supplier TEXT,price TEXT,currency TEXT,sent_at TEXT,location TEXT,status TEXT);
 CREATE INDEX IF NOT EXISTS quotes_code ON quotes(code);''')
 return c

def add_master(c,kind,alias,canonical):
 if kind not in ('material','supplier') or not alias.strip() or not canonical.strip():raise ValueError('All fields required')
 with c:c.execute('INSERT INTO masters VALUES(?,?,?) ON CONFLICT(kind,alias) DO UPDATE SET canonical=excluded.canonical',(kind,alias.strip().upper(),canonical.strip().upper()))

def resolve(c,kind,value):
 row=c.execute('SELECT canonical FROM masters WHERE kind=? AND alias=?',(kind,str(value or '').strip().upper())).fetchone()
 return row[0] if row else None

def save_quotes(c,filename,blob,quotes):
 h=hashlib.sha256(blob).hexdigest()
 with c:
  if c.execute('SELECT 1 FROM imports WHERE hash=?',(h,)).fetchone():return False
  c.execute('INSERT INTO imports VALUES(?,?,?)',(h,filename,len(quotes)))
  c.executemany('INSERT INTO quotes(hash,code,supplier,price,currency,sent_at,location,status) VALUES(?,?,?,?,?,?,?,?)',[(h,q['code'],q['supplier'],q['price'],q['currency'],q['sent_at'],q['location'],'REVIEW_REQUIRED') for q in quotes])
 return True
