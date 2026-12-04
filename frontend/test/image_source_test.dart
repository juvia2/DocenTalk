import 'package:artlog_web/models.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  Artwork art(String url) =>
      Artwork(id: '1', slug: 's', title: 't', artistId: 'a', sourceUrl: url);

  test('이미지 출처 이름', () {
    expect(art('https://commons.wikimedia.org/wiki/File:x.jpg').imageSource, '위키미디어 공용');
    expect(art('https://www.museum.go.kr/a').imageSource, '국립중앙박물관');
    expect(art('https://example.org/a').imageSource, 'example.org');
    expect(art('').imageSource, '');
  });
}
