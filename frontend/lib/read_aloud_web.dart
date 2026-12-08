import 'dart:async';
import 'dart:js_interop';
import 'dart:math';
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
  // The clip or utterance in progress, so stop() can release its caller.
  // Each handler completes only its own completer: late events from an
  // earlier clip or a cancelled utterance must not end the current one.
  Completer<void>? _done;

  Completer<void> _begin() {
    _release();
    return _done = Completer<void>();
  }

  void _release() {
    final done = _done;
    _done = null;
    if (done != null && !done.isCompleted) done.complete();
  }

  @override
  Future<void> playMp3(Uint8List bytes) async {
    final done = _begin();
    void finish([Object? error]) {
      if (done.isCompleted) return;
      error == null ? done.complete() : done.completeError(error);
    }

    final url = web.URL.createObjectURL(
      web.Blob([bytes.toJS].toJS, web.BlobPropertyBag(type: 'audio/mpeg')),
    );
    _audio
      // `ended` is false again once a new src loads, so an `ended` event still
      // queued from the previous clip is ignored.
      ..onended = ((web.Event _) {
        if (_audio.ended) finish();
      }).toJS
      ..onerror = ((JSAny? _) => finish(StateError('audio error'))).toJS
      ..src = url;
    _audio.play().toDart.then((_) {}, onError: finish);
    try {
      await done.future;
    } finally {
      if (identical(_done, done)) _done = null;
      web.URL.revokeObjectURL(url);
    }
  }

  @override
  Future<void> speakDevice(String text, String lang) async {
    final done = _begin();
    void finish([Object? _]) {
      if (!done.isCompleted) done.complete();
    }

    // Chrome sometimes never fires `end`, and iOS may stay silent without a
    // tap; a generous per-character limit keeps the queue moving.
    final watchdog = Timer(
      Duration(milliseconds: max(8000, text.length * 250)),
      finish,
    );
    final utterance = web.SpeechSynthesisUtterance(text)
      ..lang = lang == 'en' ? 'en-US' : 'ko-KR'
      ..onend = ((web.Event _) => finish()).toJS
      // A missing voice must not stall the queue; skip the sentence instead.
      ..onerror = ((web.Event _) => finish()).toJS;
    web.window.speechSynthesis.speak(utterance);
    try {
      await done.future;
    } finally {
      watchdog.cancel();
      if (identical(_done, done)) _done = null;
    }
  }

  @override
  void stop() {
    _audio
      ..onended = null
      ..onerror = null
      ..pause();
    web.window.speechSynthesis.cancel();
    _release();
  }

  @override
  void unlock() {
    // A clip already playing proves the element is unlocked, and swapping its
    // src would leave that clip's caller waiting forever.
    if (_audio.paused) {
      _audio
        ..onended = null
        ..onerror = null
        ..src = _silence;
      _audio.play().toDart.ignore();
    }
    web.window.speechSynthesis.speak(web.SpeechSynthesisUtterance(''));
  }
}
