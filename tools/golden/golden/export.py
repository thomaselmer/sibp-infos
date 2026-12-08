"""Read the application's pages from a project export."""

from pathlib import Path

from golden.compare import Page
from golden.reference import read_rows

FIELDS = (
  'file_hash', 'page_index', 'classification', 'document_key', 'page_id', 'suggestion', 'suggestion_model',
  'correction', 'suggested_document', 'file_id', 'file_page_count',
)


def _page(row: dict[str, str]) -> Page:
  return Page(
    row['file_hash'], int(row['page_index']), row['suggestion'] or None, row['suggested_document'] or None,
    correction=row['correction'] or None, file_id=row['file_id'], model=row['suggestion_model'] or None,
    page_id=row['page_id'] or None,
    file_page_count=int(count) if (count := row['file_page_count']) else None,
  )


def read_export(path: Path) -> list[Page]:
  return read_rows(path, FIELDS, 'project export', _page)
