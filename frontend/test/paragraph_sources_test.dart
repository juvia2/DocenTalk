import 'package:artlog_web/models.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  Source source(Object? paragraphs) => Source.fromJson({
    'document_id': 4,
    'title': 't',
    'doc_type': 'artwork_commentary',
    'paragraphs': paragraphs,
  });

  test('each paragraph lists the chip numbers of its own sources', () {
    final sources = [source([1, 3]), source([2, 3]), source(null)];
    expect(sourceNumbers(sources, 1), [1]);
    expect(sourceNumbers(sources, 2), [2]);
    expect(sourceNumbers(sources, 3), [1, 2]);
    // Saved answers from before paragraphs existed have none.
    expect(sourceNumbers(sources, 4), isEmpty);
  });
}
