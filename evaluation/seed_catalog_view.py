"""Read the evaluation seed catalog without opening the application database."""
from contextlib import closing, contextmanager
from pathlib import Path
import sqlite3
import tempfile

from evaluation.build_retrieval_set_v3 import SQL_TERMS
from evaluation.safety import require_explicit_temp_db


@contextmanager
def temporary_seed_catalog():
    require_explicit_temp_db()
    from seed_products import seed_catalog
    from services.rag_rules import fold, has_fabric, normalize_size

    with tempfile.TemporaryDirectory(prefix='aura-seed-inspect-') as directory:
        root = Path(directory)
        path = root / 'catalog.sqlite'
        seed_catalog(path, write_index_html=False, image_dir=root/'images')
        with closing(sqlite3.connect(path)) as conn:
            conn.row_factory = sqlite3.Row
            conn.create_function('fold_vn', 1, fold)
            conn.create_function('has_fabric', 2, has_fabric)
            conn.create_function('normalize_size', 1, normalize_size)
            yield conn


def seed_catalog_rows(conn):
    products = {}
    for row in conn.execute('''
        SELECT p.id, p.name, c.name AS category, fold_vn(p.name) AS folded_name,
               p.material, COALESCE(p.discount_price, p.price) AS price,
               v.color, v.size, v.stock_quantity
        FROM products p JOIN categories c ON c.id=p.category_id
        LEFT JOIN product_variants v ON v.product_id=p.id
        WHERE p.is_published=1
        ORDER BY p.id, v.id
    '''):
        key = (row['id'], row['color'])
        if key not in products:
            name = f" {row['folded_name']} "
            subtypes = [subtype for subtype, term in SQL_TERMS.items() if f' {term} ' in name]
            products[key] = {'product_id':row['id'], 'name':row['name'], 'category':row['category'],
                             'subtype':', '.join(subtypes), 'color':row['color'],
                             'material':row['material'], 'price':row['price'], 'sizes_stock':[]}
        if row['size'] is not None:
            products[key]['sizes_stock'].append(f"{row['size']}:{row['stock_quantity']}")
    return [{**row,'sizes_stock':', '.join(row['sizes_stock'])} for row in products.values()]
