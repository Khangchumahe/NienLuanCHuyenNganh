"""Print the published seed catalog and export a temporary CSV."""
import csv
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluation.seed_catalog_view import seed_catalog_rows, temporary_seed_catalog

FIELDS = ('product_id', 'name', 'category', 'subtype', 'color', 'material', 'price', 'sizes_stock')


def main():
    with temporary_seed_catalog() as conn:
        rows = seed_catalog_rows(conn)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8-sig', newline='',
                                     prefix='aura-seed-catalog-', suffix='.csv', delete=False) as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
        csv_path = file.name
    print(' | '.join(FIELDS))
    for row in rows:
        print(' | '.join(str(row[field]) if row[field] is not None else '—' for field in FIELDS))
    print(f'CSV: {csv_path}')


if __name__=='__main__':
    main()
