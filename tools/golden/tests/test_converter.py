import hashlib

import pytest

from golden.compare import Page, ReferencePage
from golden.converter import convert


def test_matches_uploaded_content_even_when_renamed(tmp_path):
  folder = tmp_path / '1_invoices' / 'document'
  folder.mkdir(parents=True)
  (folder / 'original.pdf').write_bytes(b'made-up file')
  labels = tmp_path / 'ds_labels'
  labels.mkdir()
  (labels / 'types.csv').write_text(
    'folder,classification,document_type,loose_files_as_documents\n1_invoices,process,invoice,false\n'
  )
  digest = hashlib.sha256(b'made-up file').hexdigest()
  result = convert(tmp_path, [Page(digest, 0, 'process', None)])
  assert result.pages == [ReferencePage(digest, 0, 'process', '1_invoices/document')]
  assert result.gaps == {}


def test_ambiguous_and_unmatched_files_are_not_measured(tmp_path):
  folder = tmp_path / '1_invoices'
  folder.mkdir()
  (folder / 'one.pdf').write_bytes(b'duplicate')
  (folder / 'two.pdf').write_bytes(b'duplicate')
  (folder / 'missing.pdf').write_bytes(b'missing')
  labels = tmp_path / 'ds_labels'
  labels.mkdir()
  (labels / 'types.csv').write_text(
    'folder,classification,document_type,loose_files_as_documents\n1_invoices,process,invoice,true\n'
  )
  digest = hashlib.sha256(b'duplicate').hexdigest()
  unknown = hashlib.sha256(b'unknown').hexdigest()
  result = convert(tmp_path, [Page(digest, 0, 'process', None), Page(unknown, 0, 'process', None)])
  assert not result.pages
  assert result.gaps == {
    'ambiguous_files': ['1_invoices/one.pdf', '1_invoices/two.pdf'],
    'unmatched_golden_files': ['1_invoices/missing.pdf'],
    'unmatched_uploaded_files': [unknown],
  }


def test_identical_uploaded_files_are_ambiguous(tmp_path):
  folder = tmp_path / '1_invoices'
  folder.mkdir()
  (folder / 'one.pdf').write_bytes(b'duplicate')
  labels = tmp_path / 'ds_labels'
  labels.mkdir()
  (labels / 'types.csv').write_text(
    'folder,classification,document_type,loose_files_as_documents\n1_invoices,process,invoice,true\n'
  )
  digest = hashlib.sha256(b'duplicate').hexdigest()
  result = convert(tmp_path, [
    Page(digest, 0, 'process', None, file_id='one'), Page(digest, 0, 'process', None, file_id='two'),
  ])
  assert not result.pages
  assert result.gaps == {'ambiguous_files': ['1_invoices/one.pdf']}


def test_unmapped_and_outside_type_files_are_reported(tmp_path):
  folder = tmp_path / '1_unknown'
  folder.mkdir()
  (folder / 'unknown.pdf').write_bytes(b'unknown type')
  outside = tmp_path / 'unsorted'
  outside.mkdir()
  (outside / 'loose.pdf').write_bytes(b'outside')
  labels = tmp_path / 'ds_labels'
  labels.mkdir()
  (labels / 'types.csv').write_text('folder,classification,document_type,loose_files_as_documents\n')
  digest = hashlib.sha256(b'unknown type').hexdigest()
  result = convert(tmp_path, [Page(digest, 0, 'process', None)])
  assert not result.pages
  assert result.gaps == {'outside_type_folders': ['unsorted/loose.pdf'], 'unmapped_files': ['1_unknown/unknown.pdf']}


def test_duplicate_type_mapping_is_refused(tmp_path):
  labels = tmp_path / 'ds_labels'
  labels.mkdir()
  (labels / 'types.csv').write_text(
    'folder,classification,document_type,loose_files_as_documents\n'
    '1_type,process,invoice,true\n1_type,discard,invoice,true\n'
  )
  with pytest.raises(ValueError, match='duplicate'):
    convert(tmp_path, [])


def test_unmapped_file_with_multiple_pages_is_reported_once(tmp_path):
  folder = tmp_path / '1_unknown'
  folder.mkdir()
  (folder / 'unknown.pdf').write_bytes(b'unknown type')
  labels = tmp_path / 'ds_labels'
  labels.mkdir()
  (labels / 'types.csv').write_text('folder,classification,document_type,loose_files_as_documents\n')
  digest = hashlib.sha256(b'unknown type').hexdigest()
  result = convert(tmp_path, [Page(digest, 0, 'process', None), Page(digest, 1, 'process', None)])
  assert result.gaps == {'unmapped_files': ['1_unknown/unknown.pdf']}


