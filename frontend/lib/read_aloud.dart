import 'dart:async';

import 'package:flutter/foundation.dart';

import 'api/artlog_api.dart';
import 'l10n/strings.dart';
import 'models.dart';

/// Browser audio output; the real one is `WebSpeaker` in read_aloud_web.dart.
abstract class Speaker {
  /// Completes when the clip ends or [stop] is called; throws if it cannot play.
  Future<void> playMp3(Uint8List bytes);
  Future<void> speakDevice(String text, String lang);
  void stop();

  /// Call inside a user tap so later playback is not blocked as autoplay.
  void unlock();
}

class _Item {
  _Item(this.sentence);
  final SpokenSentence sentence;
  Future<Uint8List?>? audio;
}

/// Reads answer sentences one after another in the service voice, falling
/// back to the device voice whenever that voice is unavailable.
class ReadAloud extends ChangeNotifier {
  ReadAloud(this.speaker, this.fetch);
  final Speaker speaker;
  final Future<Uint8List> Function(SpokenSentence) fetch;
  ChatTurn? playing;
  // Set once the server's daily free quota is used up or its voice is not configured; stays on afterwards.
  bool deviceVoice = false;

  // The first item is the one playing; the second is being prefetched.
  final _queue = <_Item>[];
  // Bumped by stop() so audio arriving for an earlier run is dropped.
  int _generation = 0;
  Future<void>? _run;
  bool get active => _run != null;
  bool _disposed = false;

  @override
  void dispose() {
    _disposed = true;
    super.dispose();
  }

  void enqueue(SpokenSentence s) {
    _queue.add(_Item(s));
    if (_run == null) {
      _run = _play(_generation);
    } else {
      _prefetch();
    }
  }

  Future<void> playTurn(ChatTurn t) async {
    stop();
    playing = t;
    notifyListeners();
    final lang = isEnglish ? 'en' : 'ko';
    final sentences = t.speech.isNotEmpty
        ? t.speech
        : t.content
              .split(RegExp(r'(?<=[.!?。])\s+'))
              .map((s) => s.trim())
              .where((s) => s.isNotEmpty)
              .map((s) => SpokenSentence(s, lang, ''));
    sentences.forEach(enqueue);
    await _run;
  }

  void stop() {
    ++_generation;
    _queue.clear();
    _run = null;
    speaker.stop();
    if (playing != null) {
      playing = null;
      notifyListeners();
    }
  }

  /// Drops audio fetched ahead of the sentence now playing, so a changed
  /// voice applies from the next sentence.
  void refetchPending() {
    for (final item in _queue.skip(1)) {
      item.audio = null;
    }
    if (_run != null) _prefetch();
  }

  void _prefetch() {
    for (final item in _queue.take(2)) {
      item.audio ??= _load(item.sentence);
    }
  }

  Future<Uint8List?> _load(SpokenSentence s) async {
    if (deviceVoice || s.sig.isEmpty) return null;
    try {
      return await fetch(s);
    } on ApiException catch (e) {
      // 429: daily quota used up; 503: server voice not configured. Neither will recover this session.
      if ((e.status == 429 || e.status == 503) && !deviceVoice) {
        deviceVoice = true;
        if (!_disposed) notifyListeners();
      }
      return null;
    } catch (_) {
      return null;
    }
  }

  // A browser without speech synthesis skips the sentence, not the reader.
  Future<void> _speakDevice(SpokenSentence s) async {
    try {
      await speaker.speakDevice(s.text, s.lang);
    } catch (_) {}
  }

  Future<void> _play(int generation) async {
    bool current() => generation == _generation;
    while (current() && _queue.isNotEmpty) {
      _prefetch();
      final item = _queue.first;
      final bytes = await item.audio!;
      if (!current()) return;
      final s = item.sentence;
      if (bytes != null) {
        try {
          await speaker.playMp3(bytes);
        } catch (_) {
          if (current()) await _speakDevice(s);
        }
      } else {
        await _speakDevice(s);
      }
      if (!current()) return;
      _queue.removeAt(0);
    }
    if (!current()) return;
    _run = null;
    playing = null;
    notifyListeners();
  }
}
