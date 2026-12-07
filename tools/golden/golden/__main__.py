"""Convert a dataset or compare a reference dataset with a local database dump."""

import argparse
import os
from pathlib import Path

from golden.compare import compare, difference, shift
from golden.converter import convert
from golden.dump import read_pages
from golden.reference import read_reference, write_reference


def main() -> None:
  parser = argparse.ArgumentParser(description=__doc__)
  commands = parser.add_subparsers(dest='command', required=True)
  converter = commands.add_parser('convert', help='make a reference CSV from the dataset and uploaded pages')
  converter.add_argument('dump', type=Path)
  converter.add_argument('--output', type=Path, required=True)
  converter.add_argument('--project')
  comparison = commands.add_parser('compare', help='compare a reference CSV with a dump')
  comparison.add_argument('reference', type=Path)
  comparison.add_argument('dump', type=Path)
  comparison.add_argument('--against', type=Path)
  comparison.add_argument('--project')
  args = parser.parse_args()
  if args.command == 'convert':
    location = os.environ.get('P82B_GOLDEN_DATASET_DIR')
    if not location or not Path(location).is_dir():
      parser.error('P82B_GOLDEN_DATASET_DIR must name the mounted dataset')
    result = convert(Path(location), read_pages(args.dump, args.project))
    write_reference(args.output, result.pages)
    print(f'{len(result.pages)} reference pages written to {args.output}')
    for reason, entries in result.gaps.items():
      print(f'{reason}: {len(entries)}')
      for entry in entries:
        print(f'  {entry}')
  else:
    reference = read_reference(args.reference)
    result = compare(reference, read_pages(args.dump, args.project))
    before = compare(reference, read_pages(args.against, args.project)) if args.against else None
    changes = shift(before, result) if before else {}
    other_changes = difference(before, result) if before else None
    class_names = result.classes.keys() | (before.classes.keys() if before else set())
    for name in sorted(class_names):
      count = result.classes.get(name)
      measured = f'{count.correct}/{count.total}' if count else 'not measured'
      print(f'{name}: {measured}' + (f' {changes[name]}' if before else ''))
    for name, status in sorted(result.documents.items()):
      previous = other_changes.documents.get(name, (None, None))[0] if other_changes else None
      print(f'document {name}: {status}' + (f' (before: {previous})' if other_changes else ''))
    previous_counts = before.document_counts if before else {}
    for name, count in result.document_counts.items():
      change = count - previous_counts[name] if before else 0
      print(f'documents {name}: {count}' + (f' (change: {change:+})' if before else ''))
    for name, count in result.gaps.items():
      delta = other_changes.gaps.get(name, 0) if other_changes else 0
      print(f'{name}: {count}' + (f' (change: {delta:+})' if other_changes else ''))
    if other_changes:
      for name in sorted(other_changes.gaps.keys() - result.gaps.keys()):
        print(f'{name}: 0 (change: {other_changes.gaps[name]:+})')


if __name__ == '__main__':
  main()
