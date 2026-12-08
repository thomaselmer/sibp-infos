from golden.compare import Page, ReferencePage, compare, difference, shift


def test_classification_uses_suggestion_not_correction():
  reference = [ReferencePage('hash', 0, 'invoice', 'doc')]
  pages = [Page('hash', 0, 'letter', 'doc', correction='invoice')]
  result = compare(reference, pages)
  assert result.classes['invoice'].correct == 0
  assert result.classes['invoice'].total == 1


def test_grouping_reports_exact_split_joined_and_missing():
  reference = [ReferencePage(str(i), 0, 'invoice', doc) for i, doc in enumerate(
    ['exact', 'split', 'split', 'joined', 'joined', 'missing'])]
  reference.append(ReferencePage('extra', 0, 'invoice', 'other'))
  pages = [Page(str(i), 0, 'invoice', doc) for i, doc in enumerate(
    ['a', 'b', 'c', 'd', 'd'])]
  pages.append(Page('extra', 0, 'invoice', 'd'))
  result = compare(reference, pages)
  assert result.documents == {
    'exact': 'exact', 'split': 'split', 'joined': 'joined', 'missing': 'unmeasured', 'other': 'joined',
  }
  assert result.gaps == {'missing_pages': 1, 'unmatched_pages': 0}


def test_unknown_pages_do_not_affect_grouping():
  reference = [ReferencePage('known', 0, 'invoice', 'doc')]
  pages = [Page('known', 0, 'invoice', 'a'), Page('unknown', 0, 'invoice', 'a')]
  result = compare(reference, pages)
  assert result.documents == {'doc': 'exact'}
  assert result.gaps['unmatched_pages'] == 1


def test_document_can_be_both_split_and_joined():
  reference = [
    ReferencePage('a', 0, 'process', 'first'),
    ReferencePage('b', 0, 'process', 'first'),
    ReferencePage('c', 0, 'process', 'second'),
  ]
  pages = [Page('a', 0, 'process', 'x'), Page('b', 0, 'process', 'y'), Page('c', 0, 'process', 'y')]
  result = compare(reference, pages)
  assert result.documents == {'first': 'split and joined', 'second': 'joined'}
  assert result.document_counts == {'exact': 0, 'split': 1, 'joined': 2, 'unmeasured': 0}


def test_shift_reports_percentage_point_change():
  reference = [ReferencePage('a', 0, 'invoice', None), ReferencePage('b', 0, 'invoice', None)]
  before = compare(reference, [Page('a', 0, 'invoice', None), Page('b', 0, 'other', None)])
  after = compare(reference, [Page('a', 0, 'invoice', None), Page('b', 0, 'invoice', None)])
  assert shift(before, after) == {'invoice': {'before': 50.0, 'after': 100.0, 'change': 50.0}}


def test_shift_retains_a_class_missing_from_the_later_run():
  reference = [ReferencePage('one', 0, 'invoice', None)]
  before = compare(reference, [Page('one', 0, 'invoice', None)])
  after = compare(reference, [])
  assert shift(before, after) == {'invoice': {'before': 100.0, 'after': None, 'change': None}}


def test_ambiguous_uploaded_page_is_not_measured():
  reference = [ReferencePage('hash', 0, 'invoice', 'doc')]
  pages = [Page('hash', 0, 'invoice', 'one', file_id='1'), Page('hash', 0, 'invoice', 'two', file_id='2')]
  result = compare(reference, pages)
  assert not result.classes
  assert result.documents['doc'] == 'unmeasured'
  assert result.gaps['ambiguous_pages'] == 2


def test_identical_uploaded_files_remain_ambiguous_when_pages_do_not_overlap():
  reference = [ReferencePage('hash', 0, 'invoice', 'doc'), ReferencePage('hash', 1, 'invoice', 'doc')]
  pages = [Page('hash', 0, 'invoice', 'one', file_id='1'), Page('hash', 1, 'invoice', 'two', file_id='2')]
  result = compare(reference, pages)
  assert not result.classes
  assert result.documents['doc'] == 'unmeasured'
  assert result.gaps['ambiguous_pages'] == 2


def test_difference_reports_document_and_gap_changes():
  reference = [ReferencePage('one', 0, 'invoice', 'doc'), ReferencePage('two', 0, 'invoice', 'doc')]
  before = compare(reference, [Page('one', 0, 'invoice', 'a')])
  after = compare(reference, [Page('one', 0, 'invoice', 'a'), Page('two', 0, 'invoice', 'a')])
  result = difference(before, after)
  assert result.documents == {'doc': ('unmeasured', 'exact')}
  assert result.gaps['missing_pages'] == -1


def test_counts_for_a_document_group_by_key_prefix():
  reference = [
    ReferencePage('a', 0, 'process', 'bescheide/one'),
    ReferencePage('b', 0, 'process', 'bescheide/two'),
    ReferencePage('c', 0, 'process', 'bescheide/two'),
    ReferencePage('d', 0, 'process', 'plans/set'),
    ReferencePage('e', 0, 'process', 'bescheide/lost'),
  ]
  pages = [
    Page('a', 0, 'process', 'x'), Page('b', 0, 'process', 'y'), Page('c', 0, 'process', 'z'),
    Page('d', 0, 'process', 'w'),
  ]
  result = compare(reference, pages)
  assert result.counts_for('bescheide') == {'exact': 1, 'split': 1, 'joined': 0, 'unmeasured': 1}
  assert result.counts_for('plans') == {'exact': 1, 'split': 0, 'joined': 0, 'unmeasured': 0}
  assert result.counts_for(None) == result.document_counts
  assert result.counts_for('bes') == {'exact': 0, 'split': 0, 'joined': 0, 'unmeasured': 0}
