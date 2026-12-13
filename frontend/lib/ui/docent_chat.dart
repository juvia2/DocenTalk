import 'package:flutter/material.dart';
import '../models.dart';
import '../read_aloud.dart';
import '../docent_conversation.dart';
import '../l10n/strings.dart';
import '../state.dart';
import 'collection_workspace.dart' show CollectionCover, editCollection;
import 'design.dart';

class DocentChat extends StatefulWidget {
  const DocentChat(this.art, {super.key, this.exhibition});
  final Artwork art;
  // Slug of a partner exhibition; see DocentConversation.exhibition.
  final String? exhibition;
  @override
  State<DocentChat> createState() => _DocentChatState();
}

class _DocentChatState extends State<DocentChat> {
  final input = TextEditingController(), scroll = ScrollController();
  DocentConversation? conversation;
  String identity = '';
  // Message rows that have already played their entrance.
  final entered = <int>{};
  List<ChatTurn> get messages => conversation!.messages;
  bool streaming(int i) => conversation!.busy && i == messages.length - 1;
  bool get busy => !conversation!.canSend;
  String? get error => conversation!.error;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    conversation ??= DocentConversation(
      ArtlogScope.of(context),
      widget.art,
      exhibition: widget.exhibition,
    )..addListener(_changed);
    identity = conversation!.identity;
  }

  void _changed() {
    if (!mounted) return;
    if (identity != conversation!.identity) {
      identity = conversation!.identity;
      input.clear();
    }
    entered.removeWhere((i) => i >= messages.length);
    setState(() {});
    bottom();
  }

  Future<void> ask(String raw) async {
    if (raw.trim().isEmpty || busy) return;
    if (raw.trim().runes.length <= 500) input.clear();
    await conversation!.ask(raw);
  }

  Future<void> reset() async {
    final confirmedIdentity = conversation!.identity;
    final approved = await showDialog<bool>(
      context: context,
      builder: (c) => SurfaceDialog(
        title: Text(tr.dChatResetTitle),
        content: Text(tr.dChatResetBody),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(c, false),
            child: Text(tr.dCommonCancel),
          ),
          TextButton(
            onPressed: () => Navigator.pop(c, true),
            child: Text(tr.dChatReset),
          ),
        ],
      ),
    );
    if (approved != true ||
        !mounted ||
        conversation!.identity != confirmedIdentity) {
      return;
    }
    try {
      await conversation!.reset();
      if (conversation!.identity == confirmedIdentity) input.clear();
    } catch (e) {
      if (mounted && conversation!.identity == confirmedIdentity) {
        showError(context, e);
      }
    }
  }

  // Called inside the tap so the browser allows the later, untapped playback.
  void setAutoplay(bool on) {
    if (on) {
      conversation!.reader.speaker.unlock();
    } else {
      conversation!.stopReading();
    }
    ArtlogScope.of(context).setAutoplayAnswers(on);
  }

  void bottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (scroll.hasClients) {
        scroll.animateTo(
          scroll.position.maxScrollExtent,
          duration: const Duration(milliseconds: 250),
          curve: Curves.easeOut,
        );
      }
    });
  }

  @override
  void dispose() {
    conversation?.dispose();
    input.dispose();
    scroll.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final s = ArtlogScope.of(context);
    return SizedBox(
      height:
          (MediaQuery.sizeOf(context).height -
                  (MediaQuery.sizeOf(context).width < 850 ? 120 : 150))
              .clamp(560.0, 920.0),
      child: SurfacePanel(
        child: Column(
          children: [
            Padding(
              padding: const EdgeInsets.all(22),
              child: Row(
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Eyebrow('AI DOCENT'),
                        const SizedBox(height: 6),
                        Text(tr.dChatTitle, style: serif(20, height: 1.3)),
                        const SizedBox(height: 4),
                        Text(tr.dChatSubtitle, style: sans(11, color: muted)),
                      ],
                    ),
                  ),
                  if (s.config.demo)
                    Text(tr.dChatPreview, style: sans(11, color: muted)),
                  IconButton(
                    tooltip: tr.dChatReset,
                    onPressed: busy || messages.isEmpty ? null : reset,
                    icon: const Icon(Icons.restart_alt, size: 19),
                  ),
                ],
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(22, 0, 22, 4),
              // Listening controls get their own line so the style tabs keep
              // readable text on narrow phones.
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  _StyleTabs(
                    value: conversation!.style,
                    onChanged: busy ? null : conversation!.setStyle,
                  ),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.end,
                    children: [
                      MergeSemantics(
                        child: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Text(
                              tr.dChatAutoplay,
                              style: sans(11, color: muted),
                            ),
                            Switch(
                              key: const ValueKey('docent-autoplay'),
                              value: s.autoplayAnswers == true,
                              onChanged: setAutoplay,
                            ),
                          ],
                        ),
                      ),
                      PopupMenuButton<String>(
                        key: const ValueKey('docent-voice'),
                        tooltip: tr.dChatVoiceChoose,
                        initialValue: s.readVoice,
                        onSelected: (voice) {
                          s.setReadVoice(voice);
                          conversation!.reader.refetchPending();
                        },
                        itemBuilder: (_) => [
                          PopupMenuItem(
                            value: 'female',
                            child: Text(tr.dChatVoiceFemale),
                          ),
                          PopupMenuItem(
                            value: 'male',
                            child: Text(tr.dChatVoiceMale),
                          ),
                        ],
                        child: ConstrainedBox(
                          // Keeps the touch target at the 48dp minimum.
                          constraints: const BoxConstraints(minHeight: 48),
                          child: Center(
                            widthFactor: 1,
                            child: Text(switch (s.readVoice) {
                              'female' => tr.dChatVoiceFemale,
                              'male' => tr.dChatVoiceMale,
                              _ => tr.dChatVoice,
                            }, style: sans(11, color: muted)),
                          ),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            if (s.authenticated && !s.config.demo)
              Padding(
                padding: const EdgeInsets.fromLTRB(22, 4, 22, 8),
                child: Text(tr.dChatOfferNotice, style: sans(11, color: muted)),
              ),
            Expanded(
              child: ListView(
                controller: scroll,
                padding: const EdgeInsets.all(24),
                children: [
                  if (messages.isEmpty) ...[
                    Text(tr.dChatEmptyTitle, style: serif(22)),
                    const SizedBox(height: 8),
                    Text(tr.dChatEmptyBody, style: sans(13, color: muted)),
                    const SizedBox(height: 20),
                  ],
                  if (conversation!.loading) ...[
                    Row(
                      children: [
                        const TypingDots(color: muted),
                        const SizedBox(width: 6),
                        Flexible(
                          child: Text(
                            tr.dChatLoadingHistory,
                            style: sans(11, color: muted),
                          ),
                        ),
                      ],
                    ),
                  ],
                  if (conversation!.historyError != null)
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          tr.dChatHistoryError(conversation!.historyError!),
                          style: sans(12),
                        ),
                        TextButton(
                          onPressed: conversation!.restore,
                          child: Text(tr.dChatReloadHistory),
                        ),
                      ],
                    ),
                  for (final (i, m) in messages.indexed)
                    Entrance(
                      key: ValueKey('message-$i'),
                      // Rows rebuilt after scrolling away do not replay.
                      animate: entered.add(i),
                      rise: 12,
                      duration: const Duration(milliseconds: 520),
                      child: Padding(
                        padding: EdgeInsets.only(
                          bottom: m.role == 'user' ? 14 : 22,
                        ),
                        child: Column(
                          crossAxisAlignment: m.role == 'user'
                              ? CrossAxisAlignment.end
                              : CrossAxisAlignment.start,
                          children: [
                            if (m.role != 'user') ...[
                              Row(
                                children: [
                                  Text(
                                    tr.dChatDocent,
                                    style: sans(11, color: green),
                                  ),
                                  // The answer still streaming offers only ■,
                                  // and only while it is being read aloud.
                                  if (!streaming(i) ||
                                      conversation!.speakingAnswer)
                                    _PlayButton(
                                      reader: conversation!.reader,
                                      turn: m,
                                      streaming: streaming(i),
                                      onPlay: () => conversation!.play(m),
                                      onStop: conversation!.stopReading,
                                    ),
                                ],
                              ),
                              const SizedBox(height: 4),
                            ],
                            m.role == 'user'
                                ? ConstrainedBox(
                                    constraints: const BoxConstraints(
                                      maxWidth: 420,
                                    ),
                                    child: Container(
                                      key: const ValueKey('user-bubble'),
                                      padding: const EdgeInsets.symmetric(
                                        horizontal: 14,
                                        vertical: 8,
                                      ),
                                      decoration: const BoxDecoration(
                                        color: ink,
                                        borderRadius: BorderRadius.all(
                                          Radius.circular(4),
                                        ),
                                      ),
                                      child: Text(
                                        keepWords(m.content),
                                        style: sans(
                                          13,
                                          color: onInk,
                                          height: 1.5,
                                        ),
                                      ),
                                    ),
                                  )
                                : Container(
                                    padding: const EdgeInsets.only(left: 14),
                                    decoration: const BoxDecoration(
                                      border: Border(
                                        left: BorderSide(color: green),
                                      ),
                                    ),
                                    child: _answerText(m),
                                  ),
                            if (m.suggestion case final offer?) ...[
                              const SizedBox(height: 10),
                              _CollectOffer(
                                offer: offer,
                                onClose: () => conversation!.closeSuggestion(m),
                              ),
                            ],
                            if (m.sources.isNotEmpty) ...[
                              const SizedBox(height: 9),
                              Wrap(
                                spacing: 7,
                                runSpacing: 7,
                                children: [
                                  for (var i = 0; i < m.sources.length; i++)
                                    SourceChip(
                                      avatar: const Icon(
                                        Icons.article_outlined,
                                        size: 13,
                                      ),
                                      label: Text(
                                        '${i + 1} · ${m.sources[i].name.isEmpty ? m.sources[i].title : m.sources[i].name}',
                                        style: sans(11, color: muted),
                                      ),
                                      onPressed: () =>
                                          _showSources(context, m.sources),
                                    ),
                                ],
                              ),
                            ],
                          ],
                        ),
                      ),
                    ),
                  if (conversation!.busy || conversation!.resetting)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 18),
                      child: Row(
                        children: [
                          const TypingDots(color: green),
                          const SizedBox(width: 6),
                          Flexible(
                            child: Text(
                              conversation!.resetting
                                  ? tr.dChatResetting
                                  : tr.dChatAnswering,
                              style: sans(12, color: muted),
                            ),
                          ),
                        ],
                      ),
                    ),
                  if (error != null)
                    Container(
                      padding: const EdgeInsets.all(12),
                      decoration: const BoxDecoration(
                        color: soft,
                        border: Border(left: BorderSide(color: warn)),
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(error!, style: sans(12)),
                          if (conversation!.failedQuestion != null)
                            TextButton(
                              onPressed: busy ? null : conversation!.retry,
                              child: Text(tr.dChatRetryAnswer),
                            ),
                        ],
                      ),
                    ),
                ],
              ),
            ),
            Container(
              padding: const EdgeInsets.all(17),
              decoration: const BoxDecoration(
                border: Border(top: BorderSide(color: line)),
              ),
              child: Column(
                children: [
                  if (s.autoplayAnswers == null &&
                      messages.isEmpty &&
                      !conversation!.loading) ...[
                    _ListenChoice(
                      onChoose: (voice) {
                        if (voice != null) s.setReadVoice(voice);
                        setAutoplay(voice != null);
                      },
                    ),
                    const SizedBox(height: 12),
                  ],
                  Wrap(
                    spacing: 7,
                    runSpacing: 6,
                    children: [
                      for (final q in [
                        tr.dChatQuestionWhere,
                        tr.dChatQuestionWhen,
                        tr.dChatQuestionArtist,
                      ])
                        SourceChip(
                          label: Text(q, style: sans(11, color: muted)),
                          onPressed: busy ? null : () => ask(q),
                        ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  Row(
                    children: [
                      Expanded(
                        child: TextField(
                          controller: input,
                          enabled: !busy,
                          maxLength: 500,
                          maxLines: 2,
                          minLines: 1,
                          style: sans(12),
                          textInputAction: TextInputAction.send,
                          onSubmitted: ask,
                          decoration: InputDecoration(
                            hintText: tr.dChatInputHint,
                            hintStyle: sans(11, color: muted),
                            counterText: '',
                          ),
                        ),
                      ),
                      const SizedBox(width: 7),
                      IconButton.filled(
                        tooltip: tr.dChatSend,
                        style: editorialButtonStyle(dark: true),
                        onPressed: busy ? null : () => ask(input.text),
                        icon: const Icon(Icons.arrow_upward, size: 20),
                      ),
                    ],
                  ),
                  ListenableBuilder(
                    listenable: conversation!.reader,
                    builder: (context, _) => conversation!.reader.deviceVoice
                        ? Padding(
                            padding: const EdgeInsets.only(top: 9),
                            child: Text(
                              tr.dChatDeviceVoice,
                              style: sans(10, color: muted),
                              textAlign: TextAlign.center,
                            ),
                          )
                        : const SizedBox.shrink(),
                  ),
                  if (s.config.demo) ...[
                    const SizedBox(height: 9),
                    Text(
                      tr.dChatDemoNote,
                      style: sans(9, color: muted),
                      textAlign: TextAlign.center,
                    ),
                  ],
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  void _showSources(BuildContext context, List<Source> sources) => showDialog(
    context: context,
    builder: (c) => SurfaceDialog(
      title: Text(tr.dChatSourcesTitle, style: serif(22)),
      content: SizedBox(
        width: 450,
        child: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              for (final source in sources)
                Padding(
                  padding: const EdgeInsets.only(bottom: 22),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        source.title,
                        style: sans(14, weight: FontWeight.w600),
                      ),
                      Text(
                        '${source.name.isEmpty ? tr.dChatSourcePending : source.name} · ${source.typeLabel}',
                        style: sans(11, color: muted),
                      ),
                      if (source.license.isNotEmpty)
                        Text(
                          tr.dChatSourceLicense(source.license),
                          style: sans(11, color: muted),
                        ),
                      if (source.url.isNotEmpty)
                        TextButton.icon(
                          onPressed: () => openSource(context, source.url),
                          icon: const Icon(Icons.open_in_new, size: 14),
                          label: Text(tr.dChatSourceOpen),
                        ),
                      if (source.basisSources.isNotEmpty) ...[
                        const SizedBox(height: 8),
                        Text(
                          tr.dChatBasisHeading,
                          style: sans(11, weight: FontWeight.w600),
                        ),
                        for (final basis in source.basisSources)
                          basis.url.isNotEmpty
                              ? TextButton.icon(
                                  onPressed: () =>
                                      openSource(context, basis.url),
                                  icon: const Icon(Icons.open_in_new, size: 13),
                                  label: Text(
                                    basis.name.isEmpty
                                        ? tr.dChatBasisFallback
                                        : basis.name,
                                  ),
                                )
                              : Padding(
                                  padding: const EdgeInsets.only(top: 4),
                                  child: Text(
                                    basis.name,
                                    style: sans(11, color: muted),
                                  ),
                                ),
                      ],
                    ],
                  ),
                ),
            ],
          ),
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(c),
          child: Text(tr.dCommonClose),
        ),
      ],
    ),
  );
}

