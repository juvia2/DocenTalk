/// 화면 언어. 문구는 위젯 밖(상태·API·모델)에서도 쓰므로 전역 [tr]로 읽는다.
/// 언어는 시작할 때 한 번 정하고, 바꿀 때는 저장한 뒤 페이지를 새로고침한다.
library;

import 'dart:ui' show Locale;

import 'app_localizations.dart';

export 'app_localizations.dart';

const langKey = 'lang';

String appLang = 'ko';
AppLocalizations tr = lookupAppLocalizations(const Locale('ko'));

bool get isEnglish => appLang == 'en';

/// 저장해 둔 선택이 있으면 그것, 없으면 브라우저가 한국어일 때만 한국어.
String pickLang(String? saved, String browserLanguage) {
  if (saved == 'ko' || saved == 'en') return saved!;
  return browserLanguage.startsWith('ko') ? 'ko' : 'en';
}

void useLang(String lang) {
  appLang = lang;
  tr = lookupAppLocalizations(Locale(lang));
}
