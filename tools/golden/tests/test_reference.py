from golden.compare import ReferencePage
from golden.reference import read_reference, write_reference


def test_reference_csv_round_trip(tmp_path):
  path = tmp_path / 'reference.csv'
  pages = [ReferencePage('abc', 0, 'process', 'group/document'), ReferencePage('def', 1, 'keep', None)]
  write_reference(path, pages)
  assert path.read_text() == (
    'file_hash,page_index,classification,document_key\n'
    'abc,0,process,group/document\n'
    'def,1,keep,\n'
  )
  assert read_reference(path) == pages
