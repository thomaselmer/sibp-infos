import pytest

from golden.compare import ReferencePage, compare
from golden.export import read_export

HEADER = (
  'file_hash,page_index,classification,document_key,page_id,suggestion,suggestion_model,correction,'
  'suggested_document,file_id,file_page_count\n'
)


def write_export(path, *rows):
  path.write_text(HEADER + ''.join(f'{row}\n' for row in rows), encoding='utf-8')
  return path


def test_compare_measures_the_suggestion_of_an_export_not_its_correction(tmp_path):
  export = write_export(
    tmp_path / 'export.csv',
    'a,0,keep,,p1,discard,model-a,keep,,f1,2',
    'a,1,process,,p2,process,model-a,,d1,f1,2',
  )
  reference = [ReferencePage('a', 0, 'keep', None), ReferencePage('a', 1, 'process', None)]
  result = compare(reference, read_export(export))
  assert result.classes['keep'].correct == 0
  assert result.classes['process'].correct == 1


def test_compare_measures_grouping_from_the_suggested_documents(tmp_path):
  export = write_export(
    tmp_path / 'export.csv',
    'a,0,process,,p1,process,model-a,,d1,f1,3',
    'a,1,process,,p2,process,model-a,,d1,f1,3',
    'a,2,process,,p3,process,model-a,,d2,f1,3',
  )
  reference = [ReferencePage('a', 0, 'process', 'one'), ReferencePage('a', 1, 'process', 'one'),
               ReferencePage('a', 2, 'process', 'two')]
  assert compare(reference, read_export(export)).documents == {'one': 'exact', 'two': 'exact'}


def test_compare_measures_the_apps_documents_not_the_users_document_key(tmp_path):
  export = write_export(
    tmp_path / 'export.csv',
    'a,0,process,u1,p1,process,model-a,,p1,f1,2',
    'a,1,process,u2,p2,process,model-a,,p1,f1,2',
  )
  reference = [ReferencePage('a', 0, 'process', 'one'), ReferencePage('a', 1, 'process', 'two')]
  assert compare(reference, read_export(export)).documents == {'one': 'joined', 'two': 'joined'}


def test_a_page_not_read_yet_has_no_suggestion_and_no_document(tmp_path):
  export = write_export(tmp_path / 'export.csv', 'a,0,,,p1,,,,,f1,1')
  [page] = read_export(export)
  assert (page.classification, page.model, page.document, page.correction) == (None, None, None, None)


def test_a_reference_file_is_not_taken_for_an_export(tmp_path):
  path = tmp_path / 'reference.csv'
  path.write_text('file_hash,page_index,classification,document_key\na,0,keep,\n', encoding='utf-8')
  with pytest.raises(ValueError, match='not a project export'):
    read_export(path)


def test_a_file_without_a_page_count_is_read(tmp_path):
  [page] = read_export(write_export(tmp_path / 'export.csv', 'a,0,,,p1,keep,model-a,,,f1,'))
  assert (page.classification, page.file_page_count) == ('keep', None)


def test_a_bad_cell_names_the_file_and_line(tmp_path):
  export = write_export(tmp_path / 'export.csv', 'a,0,,,p1,keep,model-a,,,f1,1', 'a,x,,,p2,keep,model-a,,,f1,1')
  with pytest.raises(ValueError, match='export.csv line 3'):
    read_export(export)
