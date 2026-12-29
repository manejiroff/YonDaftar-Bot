import psycopg2
from psycopg2.extras import RealDictCursor
from config import DATABASE_URL, TZ


def connect():
    return psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor, connect_timeout=15)


def execute(sql, params=None, fetch=None, commit=True):
    conn = connect()
    try:
        with conn.cursor() as cur:
            if params is None:
                cur.execute(sql)
            else:
                cur.execute(sql, params)
            if fetch == "one":
                result = cur.fetchone()
            elif fetch == "all":
                result = cur.fetchall()
            else:
                result = cur.rowcount
        if commit:
            conn.commit()
        return result
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    execute("""
    CREATE TABLE IF NOT EXISTS users (
        id BIGSERIAL PRIMARY KEY,
        telegram_id BIGINT UNIQUE NOT NULL,
        username TEXT,
        full_name TEXT NOT NULL,
        language TEXT NOT NULL DEFAULT 'uz',
        save_mode TEXT NOT NULL DEFAULT 'manual' CHECK (save_mode IN ('manual','auto')),
        activated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    );
    CREATE TABLE IF NOT EXISTS access_keys (
        id BIGSERIAL PRIMARY KEY,
        key TEXT UNIQUE NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        used_at TIMESTAMPTZ,
        used_by BIGINT,
        is_used BOOLEAN NOT NULL DEFAULT FALSE,
        is_revoked BOOLEAN NOT NULL DEFAULT FALSE
    );
    CREATE TABLE IF NOT EXISTS expenses (
        id BIGSERIAL PRIMARY KEY,
        user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        person_name TEXT NOT NULL,
        amount NUMERIC(14,2) NOT NULL CHECK (amount > 0),
        reason TEXT NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        source_message_id BIGINT,
        UNIQUE(user_id, source_message_id)
    );
    CREATE INDEX IF NOT EXISTS idx_expenses_user_date ON expenses(user_id, created_at DESC);

    CREATE TABLE IF NOT EXISTS user_groups (
        id BIGSERIAL PRIMARY KEY,
        user_id BIGINT NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
        chat_id BIGINT NOT NULL UNIQUE,
        group_title TEXT NOT NULL,
        is_active BOOLEAN NOT NULL DEFAULT TRUE,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    );

    CREATE TABLE IF NOT EXISTS group_link_tokens (
        id BIGSERIAL PRIMARY KEY,
        user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        token TEXT NOT NULL UNIQUE,
        expires_at TIMESTAMPTZ NOT NULL,
        used_at TIMESTAMPTZ,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    );

    CREATE TABLE IF NOT EXISTS pending_actions (
        telegram_id BIGINT PRIMARY KEY,
        action TEXT NOT NULL,
        payload JSONB NOT NULL,
        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    );
    """)


def get_user(telegram_id):
    return execute("SELECT * FROM users WHERE telegram_id=%s", (telegram_id,), "one")


def activate_user(telegram_id, username, full_name, key):
    conn = connect()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM access_keys WHERE key=%s AND is_used=FALSE AND is_revoked=FALSE FOR UPDATE", (key,))
            access = cur.fetchone()
            if not access:
                conn.rollback()
                return False
            cur.execute("INSERT INTO users(telegram_id,username,full_name) VALUES(%s,%s,%s) ON CONFLICT(telegram_id) DO NOTHING RETURNING id", (telegram_id, username, full_name))
            user = cur.fetchone()
            if not user:
                conn.rollback()
                return False
            cur.execute("UPDATE access_keys SET is_used=TRUE, used_at=NOW(), used_by=%s WHERE id=%s", (telegram_id, access["id"]))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def add_expense(user_id, name, amount, reason, message_id=None, expense_id=None):
    if expense_id is not None:
        return execute("INSERT INTO expenses(id,user_id,person_name,amount,reason,source_message_id) VALUES(%s,%s,%s,%s,%s,%s) RETURNING id,created_at", (expense_id,user_id,name,amount,reason,message_id), "one")
    return execute("INSERT INTO expenses(user_id,person_name,amount,reason,source_message_id) VALUES(%s,%s,%s,%s,%s) RETURNING id,created_at", (user_id,name,amount,reason,message_id), "one")


def get_expense(user_id, expense_id):
    return execute("SELECT * FROM expenses WHERE user_id=%s AND id=%s", (user_id, expense_id), "one")


def list_expenses(user_id, limit=100, offset=0, since=None):
    if since:
        return execute("SELECT * FROM expenses WHERE user_id=%s AND created_at >= %s ORDER BY created_at DESC,id DESC LIMIT %s OFFSET %s", (user_id,since,limit,offset), "all")
    return execute("SELECT * FROM expenses WHERE user_id=%s ORDER BY created_at DESC,id DESC LIMIT %s OFFSET %s", (user_id,limit,offset), "all")


def report_expenses(user_id, since=None):
    if since:
        return execute("SELECT * FROM expenses WHERE user_id=%s AND created_at >= %s ORDER BY created_at ASC,id ASC", (user_id,since), "all")
    return execute("SELECT * FROM expenses WHERE user_id=%s ORDER BY created_at ASC,id ASC", (user_id,), "all")


def update_expense(user_id, expense_id, name, amount, reason):
    return execute("UPDATE expenses SET person_name=%s,amount=%s,reason=%s WHERE user_id=%s AND id=%s", (name,amount,reason,user_id,expense_id))


def delete_expense(user_id, expense_id):
    return execute("DELETE FROM expenses WHERE user_id=%s AND id=%s", (user_id,expense_id))


# Telegram guruh ulanishi
def create_group_link_token(user_id, token):
    execute("DELETE FROM group_link_tokens WHERE user_id=%s OR expires_at < NOW()", (user_id,))
    return execute(
        "INSERT INTO group_link_tokens(user_id,token,expires_at) VALUES(%s,%s,NOW()+INTERVAL '20 minutes') RETURNING token,expires_at",
        (user_id, token), "one"
    )


def get_active_group(user_id):
    return execute("SELECT * FROM user_groups WHERE user_id=%s AND is_active=TRUE", (user_id,), "one")


def link_group(user_id, chat_id, title, token):
    conn = connect()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM group_link_tokens WHERE user_id=%s AND token=%s AND used_at IS NULL AND expires_at>NOW() FOR UPDATE", (user_id, token))
            link = cur.fetchone()
            if not link:
                conn.rollback()
                return False
            cur.execute("INSERT INTO user_groups(user_id,chat_id,group_title,is_active) VALUES(%s,%s,%s,TRUE) ON CONFLICT(user_id) DO UPDATE SET chat_id=EXCLUDED.chat_id,group_title=EXCLUDED.group_title,is_active=TRUE,updated_at=NOW()", (user_id, chat_id, title))
            cur.execute("UPDATE group_link_tokens SET used_at=NOW() WHERE id=%s", (link["id"],))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def unlink_group(user_id):
    return execute("UPDATE user_groups SET is_active=FALSE,updated_at=NOW() WHERE user_id=%s AND is_active=TRUE", (user_id,))


def get_expenses_for_group_sync(user_id):
    return execute("SELECT id,person_name,amount,reason,created_at FROM expenses WHERE user_id=%s ORDER BY created_at ASC,id ASC", (user_id,), "all")
