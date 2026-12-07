"""Convert classified folder contents to a reference for uploaded pages."""

import csv
import hashlib
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from golden.compare import Page, ReferencePage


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
  identities: dict[str, set[str]] = defaultdict(set)
  for page in pages:
    if page.file_id is not None:
      identities[page.file_hash].add(page.file_id)
  ambiguous = {digest for digest, paths in files.items() if len(paths) > 1 or len(identities[digest]) > 1}
  for digest, paths in files.items():
    if digest not in uploaded:
      gaps['unmatched_golden_files'].extend(map(str, paths))
    elif digest in ambiguous:
      gaps['ambiguous_files'].extend(map(str, paths))
  for page in pages:
    paths = files.get(page.file_hash, [])
    if not paths:
      gaps['unmatched_uploaded_files'].append(page.file_hash)
      continue
    if page.file_hash in ambiguous:
      continue
    path = paths[0]
    if path.parts[0] not in mapping:
      gaps['unmapped_files'].append(str(path))
      continue
    label = mapping[path.parts[0]]
    has_document = len(path.parts) > 2 or label['loose_files_as_documents'].strip().casefold() == 'true'
    document = '/'.join(path.parts[:2]) if has_document else None
    result.append(ReferencePage(page.file_hash, page.index, label['classification'], document))
  return Conversion(result, {reason: list(dict.fromkeys(entries)) for reason, entries in gaps.items()})
