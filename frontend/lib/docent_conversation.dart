import 'dart:async';
import 'package:flutter/foundation.dart';
import 'l10n/strings.dart';
import 'models.dart';
import 'read_aloud.dart';
import 'read_aloud_web.dart';
import 'state.dart';

/// One artwork conversation, scoped to the current authentication session.
class DocentConversation extends ChangeNotifier {
  DocentConversation(this.state, this.art, {this.exhibition, Speaker? speaker})
    : reader = ReadAloud(
        speaker ?? WebSpeaker(),
        (s) => state.api.synthesize(s, state.pickReadVoice()),
      ) {
    state.addListener(_identityChanged);
    _identityChanged();
  }
  final ArtlogState state;
  final Artwork art;
  // Slug of a partner exhibition. Its conversations are never stored, so
  // there is no history to restore and nothing to reset on the server.
  final String? exhibition;
  final List<ChatTurn> messages = [];
  // One reader for the whole visit so the device-voice switch-over sticks.
  final ReadAloud reader;
  // easy / standard / deep, chosen with the tabs above the chat.
  String style = 'standard';
  void setStyle(String value) {
    if (style == value) return;
    style = value;
    notifyListeners();
  }

  String? error, historyError, failedQuestion;
  bool busy = false, loading = false, resetting = false, _disposed = false;
  // The collection offer appears at most once per conversation, so ignoring
  // it never brings it back on the next answer.
  bool offered = false;
  int _revision = 0;
  // Read this answer's sentences as they arrive; cleared by a manual play/stop.
  bool _speakAnswer = false;
  // The streaming answer is being read aloud, so it shows a stop button.
  bool get speakingAnswer => busy && _speakAnswer;
  String identity = '';
  bool get canSend => !busy && !loading && !resetting && historyError == null;
  bool _current(int revision) => !_disposed && revision == _revision;

  void _identityChanged() {
    final next = '${state.config.demo}/${state.userKey}/${state.authenticated}';
    if (identity == next) return;
    identity = next;
    ++_revision;
    reader.stop();
    messages.clear();
    error = historyError = failedQuestion = null;
    busy = resetting = loading = offered = false;
    notifyListeners();
    unawaited(restore());
  }

  Future<void> restore() async {
    if (exhibition != null ||
        state.config.demo ||
        !state.authenticated ||
        busy ||
        resetting ||
        loading) {
      return;
    }
    final revision = ++_revision;
    loading = true;
    historyError = null;
    notifyListeners();
    try {
      final saved = await state.api.chatMessages(art.id);
      if (!_current(revision)) return;
      messages
        ..clear()
        ..addAll(saved);
    } catch (e) {
      if (_current(revision)) historyError = ArtlogState.message(e);
    } finally {
      if (_current(revision)) {
        loading = false;
        notifyListeners();
      }
    }
  }

