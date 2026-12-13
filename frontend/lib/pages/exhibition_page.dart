import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart' show DateFormat;
import '../api/artlog_api.dart';
import '../exhibition.dart';
import '../exhibition_access.dart';
import '../l10n/strings.dart';
import '../models.dart';
import '../ui/design.dart';
import '../ui/exhibition_reviews.dart';

// 2026.03.05 in Korean, Mar 5, 2026 in English.
String _day(String isoDate) {
  final d = isEnglish ? DateTime.tryParse(isoDate) : null;
  return d == null
      ? isoDate.replaceAll('-', '.')
      : DateFormat.yMMMd('en_US').format(d);
}

String exhibitionPeriod(String start, String end) =>
    tr.dExhibitionPeriod(_day(start), _day(end));

String exhibitionPath(String slug) =>
    '/exhibition/${Uri.encodeComponent(slug)}';
String exhibitionArtworkPath(String slug, String id) =>
    '${exhibitionPath(slug)}/artwork/${Uri.encodeComponent(id)}';

/// Guide for one partner exhibition, the landing page of the venue QR code.
/// Away from the venue it introduces the exhibition with a few promo works.
/// The whole guide opens once the server confirms the visitor's location;
/// the QR code only brings people here and unlocks nothing by itself.
/// Outside the exhibition period the API answers 404; if the main DB still
/// keeps an exhibition that has ended, the page shows it with its reviews.
class ExhibitionPage extends StatefulWidget {
  const ExhibitionPage({super.key, required this.slug, this.reviewCode});
  final String slug;

  /// From a private reviewer link (?review=...). Null for everyone else.
  final String? reviewCode;
  @override
  State<ExhibitionPage> createState() => _ExhibitionPageState();
}

