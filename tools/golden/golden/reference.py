"""Read and write the reference dataset CSV format."""

import csv
from pathlib import Path

from golden.compare import ReferencePage

FIELDS = ('file_hash', 'page_index', 'classification', 'document_key')


def write_reference(path: Path, pages: list[ReferencePage]) -> None:
  with path.open('w', encoding='utf-8', newline='') as target:
    writer = csv.writer(target, lineterminator='\n')
    writer.writerow(FIELDS)
    writer.writerows((p.file_hash, p.index, p.classification, p.document or '') for p in pages)


def read_reference(path: Path) -> list[ReferencePage]:
  with path.open(encoding='utf-8-sig', newline='') as source:
    rows = csv.DictReader(source)
    if not rows.fieldnames or not set(FIELDS) <= set(rows.fieldnames):
      raise ValueError('reference dataset is missing required columns')
    return [ReferencePage(row['file_hash'], int(row['page_index']), row['classification'], row['document_key'] or None)
            for row in rows]