/// Wording and explanation depth for the next answers. Old answers stay as written.
class _StyleTabs extends StatelessWidget {
  const _StyleTabs({required this.value, required this.onChanged});
  final String value;
  final ValueChanged<String>? onChanged;
  static List<(String, String, String)> get styles => [
    ('easy', 'Easy', tr.dChatStyleEasy),
    ('standard', 'Standard', tr.dChatStyleStandard),
    ('deep', 'Deep', tr.dChatStyleDeep),
  ];

  @override
  Widget build(BuildContext context) => Align(
    alignment: Alignment.centerLeft,
    child: FittedBox(
      fit: BoxFit.scaleDown,
      alignment: Alignment.centerLeft,
      child: Container(
        key: const ValueKey('docent-style-tabs'),
        padding: const EdgeInsets.all(2),
        decoration: BoxDecoration(
          border: Border.all(color: line),
          borderRadius: BorderRadius.circular(4),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            for (final s in styles)
              Tooltip(
                message: s.$3,
                child: Semantics(
                  selected: value == s.$1,
                  button: true,
                  label: tr.dChatStyleSemantics(s.$2, s.$3),
                  child: TextButton(
                    key: ValueKey('docent-style-${s.$1}'),
                    onPressed: onChanged == null
                        ? null
                        : () => onChanged!(s.$1),
                    style: editorialButtonStyle(
                      dark: value == s.$1,
                      quiet: value != s.$1,
                      radius: 2,
                      minimumSize: const Size(0, 30),
                      padding: const EdgeInsets.symmetric(
                        horizontal: 14,
                        vertical: 6,
                      ),
                    ),
                    child: Text(
                      s.$2,
                      style: sans(
                        12,
                        height: 1.2,
                        color: value == s.$1 ? onInk : muted,
                        weight: value == s.$1
                            ? FontWeight.w600
                            : FontWeight.w400,
                      ),
                    ),
                  ),
                ),
              ),
          ],
        ),
      ),
    ),
  );
}