  Future<void> ask(String raw) async {
    final question = raw.trim();
    if (question.isEmpty || !canSend) return;
    if (question.runes.length > 500) {
      error = tr.aApiQuestionTooLong;
      notifyListeners();
      return;
    }
    final revision = _revision;
    reader.stop();
    _speakAnswer = state.autoplayAnswers == true;
    // Still inside the sending tap: a remembered choice needs this audio
    // element unlocked too, or the browser blocks the untapped playback.
    if (_speakAnswer) reader.speaker.unlock();
    // An unanswered failed question must not become successful conversation
    // context or be duplicated when it is retried.
    if (failedQuestion != null &&
        messages.isNotEmpty &&
        messages.last.role == 'user' &&
        messages.last.content == failedQuestion) {
      messages.removeLast();
    }
    final history = List<ChatTurn>.from(messages);
    messages.add(ChatTurn('user', question));
    var hasPendingAnswer = false;
    var lastParagraph = 1;
    busy = true;
    error = failedQuestion = null;
    notifyListeners();

    Future<void> reveal(SpokenSentence sentence) async {
      if (!_current(revision)) return;
      // The final answer is the verified sentences: a space within a
      // paragraph, a blank line where the paragraph number changes.
      final current = hasPendingAnswer ? messages.removeLast().content : '';
      final gap = sentence.paragraph == lastParagraph ? ' ' : '\n\n';
      lastParagraph = sentence.paragraph;
      messages.add(
        ChatTurn(
          'assistant',
          current.isEmpty ? sentence.text : '$current$gap${sentence.text}',
        ),
      );
      hasPendingAnswer = true;
      if (_speakAnswer) reader.enqueue(sentence);
      notifyListeners();
    }

    try {
      final reply = state.config.demo && exhibition == null
          ? await state.ask(art, question, history, style: style)
          : await state.api.chatStream(
              art.id,
              question,
              history,
              style: style,
              exhibition: exhibition,
              onSentence: reveal,
            );
      if (!_current(revision)) return;
      if (hasPendingAnswer) messages.removeLast();
      final offer = offered ? null : reply.suggestion;
      if (offer != null) offered = true;
      final turn = ChatTurn(
        'assistant',
        reply.answer,
        sources: reply.sources,
        refused: reply.refused,
        suggestion: offer,
        speech: reply.speech,
      );
      messages.add(turn);
      if (_speakAnswer) {
        // Nothing streamed (preview answers): read the whole answer now.
        if (!hasPendingAnswer) {
          unawaited(reader.playTurn(turn));
        } else if (reader.active) {
          // The streamed sentences are still being read; show ■ on this turn.
          reader.playing = turn;
        }
      }
    } catch (e) {
      if (_current(revision)) {
        if (hasPendingAnswer) messages.removeLast();
        // Do not keep reading sentences that are no longer on screen.
        if (_speakAnswer) reader.stop();
        error = ArtlogState.message(e);
        failedQuestion = question;
      }
    } finally {
      if (_current(revision)) {
        busy = false;
        notifyListeners();
      }
    }
  }

  /// Read [turn] from the start, replacing whatever is being read.
  /// Call inside the tap: the unlock lets the browser start the audio.
  void play(ChatTurn turn) {
    reader.speaker.unlock();
    _endAnswerReading();
    unawaited(reader.playTurn(turn));
  }

  void stopReading() {
    _endAnswerReading();
    reader.stop();
  }

  // Notify only when the streaming answer's ■ goes away: every notify also
  // scrolls the chat to the bottom.
  void _endAnswerReading() {
    final shown = speakingAnswer;
    _speakAnswer = false;
    if (shown) notifyListeners();
  }

  /// Hide the offer under an answer (after it was accepted or declined).
  void closeSuggestion(ChatTurn turn) {
    final i = messages.indexOf(turn);
    if (i < 0) return;
    messages[i] = ChatTurn(
      turn.role,
      turn.content,
      sources: turn.sources,
      refused: turn.refused,
      speech: turn.speech,
    );
    if (identical(reader.playing, turn)) reader.playing = messages[i];
    notifyListeners();
  }

  Future<void> retry() async {
    final question = failedQuestion;
    if (question != null) await ask(question);
  }

  Future<void> reset() async {
    if (!canSend) return;
    final revision = _revision;
    resetting = true;
    stopReading();
    notifyListeners();
    try {
      if (exhibition == null && !state.config.demo && state.authenticated) {
        await state.api.resetChat(art.id);
      }
      if (!_current(revision)) return;
      messages.clear();
      // A reset starts a new conversation, which may offer once again.
      offered = false;
      error = historyError = failedQuestion = null;
    } finally {
      if (_current(revision)) {
        resetting = false;
        notifyListeners();
      }
    }
  }

  @override
  void notifyListeners() {
    if (!_disposed) super.notifyListeners();
  }

  @override
  void dispose() {
    _disposed = true;
    ++_revision;
    state.removeListener(_identityChanged);
    reader
      ..stop()
      ..dispose();
    super.dispose();
  }
}