def test_document_with_unmatched_file_does_not_claim_complete_grouping(tmp_path):
  folder = tmp_path / '1_type' / 'doc'
  folder.mkdir(parents=True)
  (folder / 'one.pdf').write_bytes(b'one')
  (folder / 'two.pdf').write_bytes(b'two')
  labels = tmp_path / 'ds_labels'
  labels.mkdir()
  (labels / 'types.csv').write_text(
    'folder,classification,document_type,loose_files_as_documents\n1_type,process,invoice,false\n'
  )
  digest = hashlib.sha256(b'one').hexdigest()
  result = convert(tmp_path, [Page(digest, 0, 'process', None)])
  assert result.pages == [ReferencePage(digest, 0, 'process', None)]
  assert result.gaps['incomplete_documents'] == ['1_type/doc']


def test_unmapped_files_are_listed_even_without_uploaded_pages(tmp_path):
  folder = tmp_path / '1_unknown'
  folder.mkdir()
  (folder / 'unknown.pdf').write_bytes(b'unknown')
  labels = tmp_path / 'ds_labels'
  labels.mkdir()
  (labels / 'types.csv').write_text('folder,classification,document_type,loose_files_as_documents\n')
  result = convert(tmp_path, [])
  assert result.gaps['unmapped_files'] == ['1_unknown/unknown.pdf']
  assert result.gaps['unmatched_golden_files'] == ['1_unknown/unknown.pdf']


def test_document_with_unprocessed_file_pages_has_no_grouping_reference(tmp_path):
  folder = tmp_path / '1_type' / 'doc'
  folder.mkdir(parents=True)
  (folder / 'one.pdf').write_bytes(b'one')
  labels = tmp_path / 'ds_labels'
  labels.mkdir()
  (labels / 'types.csv').write_text(
    'folder,classification,document_type,loose_files_as_documents\n1_type,process,invoice,false\n'
  )
  digest = hashlib.sha256(b'one').hexdigest()
  result = convert(tmp_path, [Page(digest, 0, 'process', None, file_page_count=2)])
  assert result.pages == [ReferencePage(digest, 0, 'process', None)]
  assert result.gaps['incomplete_documents'] == ['1_type/doc']


def test_a_correction_in_the_application_wins_over_the_folder(tmp_path):
  folder = tmp_path / '1_invoices'
  folder.mkdir()
  (folder / 'two-pages.pdf').write_bytes(b'two pages')
  labels = tmp_path / 'ds_labels'
  labels.mkdir()
  (labels / 'types.csv').write_text(
    'folder,classification,document_type,loose_files_as_documents\n1_invoices,process,invoice,true\n'
  )
  digest = hashlib.sha256(b'two pages').hexdigest()
  result = convert(tmp_path, [
    Page(digest, 0, 'process', None, correction='discard', file_id='f', file_page_count=2),
    Page(digest, 1, 'keep', None, file_id='f', file_page_count=2),
  ])
  assert result.pages == [
    ReferencePage(digest, 0, 'discard', '1_invoices/two-pages.pdf'),
    ReferencePage(digest, 1, 'process', '1_invoices/two-pages.pdf'),
  ]


def test_corrections_that_do_not_reach_the_reference_are_reported(tmp_path):
  (tmp_path / '1_invoices').mkdir()
  (tmp_path / '1_invoices' / 'placed.pdf').write_bytes(b'placed')
  (tmp_path / '9_unmapped').mkdir()
  (tmp_path / '9_unmapped' / 'unmapped.pdf').write_bytes(b'unmapped')
  labels = tmp_path / 'ds_labels'
  labels.mkdir()
  (labels / 'types.csv').write_text(
    'folder,classification,document_type,loose_files_as_documents\n1_invoices,process,invoice,true\n'
  )
  placed, unmapped, absent = (hashlib.sha256(content).hexdigest() for content in (b'placed', b'unmapped', b'absent'))
  result = convert(tmp_path, [
    Page(placed, 0, 'process', None, correction='keep', file_id='f1', page_id='p1'),
    Page(unmapped, 0, 'process', None, correction='keep', file_id='f2', page_id='p2'),
    Page(absent, 0, 'process', None, correction='discard', file_id='f3', page_id='p3'),
    Page(absent, 1, 'process', None, file_id='f3', page_id='p4'),
  ])
  assert result.pages == [ReferencePage(placed, 0, 'keep', '1_invoices/placed.pdf')]
  assert result.gaps['corrections_not_in_reference'] == ['p2', 'p3']


def test_a_correction_on_a_file_uploaded_twice_is_reported(tmp_path):
  (tmp_path / '1_invoices').mkdir()
  (tmp_path / '1_invoices' / 'twice.pdf').write_bytes(b'twice')
  labels = tmp_path / 'ds_labels'
  labels.mkdir()
  (labels / 'types.csv').write_text(
    'folder,classification,document_type,loose_files_as_documents\n1_invoices,process,invoice,true\n'
  )
  digest = hashlib.sha256(b'twice').hexdigest()
  result = convert(tmp_path, [
    Page(digest, 0, 'process', None, correction='keep', file_id='f1', page_id='p1'),
    Page(digest, 0, 'process', None, file_id='f2', page_id='p2'),
  ])
  assert not result.pages
  assert result.gaps['corrections_not_in_reference'] == ['p1']