class _ExhibitionPageState extends State<ExhibitionPage> {
  // Exactly one is set: the open exhibition, or the record of an ended one.
  Future<(Exhibition?, ExhibitionRecord?)>? request;
  bool checking = false;
  String? notice;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    request ??= _load();
  }

  Future<(Exhibition?, ExhibitionRecord?)> _load() async {
    final hadPass = ExhibitionAccess.passFor(widget.slug) != null;
    final api = ArtlogScope.of(context).api;
    final code = widget.reviewCode;
    final hasCode = code != null && code.isNotEmpty;
    Future<void> enterWithCode() async {
      try {
        ExhibitionAccess.save(
          widget.slug,
          await api.reviewEnterExhibition(widget.slug, code!),
        );
      } on ApiException catch (_) {
        // A wrong code leaves the page locked like any visitor's.
      }
    }

    if (!hadPass && hasCode) await enterWithCode();
    Exhibition e;
    try {
      e = await api.exhibition(widget.slug);
    } on ApiException catch (error) {
      if (error.status != 404) rethrow;
      // A 404 here too keeps the plain "not open" message.
      final record = await api.exhibitionRecord(widget.slug);
      // Registered but not started (or not loaded yet) is not "ended".
      if (record.endDate.compareTo(seoulDate()) >= 0) rethrow;
      return (null, record);
    }
    // A stored pass the server no longer accepts (it expires): a reviewer's
    // link still holds the code, so trade it for a fresh pass once.
    if (hadPass && !e.unlocked && hasCode) {
      ExhibitionAccess.clear(widget.slug);
      await enterWithCode();
      e = await api.exhibition(widget.slug);
    }
    if (hadPass && !e.unlocked) {
      ExhibitionAccess.clear(widget.slug);
      if (mounted) setState(() => notice = tr.dExhibitionRecheck);
    }
    return (e, null);
  }

  // The browser asks for the location permission only when this runs, so it
  // is wired to the button and never to opening the page.
  Future<void> _unlock() async {
    if (checking) return;
    setState(() {
      checking = true;
      notice = null;
    });
    final state = ArtlogScope.of(context);
    final api = state.api;
    String? failed;
    try {
      final at = await currentPosition();
      try {
        // Entering records the visit, so it needs at least a guest account.
        await state.ensureVisitor();
      } catch (_) {
        failed = tr.dExhibitionLocationUnavailable;
      }
      if (failed != null) {
        if (mounted) {
          setState(() {
            checking = false;
            notice = failed;
          });
        }
        return;
      }
      final pass = await api.enterExhibition(
        widget.slug,
        lat: at.lat,
        lng: at.lng,
        accuracy: at.accuracy,
      );
      ExhibitionAccess.save(widget.slug, pass);
    } on LocationFailure catch (failure) {
      failed = switch (failure) {
        LocationFailure.denied => tr.dExhibitionLocationDenied,
        LocationFailure.unsupported => tr.dExhibitionLocationUnsupported,
        _ => tr.dExhibitionLocationFailed,
      };
    } on ApiException catch (e) {
      failed = e.status == 403 ? tr.dExhibitionVenueOnly : e.message;
    }
    if (!mounted) return;
    setState(() {
      checking = false;
      notice = failed;
      if (failed == null) request = _load();
    });
  }

  @override
  Widget build(BuildContext context) => PageWidth(
    vertical: 40,
    child: FutureBuilder<(Exhibition?, ExhibitionRecord?)>(
      future: request,
      builder: (context, snap) {
        if (snap.hasError) {
          final error = snap.error;
          final closed = error is ApiException && error.status == 404;
          return EmptyView(
            closed ? tr.dExhibitionClosed : tr.dExhibitionLoadFailed,
            description: closed ? tr.dExhibitionClosedDetail : '$error',
            action: ArtButton(
              tr.dExhibitionExplore,
              outline: true,
              onTap: () => context.go('/gallery'),
            ),
          );
        }
        final data = snap.data;
        if (data == null || snap.connectionState != ConnectionState.done) {
          return const Padding(
            padding: EdgeInsets.symmetric(vertical: 80),
            child: Center(child: CircularProgressIndicator()),
          );
        }
        final (open, ended) = data;
        if (open == null) return _EndedExhibition(ended!);
        final e = open;
        return Column(
          key: const ValueKey('exhibition-content'),
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            PageHeader(
              eyebrow: e.isSample
                  ? tr.dExhibitionSampleEyebrow
                  : 'EXHIBITION GUIDE',
              title: e.title,
              subtitle: [
                if (e.venue.isNotEmpty) e.venue,
                exhibitionPeriod(e.startDate, e.endDate),
              ].join(' · '),
            ),
            const SizedBox(height: 24),
            if (e.summary.isNotEmpty)
              Text(keepWords(e.summary), style: sans(14, color: muted, height: 1.8)),
            if (e.officialUrl.isNotEmpty)
              Align(
                alignment: Alignment.centerLeft,
                child: TextButton(
                  key: const ValueKey('exhibition-official'),
                  onPressed: () => openSource(context, e.officialUrl),
                  child: Text(tr.dExhibitionOfficial, style: sans(13)),
                ),
              ),
            const SizedBox(height: 16),
            if (!e.unlocked) ...[
              _Gate(checking: checking, notice: notice, onUnlock: _unlock),
              const SizedBox(height: 28),
            ],
            if (e.artworks.isNotEmpty) ...[
              Text(
                e.unlocked
                    ? tr.dExhibitionWorksInOrder(e.artworks.length)
                    : tr.dExhibitionPreviewWorks(e.artworks.length),
                style: sans(12, color: muted),
              ),
              const SizedBox(height: 8),
              for (final (i, item) in e.artworks.indexed)
                _GuideRow(slug: e.slug, index: i + 1, item: item),
            ],
            const SizedBox(height: 56),
            // Re-created on unlock: the visit just recorded may allow writing.
            ExhibitionReviews(e.slug, key: ValueKey('reviews-${e.unlocked}')),
            const SizedBox(height: 28),
            Align(
              alignment: Alignment.centerLeft,
              child: TextButton(
                key: const ValueKey('exhibition-to-gallery'),
                onPressed: () => context.go('/gallery'),
                child: Text(tr.dExhibitionExplore, style: sans(13)),
              ),
            ),
          ],
        );
      },
    ),
  );
}

/// What stays after the exhibition DB is gone: the basic record and reviews.
class _EndedExhibition extends StatelessWidget {
  const _EndedExhibition(this.record);
  final ExhibitionRecord record;
  @override
  Widget build(BuildContext context) => Column(
    key: const ValueKey('exhibition-ended'),
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      PageHeader(
        eyebrow: tr.dExhibitionEndedEyebrow,
        title: record.title,
        subtitle: [
          if (record.organizer.isNotEmpty) record.organizer,
          if (record.venueName.isNotEmpty) record.venueName,
          exhibitionPeriod(record.startDate, record.endDate),
        ].join(' · '),
      ),
      const SizedBox(height: 24),
      Text(
        tr.dExhibitionEndedBody,
        style: sans(14, color: muted, height: 1.8),
      ),
      const SizedBox(height: 56),
      ExhibitionReviews(record.slug, ended: true),
      const SizedBox(height: 28),
      Align(
        alignment: Alignment.centerLeft,
        child: TextButton(
          onPressed: () => context.go('/gallery'),
          child: Text(tr.dExhibitionExplore, style: sans(13)),
        ),
      ),
    ],
  );
}

