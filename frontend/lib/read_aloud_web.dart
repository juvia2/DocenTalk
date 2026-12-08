import 'dart:async';
import 'dart:js_interop';
import 'dart:typed_data';

import 'package:web/web.dart' as web;

import 'read_aloud.dart';

// A 1 ms silent WAV, played inside a tap to lift iOS autoplay limits.
const _silence =
    'data:audio/wav;base64,'
    'UklGRiwAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQgAAACAgICAgICAgA==';

class WebSpeaker implements Speaker {
  // One element reused for every clip: iOS only lets an element that was
  // unlocked by a tap keep playing later without another tap.
  final _audio = web.HTMLAudioElement();
  // Completes the clip or utterance in progress, also when stopped midway.
  Completer<void>? _done;

  Future<void> _wait() {
    final done = Completer<void>();
    _done = done;
    return done.future;
  }

  void _finish([Object? error]) {
    final done = _done;
    _done = null;
    if (done == null || done.isCompleted) return;
    error == null ? done.complete() : done.completeError(error);
  }

  @override
  Future<void> playMp3(Uint8List bytes) async {
    _finish();
    final url = web.URL.createObjectURL(
      web.Blob([bytes.toJS].toJS, web.BlobPropertyBag(type: 'audio/mpeg')),
    );
    // Also awaited below; ignore() only keeps an early error from going unhandled.
    final done = _wait()..ignore();
    _audio
      ..onended = ((web.Event _) => _finish()).toJS
      ..onerror = ((JSAny? _) => _finish(StateError('audio error'))).toJS
      ..src = url;
    try {
      await _audio.play().toDart;
      await done;
    } catch (_) {
      _finish();
      rethrow;
    } finally {
      web.URL.revokeObjectURL(url);
    }
  }

  @override
  Future<void> speakDevice(String text, String lang) {
    _finish();
    final done = _wait();
    final utterance = web.SpeechSynthesisUtterance(text)
      ..lang = lang == 'en' ? 'en-US' : 'ko-KR'
      ..onend = ((web.Event _) => _finish()).toJS
      // A missing voice must not stall the queue; skip the sentence instead.
      ..onerror = ((web.Event _) => _finish()).toJS;
    web.window.speechSynthesis.speak(utterance);
    return done;
  }

  @override
  void stop() {
    _audio.pause();
    web.window.speechSynthesis.cancel();
    _finish();
  }

  @override
  void unlock() {
    _audio.src = _silence;
    _audio.play().toDart.ignore();
    web.window.speechSynthesis.speak(web.SpeechSynthesisUtterance(''));
  }
}
