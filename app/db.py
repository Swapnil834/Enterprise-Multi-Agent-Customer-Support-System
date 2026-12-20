"""PostgreSQL is the transactional source of truth; seed data is idempotent."""
import json, uuid
from pathlib import Path
import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from app.config import settings

DATA = Path(__file__).resolve().parents[1] / 'data'
ORDER_COLUMNS = ('id', 'customer', 'status', 'amount')


def connect():
    if not settings.database_url:
        raise RuntimeError('DATABASE_URL is required')
    return psycopg.connect(settings.database_url, row_factory=dict_row)


def init():
    with connect() as c:
        c.execute('CREATE TABLE IF NOT EXISTS orders('
                  'id TEXT PRIMARY KEY, customer TEXT, status TEXT, '
                  'amount NUMERIC(12,2), details JSONB NOT NULL DEFAULT \'{}\', '
                  'created_at TIMESTAMPTZ NOT NULL DEFAULT now())')
        c.execute('CREATE TABLE IF NOT EXISTS events('
                  'id UUID PRIMARY KEY, thread_id TEXT, kind TEXT, detail JSONB, '
                  'created_at TIMESTAMPTZ NOT NULL DEFAULT now())')
        c.execute('CREATE TABLE IF NOT EXISTS messages('
                  'id UUID PRIMARY KEY, thread_id TEXT, role TEXT, content TEXT, '
                  'created_at TIMESTAMPTZ NOT NULL DEFAULT now())')
        c.execute('CREATE TABLE IF NOT EXISTS refund_requests('
                  'id UUID PRIMARY KEY, thread_id TEXT NOT NULL, '
                  'order_id TEXT NOT NULL REFERENCES orders(id), '
                  'amount NUMERIC(12,2), reason TEXT, status TEXT NOT NULL DEFAULT \'pending\', '
                  'decision TEXT, decided_at TIMESTAMPTZ, '
                  'created_at TIMESTAMPTZ NOT NULL DEFAULT now())')
        c.execute('ALTER TABLE refund_requests ADD COLUMN IF NOT EXISTS decision TEXT')
        c.execute('ALTER TABLE refund_requests ADD COLUMN IF NOT EXISTS decided_at TIMESTAMPTZ')
        c.execute('CREATE TABLE IF NOT EXISTS memory_facts('
                  'thread_id TEXT NOT NULL, key TEXT NOT NULL, value TEXT NOT NULL, '
                  'updated_at TIMESTAMPTZ NOT NULL DEFAULT now(), '
                  'PRIMARY KEY(thread_id, key))')
        c.execute('CREATE TABLE IF NOT EXISTS knowledge_documents('
                  'id TEXT PRIMARY KEY, title TEXT, body TEXT, '
                  'created_at TIMESTAMPTZ NOT NULL DEFAULT now())')

        # Seed data: re-running init() updates rows instead of duplicating them.
        for o in json.loads((DATA / 'orders.json').read_text(encoding='utf-8')):
            extra = {k: v for k, v in o.items() if k not in ORDER_COLUMNS}
            c.execute('INSERT INTO orders(id, customer, status, amount, details) '
                      'VALUES(%s, %s, %s, %s, %s) '
                      'ON CONFLICT (id) DO UPDATE SET customer = EXCLUDED.customer, '
                      'status = EXCLUDED.status, amount = EXCLUDED.amount, '
                      'details = EXCLUDED.details',
                      (o['id'], o.get('customer'), o.get('status'), o.get('amount'), Jsonb(extra)))
        for p in json.loads((DATA / 'policies.json').read_text(encoding='utf-8')):
            c.execute('INSERT INTO knowledge_documents(id, title, body) VALUES(%s, %s, %s) '
                      'ON CONFLICT (id) DO UPDATE SET title = EXCLUDED.title, body = EXCLUDED.body',
                      (p['id'], p['title'], p['text']))


def get_order(order_id):
    with connect() as c:
        row = c.execute('SELECT * FROM orders WHERE id = %s', (order_id,)).fetchone()
    if row is None:
        return None
    details = row.pop('details', None) or {}
    return {**details, **row}


def add_message(thread_id, role, content):
    with connect() as c:
        c.execute('INSERT INTO messages(id, thread_id, role, content) VALUES(%s, %s, %s, %s)',
                  (uuid.uuid4(), thread_id, role, content))


def get_messages(thread_id):
    with connect() as c:
        return c.execute('SELECT role, content FROM messages WHERE thread_id = %s '
                         'ORDER BY created_at, id', (thread_id,)).fetchall()


def history(thread_id, limit=20):
    with connect() as c:
        rows = c.execute(
            'SELECT role, content FROM messages WHERE thread_id = %s '
            'ORDER BY created_at DESC, id DESC LIMIT %s',
            (thread_id, limit),
        ).fetchall()
    return list(reversed(rows))


def add_event(thread_id, kind, detail):
    with connect() as c:
        c.execute('INSERT INTO events(id, thread_id, kind, detail) VALUES(%s, %s, %s, %s)',
                  (uuid.uuid4(), thread_id, kind, Jsonb(detail)))


def policies():
    with connect() as c:
        return c.execute(
            'SELECT id, title, body AS text FROM knowledge_documents ORDER BY id'
        ).fetchall()


def create_refund_request(thread_id, order_id, amount, reason='Customer requested a refund'):
    rid = uuid.uuid4()
    with connect() as c:
        c.execute('INSERT INTO refund_requests(id, thread_id, order_id, amount, reason) '
                  'VALUES(%s, %s, %s, %s, %s)', (rid, thread_id, order_id, amount, reason))
    return str(rid)


def record_refund_request(thread_id, order_id, amount, reason='Customer requested a refund'):
    return create_refund_request(thread_id, order_id, amount, reason)


def decide_refund_request(request_id, approved):
    decision = 'approved' if approved else 'rejected'
    request_id = uuid.UUID(str(request_id))
    with connect() as c:
        row = c.execute(
            'SELECT order_id, status, decision FROM refund_requests WHERE id = %s FOR UPDATE',
            (request_id,),
        ).fetchone()
        if row is None:
            raise LookupError(f'Refund request {request_id} was not found')
        if row['status'] != 'pending':
            return row['decision'] or row['status']
        c.execute(
            'UPDATE refund_requests SET status = %s, decision = %s, decided_at = now() '
            'WHERE id = %s',
            (decision, decision, request_id),
        )
        if approved:
            c.execute(
                "UPDATE orders SET details = jsonb_set(details, '{refunded}', 'true'::jsonb, true) "
                'WHERE id = %s',
                (row['order_id'],),
            )
    return decision


def remember(thread_id, key, value):
    with connect() as c:
        c.execute('INSERT INTO memory_facts(thread_id, key, value) VALUES(%s, %s, %s) '
                  'ON CONFLICT (thread_id, key) DO UPDATE SET value = EXCLUDED.value, updated_at = now()',
                  (thread_id, key, value))


def recall(thread_id):
    with connect() as c:
        rows = c.execute('SELECT key, value FROM memory_facts WHERE thread_id = %s', (thread_id,)).fetchall()
    return {r['key']: r['value'] for r in rows}


def message(thread_id, role, content):
    add_message(thread_id, role, content)


def event(thread_id, kind, detail):
    add_event(thread_id, kind, detail)


def save_fact(thread_id, key, value):
    remember(thread_id, key, value)


def facts(thread_id):
    return recall(thread_id)


if __name__ == '__main__':
    init()
    print('Database initialised and seeded.')