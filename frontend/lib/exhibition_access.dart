import 'dart:async';
import 'dart:js_interop';

import 'package:web/web.dart' as web;

/// The on-site pass of a partner exhibition. It lives in sessionStorage, so it
/// is gone when the tab closes; the server decides whether it is still valid.
class ExhibitionAccess {
  static String _key(String slug) => 'exhibition-pass:$slug';

  // Storage can throw in private windows; a missing pass just means "locked".
  static String? passFor(String slug) {
    try {
      return web.window.sessionStorage.getItem(_key(slug));
    } catch (_) {
      return null;
    }
  }

  static void save(String slug, String pass) {
    try {
      web.window.sessionStorage.setItem(_key(slug), pass);
    } catch (_) {}
  }

  static void clear(String slug) {
    try {
      web.window.sessionStorage.removeItem(_key(slug));
    } catch (_) {}
  }
}

enum LocationFailure implements Exception {
  denied,
  unavailable,
  timeout,
  unsupported,
}

/// One high-accuracy reading of the browser's position. Asking is what makes
/// the browser show its permission prompt, so call this only from a button.
Future<({double lat, double lng, double accuracy})> currentPosition() {
  final done = Completer<({double lat, double lng, double accuracy})>();
  try {
    web.window.navigator.geolocation.getCurrentPosition(
      ((web.GeolocationPosition p) {
        if (done.isCompleted) return;
        done.complete((
          lat: p.coords.latitude,
          lng: p.coords.longitude,
          accuracy: p.coords.accuracy,
        ));
      }).toJS,
      ((web.GeolocationPositionError e) {
        if (done.isCompleted) return;
        done.completeError(switch (e.code) {
          web.GeolocationPositionError.PERMISSION_DENIED =>
            LocationFailure.denied,
          web.GeolocationPositionError.TIMEOUT => LocationFailure.timeout,
          _ => LocationFailure.unavailable,
        });
      }).toJS,
      web.PositionOptions(
        enableHighAccuracy: true,
        timeout: 10000,
        maximumAge: 0,
      ),
    );
  } catch (_) {
    return Future.error(LocationFailure.unsupported);
  }
  // Some browsers never call back when the prompt is dismissed.
  return done.future.timeout(
    const Duration(seconds: 15),
    onTimeout: () => throw LocationFailure.timeout,
  );
}
