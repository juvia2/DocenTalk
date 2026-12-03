import 'package:artlog_web/models.dart';
import 'package:artlog_web/state.dart';
import 'package:flutter_test/flutter_test.dart';

Artwork art(String title, String artist, String year) =>
    Artwork(id: '1', slug: 's', title: title, artistId: 'a', artistName: artist, year: year);

void main() {
  test('josa follows the final consonant', () {
    expect(josa('세잔', '이', '가'), '이');
    expect(josa('모네', '이', '가'), '가');
    expect(josa('‘별이 빛나는 밤’', '은', '는'), '은');
    expect(josa('‘No. 5’', '은', '는'), '는');
  });

  test('docent-style answer', () {
    expect(whenPaintedAnswer(art('카드놀이하는 사람들', '폴 세잔', '1892–1893년경')),
        '‘카드놀이하는 사람들’은 폴 세잔이 1892–1893년경에 그린 작품입니다.');
    expect(whenPaintedAnswer(art('수련', '클로드 모네', '1877')),
        '‘수련’은 클로드 모네가 1877년에 그린 작품입니다.');
    expect(whenPaintedAnswer(art('설경', '정선', '1745년 무렵 (화풍 추정)')),
        '‘설경’은 정선이 1745년 무렵에 그린 작품입니다(화풍 추정).');
    expect(whenPaintedAnswer(art('이인상 초상 (작가 미상)', '작가 미상', '조선 18세기')),
        '‘이인상 초상 (작가 미상)’은 조선 18세기에 그려진 작가 미상의 작품입니다.');
  });
}
