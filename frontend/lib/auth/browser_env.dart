import 'package:web/web.dart' as web;

String get _agent => web.window.navigator.userAgent;

/// KakaoTalk, Instagram, Naver, Facebook and Line open links in their own
/// browser, where Google refuses to sign in.
bool get isInAppBrowser =>
    RegExp(r'KAKAOTALK|Instagram|NAVER|FBAN|FBAV|Line/').hasMatch(_agent);

void reloadPage() => web.window.location.reload();

// Storage can throw in private windows; then the value is simply missing.
String? sessionValue(String key) {
  try {
    return web.window.sessionStorage.getItem(key);
  } catch (_) {
    return null;
  }
}

void setSessionValue(String key, String? value) {
  try {
    if (value == null) {
      web.window.sessionStorage.removeItem(key);
    } else {
      web.window.sessionStorage.setItem(key, value);
    }
  } catch (_) {}
}