/// ▶ reads the answer from the start; ■ while this answer is being read.
class _PlayButton extends StatelessWidget {
  const _PlayButton({
    required this.reader,
    required this.turn,
    required this.onPlay,
    required this.onStop,
    this.streaming = false,
  });
  final ReadAloud reader;
  final ChatTurn turn;
  final bool streaming;
  final VoidCallback onPlay, onStop;

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: reader,
    builder: (context, _) {
      final playing = streaming || identical(reader.playing, turn);
      return IconButton(
        tooltip: playing ? tr.dChatStopAnswer : tr.dChatPlayAnswer,
        onPressed: playing ? onStop : onPlay,
        constraints: const BoxConstraints(minWidth: 44, minHeight: 44),
        color: green,
        icon: Icon(
          playing ? Icons.stop_rounded : Icons.play_arrow_rounded,
          size: 20,
        ),
      );
    },
  );
}

/// Asked once before the first question; the switch changes it later.
class _ListenChoice extends StatelessWidget {
  const _ListenChoice({required this.onChoose});
  // null = read as text, otherwise the chosen voice ('female' or 'male').
  final ValueChanged<String?> onChoose;

  @override
  Widget build(BuildContext context) => Container(
    key: const ValueKey('docent-listen-choice'),
    width: double.infinity,
    padding: const EdgeInsets.all(14),
    decoration: BoxDecoration(
      color: soft,
      borderRadius: BorderRadius.circular(4),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(tr.dChatListenQuestion, style: sans(12, weight: FontWeight.w600)),
        const SizedBox(height: 10),
        Wrap(
          spacing: 7,
          runSpacing: 6,
          children: [
            OutlinedButton(
              onPressed: () => onChoose(null),
              child: Text(tr.dChatListenText),
            ),
            // Neither voice is preselected (DECISIONS 2026-12-12).
            FilledButton(
              key: const ValueKey('docent-listen-female'),
              onPressed: () => onChoose('female'),
              child: Text(tr.dChatListenFemale),
            ),
            FilledButton(
              key: const ValueKey('docent-listen-male'),
              onPressed: () => onChoose('male'),
              child: Text(tr.dChatListenMale),
            ),
          ],
        ),
        const SizedBox(height: 8),
        Text(tr.dChatListenEarphones, style: sans(11, color: muted)),
      ],
    ),
  );
}

