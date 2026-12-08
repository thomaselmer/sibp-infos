"""Compare reference pages with processing suggestions."""

from collections import defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class ReferencePage:
  file_hash: str
  index: int
  classification: str
  document: str | None


@dataclass(frozen=True)
class Page:
  file_hash: str
  index: int
  classification: str | None
  document: str | None
  correction: str | None = None
  file_id: str | None = None
  file_page_count: int | None = None
  model: str | None = None
  page_id: str | None = None


@dataclass(frozen=True)
class ClassResult:
  correct: int
  total: int


@dataclass(frozen=True)
class Comparison:
  classes: dict[str, ClassResult]
  documents: dict[str, str]
  gaps: dict[str, int]

  def counts_for(self, folder: str | None = None) -> dict[str, int]:
    """Count documents per grouping status; with a folder, only documents whose key starts with `folder/`."""
    statuses = [
      status for name, status in self.documents.items() if folder is None or name.startswith(f'{folder}/')
    ]
    return {
      'exact': sum(status == 'exact' for status in statuses),
      'split': sum('split' in status for status in statuses),
      'joined': sum('joined' in status for status in statuses),
      'unmeasured': sum(status == 'unmeasured' for status in statuses),
    }

  @property
  def document_counts(self) -> dict[str, int]:
    return self.counts_for()


@dataclass(frozen=True)
class Difference:
  documents: dict[str, tuple[str | None, str | None]]
  gaps: dict[str, int]


def ambiguous_file_hashes(pages: list[Page]) -> set[str]:
  file_ids: dict[str, set[str]] = defaultdict(set)
  for page in pages:
    if page.file_id is not None:
      file_ids[page.file_hash].add(page.file_id)
  return {digest for digest, ids in file_ids.items() if len(ids) > 1}


def compare(reference: list[ReferencePage], pages: list[Page]) -> Comparison:
  candidates: dict[tuple[str, int], list[Page]] = defaultdict(list)
  for page in pages:
    candidates[(page.file_hash, page.index)].append(page)
  ambiguous = ambiguous_file_hashes(pages)
  actual = {key: items[0] for key, items in candidates.items() if len(items) == 1 and key[0] not in ambiguous}
  ambiguous_pages = len(pages) - len(actual)
  expected = {(p.file_hash, p.index): p for p in reference}
  counts: dict[str, list[int]] = defaultdict(lambda: [0, 0])
  golden_docs: dict[str, set[tuple[str, int]]] = defaultdict(set)
  actual_docs: dict[str, set[tuple[str, int]]] = defaultdict(set)
  for key, page in actual.items():
    if page.document is not None and key in expected and expected[key].document is not None:
      actual_docs[page.document].add(key)
  for key, ref in expected.items():
    if ref.document is not None:
      golden_docs[ref.document].add(key)
    if key in actual:
      counts[ref.classification][1] += 1
      counts[ref.classification][0] += actual[key].classification == ref.classification
  documents = {}
  for name, keys in golden_docs.items():
    if not keys <= actual.keys() or any(actual[key].document is None for key in keys):
      documents[name] = 'unmeasured'
      continue
    found = {actual[key].document for key in keys}
    joined = any(not actual_docs[doc] <= keys for doc in found if doc is not None)
    split = len(found) > 1
    documents[name] = 'split and joined' if split and joined else 'joined' if joined else 'split' if split else 'exact'
  gaps = {
    'missing_pages': len(expected.keys() - candidates.keys()),
    'unmatched_pages': len(actual.keys() - expected.keys()),
  }
  if ambiguous_pages:
    gaps['ambiguous_pages'] = ambiguous_pages
  return Comparison({key: ClassResult(*value) for key, value in counts.items()}, documents, gaps)


def shift(before: Comparison, after: Comparison) -> dict[str, dict[str, float | None]]:
  def percent(result: ClassResult | None) -> float | None:
    return round(100 * result.correct / result.total, 1) if result and result.total else None

  changes = {}
  for name in before.classes.keys() | after.classes.keys():
    old, new = percent(before.classes.get(name)), percent(after.classes.get(name))
    changes[name] = {
      'before': old, 'after': new,
      'change': round(new - old, 1) if old is not None and new is not None else None,
    }
  return changes


def difference(before: Comparison, after: Comparison) -> Difference:
  return Difference(
    {key: (before.documents.get(key), after.documents.get(key))
     for key in before.documents.keys() | after.documents.keys()},
    {key: after.gaps.get(key, 0) - before.gaps.get(key, 0) for key in before.gaps.keys() | after.gaps.keys()},
  )
