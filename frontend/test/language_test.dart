import 'package:artlog_web/api/artlog_api.dart';
import 'package:artlog_web/l10n/strings.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  tearDown(() => useLang('ko'));

  test('first visit follows the browser, a saved choice wins', () {
    expect(pickLang(null, 'ko'), 'ko');
    expect(pickLang(null, 'en'), 'en');
    expect(pickLang(null, 'fr'), 'en');
    expect(pickLang('ko', 'en'), 'ko');
    expect(pickLang('en', 'ko'), 'en');
    expect(pickLang('xx', 'ko'), 'ko');
  });

  test('requests carry lang only in English', () {
    final api = ArtlogApi(baseUrl: 'http://x.test');
    expect(api.uri('artworks').toString(), 'http://x.test/api/artworks');
    useLang('en');
    expect(api.uri('artworks').queryParameters, {'lang': 'en'});
    expect(api.uri('artworks', {'q': 'a'}).queryParameters, {'q': 'a', 'lang': 'en'});
  });

  test('tr follows the chosen language', () {
    expect(tr.settings, '설정');
    useLang('en');
    expect(tr.settings, 'Settings');
  });
}
