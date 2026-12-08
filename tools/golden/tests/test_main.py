import sys
from pathlib import Path

import pytest

from golden.__main__ import main

HEADER = (
  'file_hash,page_index,classification,document_key,page_id,suggestion,suggestion_model,correction,'
  'suggested_document,file_id,file_page_count\n'
)


def export(path: Path, documents: list[str]) -> Path:
  rows = ''.join(f'{i},0,process,,p{i},process,m,,{doc},f{i},1\n' for i, doc in enumerate(documents))
  path.write_text(HEADER + rows)
  return path


def run(monkeypatch, capsys, *args: Path | str) -> list[str]:
  monkeypatch.setattr(sys, 'argv', ['golden', 'compare', *map(str, args)])
  main()
  return capsys.readouterr().out.splitlines()


def reference(path: Path) -> Path:
  names = ['bescheide/a', 'bescheide/a', 'plans/p', 'plans/p']
  path.write_text('file_hash,page_index,classification,document_key\n' + ''.join(
    f'{i},0,process,{name}\n' for i, name in enumerate(names)))
  return path


def test_borders_are_reported_with_and_without_the_folder_input_and_for_bescheide(tmp_path, monkeypatch, capsys):
  ref = reference(tmp_path / 'ref.csv')
  with_input = export(tmp_path / 'with.csv', ['d1', 'd1', 'd2', 'd2'])
  without_input = export(tmp_path / 'without.csv', ['d1', 'd2', 'd2', 'd3'])
  lines = run(
    monkeypatch, capsys, ref, with_input, '--without-folder-input', without_input, '--bescheid-folder', 'bescheide',
  )
  assert 'documents exact: 2' in lines
  assert 'documents without folder input exact: 0' in lines
  assert 'documents without folder input split: 2' in lines
  assert 'documents without folder input joined: 2' in lines
  assert 'bescheide with folder input exact: 1' in lines
  assert 'bescheide without folder input split: 1' in lines
  assert 'bescheide without folder input joined: 1' in lines
  assert 'bescheide without folder input exact: 0' in lines


def test_bescheid_folder_needs_a_name_only_when_asked(tmp_path, monkeypatch, capsys):
  ref = reference(tmp_path / 'ref.csv')
  lines = run(monkeypatch, capsys, ref, export(tmp_path / 'with.csv', ['d1', 'd1', 'd2', 'd2']))
  assert not any(line.startswith('bescheide ') for line in lines)
  assert not any('without folder input' in line for line in lines)


def test_without_input_export_must_be_a_project_export(tmp_path, monkeypatch, capsys):
  ref = reference(tmp_path / 'ref.csv')
  bad = tmp_path / 'bad.csv'
  bad.write_text('x\n1\n')
  with pytest.raises(ValueError, match='project export'):
    run(monkeypatch, capsys, ref, export(tmp_path / 'with.csv', ['a'] * 4), '--without-folder-input', bad)