/// The docent's offer to collect the artwork. Saves only when a button is tapped.
class _CollectOffer extends StatefulWidget {
  const _CollectOffer({required this.offer, required this.onClose});
  final CollectionSuggestion offer;
  final VoidCallback onClose;
  @override
  State<_CollectOffer> createState() => _CollectOfferState();
}

class _CollectOfferState extends State<_CollectOffer> {
  bool busy = false;

  Future<void> run(Future<String?> Function() action) async {
    if (busy) return;
    setState(() => busy = true);
    try {
      final done = await action();
      if (!mounted || done == null) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(done)));
      widget.onClose();
    } catch (e) {
      if (mounted) showError(context, e);
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = ArtlogScope.of(context), offer = widget.offer;
    return Container(
      key: const ValueKey('docent-collect-offer'),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: soft,
        borderRadius: BorderRadius.circular(4),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Icon(Icons.bookmark_add_outlined, size: 17, color: green),
              const SizedBox(width: 8),
              Expanded(
                child: Text(offer.message, style: sans(12, height: 1.6)),
              ),
            ],
          ),
          if (offer.createsCollection && offer.artworks.isNotEmpty) ...[
            const SizedBox(height: 10),
            SizedBox(
              height: 56,
              child: Row(
                children: [
                  for (final a in offer.artworks.take(5))
                    Padding(
                      padding: const EdgeInsets.only(right: 6),
                      child: ClipRRect(
                        borderRadius: BorderRadius.circular(4),
                        child: SizedBox(
                          width: 46,
                          child: CollectionCover(a, height: 56),
                        ),
                      ),
                    ),
                ],
              ),
            ),
          ],
          const SizedBox(height: 10),
          Wrap(
            spacing: 7,
            runSpacing: 6,
            children: [
              if (offer.createsCollection)
                SourceChip(
                  label: Text(
                    tr.dChatOfferCreate('${offer.name}'),
                    style: sans(11, weight: FontWeight.w600),
                  ),
                  onPressed: busy
                      ? null
                      : () => run(() async {
                          final c = await s.saveCollection(
                            offer.name ?? '',
                            '',
                            artworkIds: offer.artworkIds,
                          );
                          return tr.dChatOfferCreated(c.name);
                        }),
                )
              else ...[
                for (final (id, name) in offer.collections)
                  SourceChip(
                    label: Text(tr.dChatOfferAddTo(name), style: sans(11)),
                    onPressed: busy
                        ? null
                        : () => run(() async {
                            await s.collect(id, offer.artworkId);
                            return tr.dChatOfferAdded(name);
                          }),
                  ),
                SourceChip(
                  avatar: const Icon(Icons.add, size: 13),
                  label: Text(tr.dChatOfferNew, style: sans(11)),
                  onPressed: busy
                      ? null
                      : () => run(() async {
                          final c = await editCollection(context, s);
                          if (c == null) return null;
                          await s.collect(c.id, offer.artworkId);
                          return tr.dChatOfferAdded(c.name);
                        }),
                ),
              ],
              SourceChip(
                label: Text(tr.dChatOfferDecline, style: sans(11, color: muted)),
                onPressed: busy ? null : widget.onClose,
              ),
            ],
          ),
        ],
      ),
    );
  }
}

/// The answer; when it has several paragraphs, each is followed by the numbers
/// of the source chips (shown under the answer) that support it.
Widget _answerText(ChatTurn m) {
  final style = sans(13, color: m.refused ? muted : ink, height: 1.9);
  final parts = m.content.split('\n\n');
  if (parts.length < 2) return Text(keepWords(m.content), style: style);
  return Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      for (var p = 0; p < parts.length; p++) ...[
        if (p > 0) const SizedBox(height: 10),
        Text(keepWords(parts[p]), style: style),
        if (sourceNumbers(m.sources, p + 1) case final numbers
            when numbers.isNotEmpty)
          Semantics(
            label: '${tr.dChatSourcesTitle} ${numbers.join(', ')}',
            excludeSemantics: true,
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Icon(Icons.article_outlined, size: 12, color: muted),
                const SizedBox(width: 4),
                Text(numbers.join(' · '), style: sans(11, color: muted)),
              ],
            ),
          ),
      ],
    ],
  );
}
