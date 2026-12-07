"""Read the application's pages from a project export."""

import csv
from pathlib import Path

from golden.compare import Page

FIELDS = (
  'file_hash', 'page_index', 'classification', 'document_key', 'page_id', 'suggestion', 'suggestion_model',
  'correction', 'suggested_document', 'file_id', 'file_page_count',
)


def read_export(path: Path) -> list[Page]:
  with path.open(encoding='utf-8-sig', newline='') as source:
    rows = csv.DictReader(source)
    if not rows.fieldnames or not set(FIELDS) <= set(rows.fieldnames):
      raise ValueError(f'{path} is not a project export: columns are missing')
    return [
      Page(
        row['file_hash'], int(row['page_index']), row['suggestion'] or None, row['suggested_document'] or None,
        correction=row['correction'] or None, file_id=row['file_id'], model=row['suggestion_model'] or None,
        file_page_count=int(count) if (count := row['file_page_count']) else None,
      )
      for row in rows
    ]
