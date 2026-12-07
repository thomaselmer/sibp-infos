"""Convert a dataset or compare a reference dataset with a local database dump."""

import argparse
import os
from pathlib import Path

from golden.compare import compare, shift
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
    for name, count in sorted(result.classes.items()):
      print(f'{name}: {count.correct}/{count.total}' + (f' {changes[name]}' if before else ''))
    for name, status in sorted(result.documents.items()):
      print(f'document {name}: {status}')
    for name, count in result.gaps.items():
      print(f'{name}: {count}')


if __name__ == '__main__':
  main()
