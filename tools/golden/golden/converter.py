"""Convert classified folder contents to a reference for uploaded pages; corrections win over folders."""

import csv
import hashlib
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from golden.compare import Page, ReferencePage, ambiguous_file_hashes


@dataclass(frozen=True)
class Conversion:
  pages: list[ReferencePage]
  gaps: dict[str, list[str]]


def convert(root: Path, pages: list[Page]) -> Conversion:
  with (root / 'ds_labels' / 'types.csv').open(encoding='utf-8-sig', newline='') as source:
    reader = csv.DictReader(source)
    required = {'folder', 'classification', 'document_type', 'loose_files_as_documents'}
    if not reader.fieldnames or not required <= set(reader.fieldnames):
      raise ValueError('types.csv is missing required columns')
    mapping = {}
    for row in reader:
      folder = row['folder']
      loose = row['loose_files_as_documents'].strip().casefold()
      if (not folder.startswith('1_') or folder in mapping
          or row['classification'] not in {'process', 'keep', 'discard'} or loose not in {'', 'true', 'false'}):
        raise ValueError('invalid or duplicate type mapping')
      mapping[folder] = row
  files: dict[str, list[Path]] = defaultdict(list)
  gaps: dict[str, list[str]] = defaultdict(list)
  def dataset_file(path: Path) -> bool:
    relative = path.relative_to(root)
    return (
      path.is_file() and not path.is_symlink() and not any(part.startswith(('.', 'ds_')) for part in relative.parts)
      and path.name.casefold() not in {'thumbs.db', 'desktop.ini'}
    )

  for folder in sorted(root.iterdir()):
    if folder.name.startswith(('.', 'ds_')):
      continue
    paths = sorted(folder.rglob('*')) if folder.is_dir() else [folder]
    for path in paths:
      relative = path.relative_to(root)
      if not dataset_file(path):
        continue
      if not folder.is_dir() or not folder.name.startswith('1_'):
        gaps['outside_type_folders'].append(str(relative))
        continue
      with path.open('rb') as source:
        digest = hashlib.file_digest(source, 'sha256').hexdigest()
      files[digest].append(relative)
  result = []
  uploaded = {page.file_hash for page in pages}
  ambiguous = {digest for digest, paths in files.items() if len(paths) > 1} | ambiguous_file_hashes(pages)
  def document_key(path: Path) -> str | None:
    label = mapping.get(path.parts[0])
    if label is None:
      return None
    has_document = len(path.parts) > 2 or label['loose_files_as_documents'].strip().casefold() == 'true'
    return '/'.join(path.parts[:2]) if has_document else None

  incomplete = {
    document for digest, paths in files.items() if digest not in uploaded or digest in ambiguous
    for path in paths if (document := document_key(path)) is not None
  }
  page_indexes: dict[str, set[int]] = defaultdict(set)
  for page in pages:
    page_indexes[page.file_hash].add(page.index)
  for page in pages:
    if page.file_page_count is not None and len(page_indexes[page.file_hash]) < page.file_page_count:
      for path in files.get(page.file_hash, []):
        document = document_key(path)
        if document is not None:
          incomplete.add(document)
  active_documents = {
    document for digest, paths in files.items() if digest in uploaded and digest not in ambiguous
    for path in paths if (document := document_key(path)) is not None
  }
  incomplete &= active_documents
  if incomplete:
    gaps['incomplete_documents'].extend(sorted(incomplete))
  for digest, paths in files.items():
    gaps['unmapped_files'].extend(str(path) for path in paths if path.parts[0] not in mapping)
    if digest not in uploaded:
      gaps['unmatched_golden_files'].extend(map(str, paths))
    elif digest in ambiguous:
      gaps['ambiguous_files'].extend(map(str, paths))
  for page in pages:
    paths = files.get(page.file_hash, [])
    if not paths:
      gaps['unmatched_uploaded_files'].append(
        f'{page.file_hash}:{page.file_id}' if page.file_id is not None else page.file_hash
      )
      continue
    if page.file_hash in ambiguous:
      continue
    path = paths[0]
    if path.parts[0] not in mapping:
      continue
    label = mapping[path.parts[0]]
    document = document_key(path)
    if document in incomplete:
      document = None
    classification = page.correction or label['classification']
    result.append(ReferencePage(page.file_hash, page.index, classification, document))
  placed = {(page.file_hash, page.index) for page in result}
  gaps['corrections_not_in_reference'].extend(
    page.page_id or f'{page.file_hash}:{page.index}' for page in pages
    if page.correction is not None and (page.file_hash, page.index) not in placed
  )
  return Conversion(result, {reason: list(dict.fromkeys(entries)) for reason, entries in gaps.items() if entries})
