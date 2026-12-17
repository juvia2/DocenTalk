import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:artlog_web/api/artlog_api.dart';
import 'package:artlog_web/config.dart';
import 'package:artlog_web/docent_conversation.dart';
import 'package:artlog_web/models.dart';
import 'package:artlog_web/read_aloud.dart';
import 'package:artlog_web/state.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

class FakeSpeaker implements Speaker {
  final log = <String>[];
  // While set, a clip keeps playing until it completes.
  Completer<void>? hold;
  @override
  Future<void> playMp3(Uint8List bytes) async {
    log.add('play ${utf8.decode(bytes)}');
    await hold?.future;
  }

  @override
  Future<void> speakDevice(String text, String lang) async =>
      log.add('device $text');
  @override
  void stop() => log.add('stop');
  @override
  void unlock() => log.add('unlock');
}

const _stream =
    'event: sentence\ndata: {"text":"첫 문장.","lang":"ko","sig":"a"}\n\n'
    'event: sentence\ndata: {"text":"둘째 문장.","lang":"ko","sig":"b"}\n\n';
const _done =
    'event: done\ndata: {"answer":"첫 문장. 둘째 문장.","refused":false,'
    '"sources":[],"speech":[{"text":"첫 문장.","lang":"ko","sig":"a"},'
    '{"text":"둘째 문장.","lang":"ko","sig":"b"}]}\n\n';

void main() {
  late FakeSpeaker speaker;
  // Lets the test look at the conversation between the sentences and done.
  late Completer<void> release;
  // The voice field of each /api/tts request, in order.
  late List<String?> voices;

  Future<DocentConversation> open({bool? autoplay, String? voice}) async {
    SharedPreferences.setMockInitialValues({
      'docent.autoplay': ?autoplay,
      'docent.voice': ?voice,
    });
    voices = [];
    final api = ArtlogApi(
      baseUrl: 'http://x',
      client: MockClient.streaming((r, sent) async {
        if (r.url.path.endsWith('/tts')) {
          final request = jsonDecode(await sent.bytesToString()) as Map;
          voices.add(request['voice'] as String?);
          final text = request['text'] as String;
          return http.StreamedResponse(Stream.value(utf8.encode(text)), 200);
        }
        Stream<List<int>> body() async* {
          yield utf8.encode(_stream);
          await release.future;
          yield utf8.encode(_done);
        }

        return http.StreamedResponse(
          body(),
          200,
          headers: {'content-type': 'text/event-stream; charset=utf-8'},
        );
      }),
    );
    final state = ArtlogState(
      const AppConfig(demo: false),
      api,
      await SharedPreferences.getInstance(),
    );
    speaker = FakeSpeaker();
    return DocentConversation(state, _art, speaker: speaker);
  }

  setUp(() => release = Completer<void>());

  test('streamed sentences are shown joined with one space', () async {
    final c = await open(autoplay: false);
    final asking = c.ask('질문');
    await pumpEventQueue();
    expect(c.messages.last.content, '첫 문장. 둘째 문장.');
    release.complete();
    await asking;
    expect(c.messages.last.speech.map((s) => s.sig), ['a', 'b']);
    expect(speaker.log.where((l) => l != 'stop'), isEmpty);
    expect(c.speakingAnswer, isFalse);
  });

  test('autoplay reads each sentence and a new question stops it', () async {
    final c = await open(autoplay: true);
    final asking = c.ask('질문');
    await pumpEventQueue();
    expect(speaker.log.where((l) => l != 'stop'), [
      // A remembered choice still unlocks audio inside the sending tap.
      'unlock',
      'play 첫 문장.',
      'play 둘째 문장.',
    ]);
    release.complete();
    await asking;
    speaker.log.clear();
    release = Completer<void>();
    unawaited(c.ask('다음 질문'));
    expect(speaker.log, contains('stop'));
  });

  test('the finished answer shows as playing while it is still read', () async {
    final c = await open(autoplay: true);
    speaker.hold = Completer<void>();
    final asking = c.ask('질문');
    await pumpEventQueue();
    release.complete();
    await asking;
    expect(c.reader.playing, same(c.messages.last));
    speaker.hold!.complete();
    speaker.hold = null;
    await pumpEventQueue();
    expect(c.reader.playing, isNull);
  });

  test('stopping a streamed answer drops the rest of it', () async {
    final c = await open(autoplay: true);
    speaker.hold = Completer<void>();
    final asking = c.ask('질문');
    await pumpEventQueue();
    expect(c.speakingAnswer, isTrue);
    c.stopReading();
    expect(c.speakingAnswer, isFalse);
    speaker.hold!.complete();
    speaker.hold = null;
    release.complete();
    await asking;
    expect(speaker.log, isNot(contains('play 둘째 문장.')));
    expect(c.reader.playing, isNull);
  });

  test('the chosen voice is sent with each sentence', () async {
    final c = await open(autoplay: true, voice: 'male');
    final asking = c.ask('질문');
    release.complete();
    await asking;
    await pumpEventQueue();
    expect(voices, ['male', 'male']);
  });

  test('without a choice one voice is picked once and remembered', () async {
    final c = await open(autoplay: true);
    expect(c.state.readVoice, isNull);
    final asking = c.ask('질문');
    release.complete();
    await asking;
    await pumpEventQueue();
    expect(voices, hasLength(2));
    expect(voices.toSet(), hasLength(1));
    expect(['female', 'male'], contains(voices.first));
    expect(c.state.prefs.getString('docent.voice'), voices.first);
  });

  test('autoplay choice is remembered', () async {
    final c = await open();
    expect(c.state.autoplayAnswers, isNull);
    c.state.setAutoplayAnswers(true);
    expect(c.state.autoplayAnswers, isTrue);
    expect(c.state.prefs.getBool('docent.autoplay'), isTrue);
  });
  test('preview mode answers exhibition questions without the server', () async {
    SharedPreferences.setMockInitialValues({});
    var calls = 0;
    final api = ArtlogApi(
      baseUrl: 'http://x',
      client: MockClient((r) async {
        calls++;
        return http.Response('', 500);
      }),
    );
    final state = ArtlogState(
      const AppConfig(demo: true),
      api,
      await SharedPreferences.getInstance(),
    );
    final c = DocentConversation(
      state,
      Artwork.fromJson({
        'id': '5',
        'title': '설송도',
        'artist_name': '이인상',
        'year_label': '조선 18세기',
        'description': '눈 덮인 소나무 두 그루를 그렸다.',
      }),
      exhibition: 'yi-in-sang-2026',
      speaker: FakeSpeaker(),
    );
    await c.ask('언제 그렸어?');
    expect(calls, 0);
    expect(c.error, isNull);
    expect(c.messages.last.content, contains('조선 18세기'));
  });
}

final _art = Artwork.fromJson({'id': '1', 'title': 't'});
