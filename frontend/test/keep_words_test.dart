import 'package:artlog_web/ui/design.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('Korean words break only at spaces', () {
    expect(keepWords('별이 빛나는 밤'), '별⁠이 빛⁠나⁠는 밤');
    expect(keepWords('1888년'), '1888⁠년');
  });

  test('emoji and non-Korean text are left untouched', () {
    for (final s in ['😀😀', '👨‍👩‍👧 🇰🇷 👍🏽', 'The Starry Night']) {
      expect(keepWords(s), s);
    }
  });
}
