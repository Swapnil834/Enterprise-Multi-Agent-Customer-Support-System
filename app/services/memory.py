"""Pinecone policy retrieval and thread-isolated semantic memory. No offline fallback."""
import hashlib, json, time
from functools import lru_cache
from pathlib import Path
from app.config import settings

DIM = 1024
EMBED_MODEL = settings.pinecone_embedding_model
POLICY_NS = 'policies'
DATA = Path(__file__).resolve().parents[2] / 'data'
BATCH = 90                              # texts per embed call (service limit is 96)


@lru_cache(maxsize=1)
def client():
    from pinecone import Pinecone
    if not settings.pinecone_api_key:
        raise RuntimeError('PINECONE_API_KEY is required')
    return Pinecone(api_key=settings.pinecone_api_key)


def _is_ready(info):
    status = info.status
    return bool(status['ready'] if isinstance(status, dict) else status.ready)


def ensure_index():
    from pinecone import ServerlessSpec
    pc = client()
    if settings.pinecone_index not in pc.list_indexes().names():
        pc.create_index(name=settings.pinecone_index, dimension=DIM, metric='cosine',
                        spec=ServerlessSpec(cloud=settings.pinecone_cloud,
                                            region=settings.pinecone_region))
    for _ in range(60):
        info = pc.describe_index(settings.pinecone_index)
        if info.dimension != DIM:
            raise RuntimeError(f'Index {settings.pinecone_index} has dimension {info.dimension}, '
                               f'expected {DIM}. Use a new index name or delete the old index.')
        if _is_ready(info):
            return
        time.sleep(1)
    raise TimeoutError(f'Pinecone index {settings.pinecone_index} was not ready after 60 seconds')


@lru_cache(maxsize=1)
def index():
    ensure_index()
    return client().Index(settings.pinecone_index)


def _vector(e):
    v = getattr(e, 'values', None)
    return list(v if v is not None else e['values'])


def embed(texts, kind):
    """kind is 'passage' for stored text and 'query' for search text."""
    out = []
    for i in range(0, len(texts), BATCH):
        res = client().inference.embed(model=EMBED_MODEL, inputs=texts[i:i + BATCH],
                                       parameters={'input_type': kind, 'truncate': 'END'})
        out.extend(_vector(e) for e in res)
    return out


def _ns(thread_id):
    return f'thread-{thread_id}'


def _hash(*parts):
    return hashlib.sha256('\x1f'.join(parts).encode('utf-8')).hexdigest()[:32]


def seed_policies():
    """Upsert every policy from data/policies.json. Same ids, so re-running is safe."""
    docs = json.loads((DATA / 'policies.json').read_text(encoding='utf-8'))
    vecs = embed([f"{d['title']}. {d['text']}" for d in docs], 'passage')
    index().upsert(namespace=POLICY_NS, vectors=[
        {'id': d['id'], 'values': v, 'metadata': {'title': d['title'], 'text': d['text']}}
        for d, v in zip(docs, vecs)])
    return len(docs)


def search_policies(query, top_k=3):
    res = index().query(namespace=POLICY_NS, vector=embed([query], 'query')[0],
                        top_k=top_k, include_metadata=True)
    return [{'id': m.id, 'title': m.metadata['title'], 'text': m.metadata['text'],
             'score': m.score} for m in res.matches]


def upsert_fact(thread_id, key, value):
    text = f'{key}: {value}'
    index().upsert(namespace=_ns(thread_id), vectors=[{
        'id': _hash('fact', key),
        'values': embed([text], 'passage')[0],
        'metadata': {'text': text, 'kind': 'fact', 'ts': int(time.time())},
    }])


def remember(thread_id, text, kind='fact'):
    """Store one memory for this thread only. The same text is stored once."""
    index().upsert(namespace=_ns(thread_id), vectors=[
        {'id': _hash(kind, text), 'values': embed([text], 'passage')[0],
         'metadata': {'text': text, 'kind': kind, 'ts': int(time.time())}}])


def recall(thread_id, query, top_k=5):
    """Return the memories of this thread that are closest in meaning to the query."""
    res = index().query(namespace=_ns(thread_id), vector=embed([query], 'query')[0],
                        top_k=top_k, include_metadata=True)
    return [{'text': m.metadata['text'], 'kind': m.metadata.get('kind', 'fact'),
             'score': m.score} for m in res.matches]


def search_memories(thread_id, query, top_k=5):
    return [memory['text'] for memory in recall(thread_id, query, top_k)]


def forget_thread(thread_id):
    from pinecone.exceptions import NotFoundException
    try:
        index().delete(delete_all=True, namespace=_ns(thread_id))
    except NotFoundException:
        pass    # nothing was stored for this thread


if __name__ == '__main__':
    print('Policies indexed:', seed_policies())