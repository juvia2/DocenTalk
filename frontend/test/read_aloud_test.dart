import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:artlog_web/api/artlog_api.dart';
import 'package:artlog_web/models.dart';
import 'package:artlog_web/read_aloud.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

class FakeSpeaker implements Speaker {
  FakeSpeaker(this.log);
  final List<String> log;
  bool failMp3 = false, failDevice = false;
  // While set, a clip keeps playing until stop() (like WebSpeaker).
  Completer<void>? hold;
  @override
  Future<void> playMp3(Uint8List bytes) async {
    if (failMp3) throw StateError('autoplay blocked');
    log.add('play ${utf8.decode(bytes)}');
    await hold?.future;
  }

  @override
  Future<void> speakDevice(String text, String lang) async {
    if (failDevice) throw StateError('no speechSynthesis');
    log.add('device $text $lang');
  }

  @override
  void stop() {
    log.add('stop');
    hold?.complete();
    hold = null;
  }

  @override
  void unlock() {}
}

const s1 = SpokenSentence('one', 'ko', 'a');
const s2 = SpokenSentence('two', 'ko', 'b');
const s3 = SpokenSentence('three', 'ko', 'c');

void main() {
  late List<String> log;
  late FakeSpeaker speaker;
  setUp(() {
    log = [];
    speaker = FakeSpeaker(log);
  });

  Future<Uint8List> okFetch(SpokenSentence s) async {
    log.add('fetch ${s.text}');
    return Uint8List.fromList(utf8.encode(s.text));
  }

  test('plays sentences in order and prefetches the next', () async {
    final reader = ReadAloud(speaker, okFetch);
    await reader.playTurn(const ChatTurn('assistant', 'x', speech: [s1, s2]));
    expect(log.where((l) => l != 'stop'), [
      'fetch one',
      'fetch two',
      'play one',
      'play two',
    ]);
    expect(reader.playing, isNull);
  });

  test('a voice change refetches the sentence after the one playing', () async {
    var voice = 'female';
    final reader = ReadAloud(speaker, (s) async {
      log.add('fetch ${s.text} $voice');
      return Uint8List.fromList(utf8.encode('${s.text} $voice'));
    });
    final clip = speaker.hold = Completer<void>();
    reader
      ..enqueue(s1)
      ..enqueue(s2);
    await pumpEventQueue();
    voice = 'male';
    reader.refetchPending();
    speaker.hold = null;
    clip.complete();
    await pumpEventQueue();
    expect(log, [
      'fetch one female',
      'fetch two female',
      'play one female',
      'fetch two male',
      'play two male',
    ]);
  });

  test('stale audio after stop is never played', () async {
    final pending = Completer<Uint8List>();
    final reader = ReadAloud(speaker, (s) => pending.future);
    reader.enqueue(s1);
    reader.stop();
    pending.complete(Uint8List.fromList(utf8.encode('one')));
    await pumpEventQueue();
    expect(
      log.where((l) => l.startsWith('play') || l.startsWith('device')),
      isEmpty,
    );
  });

  test(
    'stop during playback ends the run and the reader still works',
    () async {
      final reader = ReadAloud(speaker, okFetch);
      final run = reader.playTurn(
        const ChatTurn('assistant', 'x', speech: [s1]),
      );
      // After playTurn's own initial stop(), which would release it.
      speaker.hold = Completer();
      await pumpEventQueue();
      expect(log.last, 'play one');
      reader.stop();
      await run;
      expect(reader.playing, isNull);
      log.clear();
      await reader.playTurn(const ChatTurn('assistant', 'x', speech: [s2]));
      expect(log.where((l) => l.startsWith('play')), ['play two']);
    },
  );

  test('prefetched next sentence never plays after stop', () async {
    final reader = ReadAloud(speaker, okFetch);
    unawaited(
      reader.playTurn(const ChatTurn('assistant', 'x', speech: [s1, s2])),
    );
    speaker.hold = Completer();
    await pumpEventQueue();
    expect(log, containsAll(['fetch two', 'play one']));
    reader.stop();
    await pumpEventQueue();
    expect(log.where((l) => l.startsWith('play')), ['play one']);
    expect(log.where((l) => l.startsWith('device')), isEmpty);
  });

  test('a new turn right after stop plays only the new turn', () async {
    final reader = ReadAloud(speaker, okFetch);
    unawaited(
      reader.playTurn(const ChatTurn('assistant', 'x', speech: [s1, s2])),
    );
    speaker.hold = Completer();
    await pumpEventQueue();
    await reader.playTurn(const ChatTurn('assistant', 'y', speech: [s3]));
    await pumpEventQueue();
    expect(log.where((l) => !l.startsWith('fetch')), [
      'stop',
      'play one',
      'stop',
      'play three',
    ]);
  });

  test('device voice failure skips the sentence instead of hanging', () async {
    speaker.failDevice = true;
    final reader = ReadAloud(speaker, okFetch);
    await reader.playTurn(const ChatTurn('assistant', '하나. 둘.'));
    expect(reader.playing, isNull);
    speaker.failDevice = false;
    await reader.playTurn(const ChatTurn('assistant', 'x', speech: [s1]));
    expect(log.last, 'play one');
  });

  test('falls back to device voice when fetch fails', () async {
    final reader = ReadAloud(
      speaker,
      (s) async => throw const ApiException('x', status: 502),
    );
    await reader.playTurn(const ChatTurn('assistant', 'x', speech: [s1]));
    expect(log.last, 'device one ko');
    expect(reader.deviceVoice, isFalse);
  });

  test(
    '503 (server voice not configured) switches to device voice for the rest',
    () async {
      final fetched = <String>[];
      final reader = ReadAloud(speaker, (s) async {
        fetched.add(s.text);
        throw const ApiException('x', status: 503);
      });
      await reader.playTurn(
        const ChatTurn('assistant', 'x', speech: [s1, s2, s3]),
      );
      expect(reader.deviceVoice, isTrue);
      expect(fetched, ['one', 'two']);
    },
  );

  test('unsigned sentence and failed playback use the device voice', () async {
    speaker.failMp3 = true;
    final reader = ReadAloud(speaker, okFetch);
    await reader.playTurn(
      const ChatTurn(
        'assistant',
        'x',
        speech: [SpokenSentence('none', 'en', ''), s1],
      ),
    );
    expect(log.where((l) => l != 'stop'), [
      'fetch one',
      'device none en',
      'device one ko',
    ]);
  });

  test('quota 429 switches to device voice for the rest', () async {
    final fetched = <String>[];
    final reader = ReadAloud(speaker, (s) async {
      fetched.add(s.text);
      throw const ApiException('x', status: 429);
    });
    await reader.playTurn(
      const ChatTurn('assistant', 'x', speech: [s1, s2, s3]),
    );
    expect(reader.deviceVoice, isTrue);
    // s2 was already being prefetched when the quota answer arrived.
    expect(fetched, ['one', 'two']);
    expect(log.where((l) => l.startsWith('device')), [
      'device one ko',
      'device two ko',
      'device three ko',
    ]);
  });

  test('turn without speech reads content with device voice', () async {
    var calls = 0;
    final reader = ReadAloud(speaker, (s) async {
      calls++;
      return Uint8List(0);
    });
    await reader.playTurn(const ChatTurn('assistant', '첫 문장이다. 둘째 문장이다!  셋째'));
    expect(calls, 0);
    expect(log.where((l) => l.startsWith('device')), [
      'device 첫 문장이다. ko',
      'device 둘째 문장이다! ko',
      'device 셋째 ko',
    ]);
  });

  test('speech is parsed from saved messages and replies', () {
    final turn = ChatTurn.fromJson({
      'role': 'assistant',
      'content': 'one',
      'sources': [],
      'speech': [s1.toJson()],
    });
    expect(turn.speech.single.sig, 'a');
    expect(
      ChatTurn.fromJson({'role': 'user', 'content': 'q', 'sources': []}).speech,
      isEmpty,
    );
  });

  test('chatStream delivers sentences and the final speech', () async {
    const body =
        'event: sentence\ndata: {"text":"one","lang":"ko","sig":"a"}\n\n'
        'event: done\ndata: {"answer":"one","refused":false,"sources":[],'
        '"speech":[{"text":"one","lang":"ko","sig":"a"}]}\n\n';
    final api = ArtlogApi(
      baseUrl: 'http://x',
      client: MockClient(
        (r) async => http.Response(
          body,
          200,
          headers: {'content-type': 'text/event-stream; charset=utf-8'},
        ),
      ),
    );
    final got = <SpokenSentence>[];
    final reply = await api.chatStream(
      '1',
      'q',
      const [],
      onSentence: (s) async => got.add(s),
    );
    expect(got.single.text, 'one');
    expect(reply.speech.single.sig, 'a');
  });

  test('synthesize returns bytes or throws with the status', () async {
    var status = 200;
    final api = ArtlogApi(
      baseUrl: 'http://x',
      client: MockClient((r) async {
        expect(r.url.path, '/api/tts');
        expect(jsonDecode(r.body), {...s1.toJson(), 'voice': 'male'});
        return http.Response.bytes([1, 2], status);
      }),
    );
    expect(await api.synthesize(s1, 'male'), [1, 2]);
    status = 429;
    await expectLater(
      api.synthesize(s1, 'male'),
      throwsA(isA<ApiException>().having((e) => e.status, 'status', 429)),
    );
  });

  test('a quota answer after dispose does not notify', () async {
    final answer = Completer<Uint8List>();
    final reader = ReadAloud(speaker, (_) => answer.future);
    reader.enqueue(s1);
    reader
      ..stop()
      ..dispose();
    answer.completeError(ApiException('quota', status: 429));
    await pumpEventQueue();
  });
}
