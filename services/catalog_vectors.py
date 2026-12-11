"""Persistent semantic catalog vectors and exact cosine scoring with sqlite-vec."""
from contextlib import closing
import hashlib
import json
import logging
import math
import os
import sqlite3
from threading import Lock
from urllib.request import Request, urlopen

import sqlite_vec

from database.db import get_db_connection, get_published_rag_catalog

logger = logging.getLogger(__name__)
_sync_lock = Lock()
BATCH_SIZE = 32
FIELDS = ('name', 'category_name', 'material', 'style', 'description')


def model_name():
    return os.environ.get('AURA_EMBEDDING_MODEL', '').strip()


def _document(product):
    return '\n'.join(str(product.get(key) or '') for key in FIELDS)


def _embed(model, texts, *, timeout):
    base = os.environ.get('AURA_OLLAMA_URL', 'http://127.0.0.1:11434').rstrip('/')
    payload = json.dumps({'model': model, 'input': texts}).encode()
    request = Request(base + '/api/embed', data=payload, headers={'Content-Type': 'application/json'})
    with urlopen(request, timeout=timeout) as response:
        data = json.loads(response.read(8 * 1024 * 1024))
    vectors = data.get('embeddings') if isinstance(data, dict) else None
    if not isinstance(vectors, list) or len(vectors) != len(texts):
        raise ValueError('Embedding response has an unexpected number of vectors.')
    dimension = len(vectors[0]) if isinstance(vectors[0], list) else 0
    if not 0 < dimension <= 4096:
        raise ValueError('Invalid embedding dimension.')
    for vector in vectors:
        if (not isinstance(vector, list) or len(vector) != dimension
                or not all(type(x) in (float, int) and math.isfinite(x) and abs(x) <= 1e12 for x in vector)
                or not any(vector)):
            raise ValueError('Invalid embedding vector.')
    return [sqlite_vec.serialize_float32(vector) for vector in vectors]


def sync_catalog_vectors():
    model = model_name()
    if not model:
        return 0
    with _sync_lock, closing(get_db_connection()) as conn:
        documents = {row['id']: _document(row) for row in get_published_rag_catalog()}
        signatures = {pid: hashlib.sha256(doc.encode()).hexdigest() for pid, doc in documents.items()}
        existing = dict(conn.execute("SELECT product_id,content_hash FROM catalog_embeddings WHERE model=?", (model,)))
        pending = [pid for pid in documents if existing.get(pid) != signatures[pid]]
        for offset in range(0, len(pending), BATCH_SIZE):
            ids = pending[offset:offset + BATCH_SIZE]
            vectors = _embed(model, [documents[pid] for pid in ids], timeout=120)
            with conn:
                conn.execute('BEGIN IMMEDIATE')
                current = {row['id']: _document(row) for row in get_published_rag_catalog(conn)}
                conn.executemany("""INSERT INTO catalog_embeddings VALUES (?,?,?,?)
                    ON CONFLICT(product_id) DO UPDATE SET model=excluded.model,
                    content_hash=excluded.content_hash, embedding=excluded.embedding""",
                    [(pid, model, signatures[pid], vector) for pid, vector in zip(ids, vectors)
                     if current.get(pid) == documents[pid]])
        return conn.execute("SELECT COUNT(*) FROM catalog_embeddings WHERE model=?", (model,)).fetchone()[0]



def vector_index_status():
    model = model_name()
    with closing(get_db_connection()) as conn:
        stats = conn.execute("""SELECT COUNT(*) AS published, COUNT(e.product_id) AS indexed
            FROM products p LEFT JOIN catalog_embeddings e ON e.product_id=p.id AND e.model=?
            WHERE p.is_published=1""", (model,)).fetchone()
    return {'model': model or None, **dict(stats)}

def semantic_scores(query, candidate_ids):
    """Score published candidates only. Use lexical ranking if Ollama is unavailable."""
    model = model_name()
    if not model or not query.strip() or not candidate_ids:
        return {}
    try:
        with closing(get_db_connection()) as conn:
            ids = json.dumps(sorted(set(candidate_ids)))
            where = """e.model=? AND p.is_published=1
                AND e.product_id IN (SELECT value FROM json_each(?))"""
            has_vectors = conn.execute("""SELECT 1 FROM catalog_embeddings e
                JOIN products p ON p.id=e.product_id WHERE """ + where + ' LIMIT 1', (model, ids)).fetchone()
            if not has_vectors:
                return {}
            vector, = _embed(model, [query], timeout=3)
            conn.enable_load_extension(True)
            try:
                sqlite_vec.load(conn)
            finally:
                conn.enable_load_extension(False)
            rows = conn.execute("""SELECT e.product_id, 1 - vec_distance_cosine(e.embedding, ?) AS score
                FROM catalog_embeddings e JOIN products p ON p.id=e.product_id WHERE """ + where +
                ' AND length(e.embedding)=?', (vector, model, ids, len(vector)))
            return {row['product_id']: max(0.0, row['score']) for row in rows if row['score'] is not None}
    except (OSError, ValueError, sqlite3.Error, AttributeError):
        logger.warning('Semantic catalog lookup unavailable; using lexical ranking.')
        return {}
