def migrate(conn):
    row = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='users'").fetchone()
    if not row or "'STAFF'" in (row[0] or ''):
        return
    conn.execute('PRAGMA foreign_keys=OFF')
    conn.execute('BEGIN IMMEDIATE')
    conn.execute('''CREATE TABLE users_role_upgrade (
        id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL, full_name TEXT NOT NULL, phone TEXT,
        role TEXT NOT NULL DEFAULT 'CUSTOMER' CHECK(role IN ('ADMIN','STAFF','CUSTOMER')),
        is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0,1)),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    conn.execute('''INSERT INTO users_role_upgrade(id,email,password_hash,full_name,phone,role,is_active,created_at)
        SELECT id,email,password_hash,full_name,phone,role,is_active,created_at FROM users''')
    conn.execute('DROP TABLE users')
    conn.execute('ALTER TABLE users_role_upgrade RENAME TO users')
    conn.commit()
    conn.execute('PRAGMA foreign_keys=ON')
