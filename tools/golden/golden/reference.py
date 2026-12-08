"""Read and write the reference dataset CSV format."""

import csv
from collections.abc import Callable, Collection
from pathlib import Path

from golden.compare import ReferencePage

FIELDS = ('file_hash', 'page_index', 'classification', 'document_key')


def read_rows[T](path: Path, fields: Collection[str], kind: str, make: Callable[[dict[str, str]], T]) -> list[T]:
  """Read a CSV that must hold the given columns; a bad cell names the file and line."""
  with path.open(encoding='utf-8-sig', newline='') as source:
    rows = csv.DictReader(source)
    if not rows.fieldnames or not set(fields) <= set(rows.fieldnames):
      raise ValueError(f'{path} is not a {kind}: columns are missing')
    result = []
    for row in rows:
      try:
        result.append(make(row))
      except ValueError as error:
        raise ValueError(f'{path} line {rows.line_num}: {error}') from None
    return result


def write_reference(path: Path, pages: list[ReferencePage]) -> None:
  with path.open('w', encoding='utf-8', newline='') as target:
    writer = csv.writer(target, lineterminator='\n')
    writer.writerow(FIELDS)
    writer.writerows((p.file_hash, p.index, p.classification, p.document or '') for p in pages)


def read_reference(path: Path) -> list[ReferencePage]:
  return read_rows(path, FIELDS, 'reference dataset', lambda row: ReferencePage(
    row['file_hash'], int(row['page_index']), row['classification'], row['document_key'] or None,
  ))