/// The locked state: what opens at the venue and the one button that asks
/// for the visitor's location.
class _Gate extends StatelessWidget {
  const _Gate({
    required this.checking,
    required this.notice,
    required this.onUnlock,
  });
  final bool checking;
  final String? notice;
  final VoidCallback onUnlock;
  @override
  Widget build(BuildContext context) => Container(
    key: const ValueKey('exhibition-gate'),
    padding: const EdgeInsets.all(20),
    decoration: BoxDecoration(border: Border.all(color: museumLine)),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(tr.dExhibitionGateTitle, style: serif(17, height: 1.5)),
        const SizedBox(height: 8),
        Text(
          tr.dExhibitionGatePrivacy,
          style: sans(13, color: muted, height: 1.7),
        ),
        const SizedBox(height: 16),
        ArtButton(
          key: const ValueKey('exhibition-unlock'),
          checking ? tr.dExhibitionChecking : tr.dExhibitionUnlock,
          onTap: checking ? null : onUnlock,
        ),
        if (notice != null) ...[
          const SizedBox(height: 14),
          Semantics(
            liveRegion: true,
            child: Text(
              notice!,
              key: const ValueKey('exhibition-notice'),
              style: sans(13, height: 1.7),
            ),
          ),
        ],
      ],
    ),
  );
}

class _GuideRow extends StatelessWidget {
  const _GuideRow({
    required this.slug,
    required this.index,
    required this.item,
  });
  final String slug;
  final int index;
  final ExhibitionArtwork item;

  String get _rotation {
    final from = _day(item.showFrom), until = _day(item.showUntil);
    if (from.isEmpty) return tr.dExhibitionShownUntil(until);
    if (until.isEmpty) return tr.dExhibitionShownFrom(from);
    return tr.dExhibitionShownBetween(from, until);
  }

  @override
  Widget build(BuildContext context) {
    final Artwork a = item.art;
    return Semantics(
      button: true,
      label: tr.dExhibitionWorkSemantics(index, a.title),
      child: InkWell(
        key: ValueKey('exhibition-work-${a.slug}'),
        onTap: () => context.go(exhibitionArtworkPath(slug, a.id)),
        child: Opacity(
          opacity: item.onView ? 1 : 0.55,
          child: Container(
            padding: const EdgeInsets.symmetric(vertical: 14),
            decoration: const BoxDecoration(
              border: Border(bottom: BorderSide(color: line)),
            ),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                SizedBox(
                  width: 34,
                  child: Text(
                    index.toString().padLeft(2, '0'),
                    style: english(15, color: muted),
                  ),
                ),
                ArtImage(a.image, width: 72, height: 72, label: a.title),
                const SizedBox(width: 16),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(keepWords(a.title), style: serif(17, height: 1.4)),
                      if (a.year.isNotEmpty) ...[
                        const SizedBox(height: 4),
                        Text(a.year, style: sans(12, color: muted)),
                      ],
                      if (!item.onView) ...[
                        const SizedBox(height: 6),
                        Text(_rotation, style: sans(12, color: muted)),
                      ],
                    ],
                  ),
                ),
                const Padding(
                  padding: EdgeInsets.only(left: 8, top: 4),
                  child: Icon(Icons.chevron_right, size: 20, color: muted),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// Artworks held by one museum. Only works with commentary here are listed,
/// so the page says it is not the museum's whole collection.
class MuseumPage extends StatefulWidget {
  const MuseumPage({super.key, required this.name});
  final String name;
  @override
  State<MuseumPage> createState() => _MuseumPageState();
}

class _MuseumPageState extends State<MuseumPage> {
  Future<List<Artwork>>? request;
  String nameOriginal = '';
  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (request != null) return;
    final api = ArtlogScope.of(context).api;
    request = api.artworks(collection: widget.name);
    api.museums().then((all) {
      final match = all.where((m) => m.name == widget.name).firstOrNull;
      if (mounted && match != null) {
        setState(() => nameOriginal = match.nameOriginal);
      }
    }, onError: (_) {});
  }

  @override
  Widget build(BuildContext context) => PageWidth(
    vertical: 40,
    child: FutureBuilder<List<Artwork>>(
      future: request,
      builder: (context, snap) {
        final works = snap.data;
        // The route keeps the Korean name; English shows the original one.
        final useOriginal = isEnglish && nameOriginal.isNotEmpty;
        return Column(
          key: const ValueKey('museum-content'),
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            PageHeader(
              eyebrow: useOriginal || nameOriginal.isEmpty
                  ? 'MUSEUM'
                  : nameOriginal,
              title: useOriginal ? nameOriginal : widget.name,
              subtitle: works == null ? null : tr.dMuseumCount(works.length),
            ),
            const SizedBox(height: 24),
            if (snap.hasError)
              EmptyView(tr.dArtworkLoadFailed, description: '${snap.error}')
            else if (works == null)
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 80),
                child: Center(child: CircularProgressIndicator()),
              )
            else if (works.isEmpty)
              EmptyView(tr.dMuseumEmpty)
            else
              ArtworkGrid(works),
          ],
        );
      },
    ),
  );
}
