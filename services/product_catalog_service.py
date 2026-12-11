"""Product mutations and best-effort asynchronous refresh for the in-memory RAG index."""
import logging
import queue
import sqlite3
import threading
import time

from database.db import get_db_connection
from services.catalog_vectors import model_name, sync_catalog_vectors

logger = logging.getLogger(__name__)
EMBEDDED_FIELDS = frozenset({"name", "category_id", "material", "style", "description"})


class CatalogIndexRefreshService:
    def __init__(self, rag_service, *, retries=3, retry_delay=0.2):
        self.rag_service = rag_service
        self.retries = retries
        self.retry_delay = retry_delay
        self._queue = queue.Queue()
        self._worker = threading.Thread(target=self._run, name="aura-rag-index-refresh", daemon=True)
        self._worker.start()

    def schedule(self, reason):
        logger.info("RAG index refresh queued reason=%s", reason)
        self._queue.put(str(reason))

    def _run(self):
        while True:
            reason = self._queue.get()
            try:
                for attempt in range(1, self.retries + 1):
                    try:
                        count = self.rag_service.sync_knowledge_base()
                        sync_catalog_vectors()
                        logger.info("RAG index refresh complete reason=%s product_count=%s", reason, count)
                        break
                    except Exception:
                        logger.exception("RAG index refresh failed reason=%s attempt=%s/%s", reason, attempt, self.retries)
                        if attempt < self.retries:
                            time.sleep(self.retry_delay * attempt)
            finally:
                self._queue.task_done()

    def check_startup_consistency(self):
        conn = get_db_connection()
        try:
            database_count = conn.execute("SELECT COUNT(*) FROM products WHERE is_published=1").fetchone()[0]
        finally:
            conn.close()
        index_count = len(self.rag_service.knowledge_base)
        if database_count != index_count:
            logger.warning("RAG catalog/index count mismatch database=%s index=%s; scheduling rebuild", database_count, index_count)
            self.schedule("startup_count_mismatch")
            return False
        if model_name():
            self.schedule("startup_vector_sync")
        logger.info("RAG catalog/index count consistent published_products=%s", database_count)
        return True

    def reindex_all(self):
        count = self.rag_service.sync_knowledge_base()
        logger.info("RAG full reindex completed product_count=%s", count)
        return count


class ProductCatalogService:
    """Own product writes and enqueue index refresh only for indexed catalog changes."""
    def __init__(self, index_refresh_service):
        self.index_refresh_service = index_refresh_service

    @staticmethod
    def _write(sql, parameters=()):
        conn = get_db_connection()
        try:
            conn.execute("BEGIN IMMEDIATE")
            cursor = conn.execute(sql, parameters)
            conn.commit()
            return cursor.lastrowid, cursor.rowcount
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def create_product(self, fields):
        columns = ", ".join(fields)
        placeholders = ", ".join("?" for _ in fields)
        product_id, _ = self._write(
            f"INSERT INTO products ({columns}) VALUES ({placeholders})", tuple(fields.values())
        )
        self.index_refresh_service.schedule(f"product_created:{product_id}")
        return product_id

    def update_product(self, product_id, fields):
        changes = ", ".join(f"{field}=?" for field in fields)
        _, rowcount = self._write(
            f"UPDATE products SET {changes} WHERE id=?", (*fields.values(), product_id)
        )
        if rowcount and EMBEDDED_FIELDS.intersection(fields):
            self.index_refresh_service.schedule(f"product_content_updated:{product_id}")
        return rowcount

    def set_visibility(self, product_id, is_published):
        _, rowcount = self._write(
            "UPDATE products SET is_published=? WHERE id=?", (int(is_published), product_id)
        )
        if rowcount:
            self.index_refresh_service.schedule(f"product_visibility_changed:{product_id}")
        return rowcount

    def delete_product(self, product_id):
        try:
            _, rowcount = self._write("DELETE FROM products WHERE id=?", (product_id,))
            archived = False
        except sqlite3.IntegrityError:
            # Retain referenced variants and inventory/order audit history,
            # but remove the product from all published catalog retrieval.
            rowcount = self.set_visibility(product_id, False)
            archived = bool(rowcount)
        if rowcount and not archived:
            self.index_refresh_service.schedule(f"product_deleted:{product_id}")
        return rowcount, archived
