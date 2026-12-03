import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import '../api/artlog_api.dart';
import '../exhibition.dart';
import '../exhibition_access.dart';
import '../models.dart';
import '../ui/design.dart';

String _dots(String isoDate) => isoDate.replaceAll('-', '.');

String exhibitionPath(String slug) =>
    '/exhibition/${Uri.encodeComponent(slug)}';
String exhibitionArtworkPath(String slug, String id) =>
    '${exhibitionPath(slug)}/artwork/${Uri.encodeComponent(id)}';

/// Guide for one partner exhibition, the landing page of the venue QR code.
/// Away from the venue it introduces the exhibition with a few promo works.
/// The whole guide opens once the server confirms the visitor's location;
/// the QR code only brings people here and unlocks nothing by itself.
/// Outside the exhibition period the API answers 404 and the page says so.
class ExhibitionPage extends StatefulWidget {
  const ExhibitionPage({super.key, required this.slug});
  final String slug;
  @override
  State<ExhibitionPage> createState() => _ExhibitionPageState();
}

class _ExhibitionPageState extends State<ExhibitionPage> {
  Future<Exhibition>? request;
  bool checking = false;
  String? notice;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    request ??= _load();
  }

  Future<Exhibition> _load() async {
    final hadPass = ExhibitionAccess.passFor(widget.slug) != null;
    final e = await ArtlogScope.of(context).api.exhibition(widget.slug);
    // A stored pass the server no longer accepts (it lasts two hours).
    if (hadPass && !e.unlocked) {
      ExhibitionAccess.clear(widget.slug);
      if (mounted) setState(() => notice = '전시장 위치를 다시 확인해 주세요.');
    }
    return e;
  }

  // The browser asks for the location permission only when this runs, so it
  // is wired to the button and never to opening the page.
  Future<void> _unlock() async {
    if (checking) return;
    setState(() {
      checking = true;
      notice = null;
    });
    final api = ArtlogScope.of(context).api;
    String? failed;
    try {
      final at = await currentPosition();
      final pass = await api.enterExhibition(
        widget.slug,
        lat: at.lat,
        lng: at.lng,
        accuracy: at.accuracy,
      );
      ExhibitionAccess.save(widget.slug, pass);
    } on LocationFailure catch (failure) {
      failed = switch (failure) {
        LocationFailure.denied =>
          '위치 권한이 꺼져 있어요. 브라우저 설정에서 위치를 허용한 뒤 다시 눌러 주세요.',
        LocationFailure.unsupported => '이 브라우저에서는 위치를 확인할 수 없어요.',
        _ => '위치를 확인하지 못했어요. 잠시 후 다시 시도해 주세요.',
      };
    } on ApiException catch (e) {
      failed = e.status == 403 ? '전시장 안에서만 전체 가이드를 열 수 있어요.' : e.message;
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
    child: FutureBuilder<Exhibition>(
      future: request,
      builder: (context, snap) {
        if (snap.hasError) {
          final error = snap.error;
          final closed = error is ApiException && error.status == 404;
          return EmptyView(
            closed ? '지금은 전시 기간이 아니에요.' : '전시 안내를 불러오지 못했어요.',
            description: closed ? '이 안내는 전시가 열리는 동안에만 볼 수 있어요.' : '$error',
            action: ArtButton(
              '도슨톡 둘러보기',
              outline: true,
              onTap: () => context.go('/gallery'),
            ),
          );
        }
        final e = snap.data;
        if (e == null || snap.connectionState != ConnectionState.done) {
          return const Padding(
            padding: EdgeInsets.symmetric(vertical: 80),
            child: Center(child: CircularProgressIndicator()),
          );
        }
        return Column(
          key: const ValueKey('exhibition-content'),
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            PageHeader(
              eyebrow: e.isSample
                  ? 'EXHIBITION GUIDE · 예시'
                  : 'EXHIBITION GUIDE',
              title: e.title,
              subtitle: [
                if (e.venue.isNotEmpty) e.venue,
                '${_dots(e.startDate)} ~ ${_dots(e.endDate)}',
              ].join(' · '),
            ),
            const SizedBox(height: 24),
            if (e.summary.isNotEmpty)
              Text(e.summary, style: sans(14, color: muted, height: 1.8)),
            if (e.officialUrl.isNotEmpty)
              Align(
                alignment: Alignment.centerLeft,
                child: TextButton(
                  key: const ValueKey('exhibition-official'),
                  onPressed: () => openSource(context, e.officialUrl),
                  child: Text('공식 전시 안내 보기', style: sans(13)),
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
                    ? '작품 ${e.artworks.length}점 · 관람 순서'
                    : '미리 보는 작품 ${e.artworks.length}점',
                style: sans(12, color: muted),
              ),
              const SizedBox(height: 8),
              for (final (i, item) in e.artworks.indexed)
                _GuideRow(slug: e.slug, index: i + 1, item: item),
            ],
            const SizedBox(height: 28),
            Align(
              alignment: Alignment.centerLeft,
              child: TextButton(
                key: const ValueKey('exhibition-to-gallery'),
                onPressed: () => context.go('/gallery'),
                child: Text('도슨톡 둘러보기', style: sans(13)),
              ),
            ),
          ],
        );
      },
    ),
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
        Text('전체 작품과 해설, 도슨트 대화는 전시장에서 열려요.', style: serif(17, height: 1.5)),
        const SizedBox(height: 8),
        Text(
          '위치는 전시장 안에 계신지 확인하는 데만 쓰고 저장하지 않아요.',
          style: sans(13, color: muted, height: 1.7),
        ),
        const SizedBox(height: 16),
        ArtButton(
          key: const ValueKey('exhibition-unlock'),
          checking ? '위치를 확인하고 있어요' : '전시장에 계신가요? 위치를 확인하고 전체 가이드 열기',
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
    final from = _dots(item.showFrom), until = _dots(item.showUntil);
    if (from.isEmpty) return '지금은 걸려 있지 않아요 ($until까지 전시)';
    if (until.isEmpty) return '지금은 걸려 있지 않아요 ($from부터 전시)';
    return '지금은 걸려 있지 않아요 ($from ~ $until 전시)';
  }

  @override
  Widget build(BuildContext context) {
    final Artwork a = item.art;
    return Semantics(
      button: true,
      label: '$index번 ${a.title}',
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
                      Text(a.title, style: serif(17, height: 1.4)),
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

/// Main-page entry: open exhibitions, then museums. Each part hides itself
/// when empty or failing, so a server without exhibitions shows nothing new.
class CurrentExhibitions extends StatefulWidget {
  const CurrentExhibitions({super.key});
  @override
  State<CurrentExhibitions> createState() => _CurrentExhibitionsState();
}

class _CurrentExhibitionsState extends State<CurrentExhibitions> {
  Future<List<Exhibition>>? request;
  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    request ??= ArtlogScope.of(
      context,
    ).api.exhibitions().catchError((_) => <Exhibition>[]);
  }

  @override
  Widget build(BuildContext context) => FutureBuilder<List<Exhibition>>(
    future: request,
    builder: (context, snap) {
      final exhibitions = snap.data ?? const <Exhibition>[];
      if (exhibitions.isEmpty) return const SizedBox.shrink();
      return Padding(
        padding: const EdgeInsets.only(top: sectionGap),
        child: PageWidth(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const SectionTitle(eyebrow: 'EXHIBITIONS', title: '진행 중인 전시'),
              const SizedBox(height: 20),
              for (final e in exhibitions) _ExhibitionEntry(e),
            ],
          ),
        ),
      );
    },
  );
}

class _ExhibitionEntry extends StatelessWidget {
  const _ExhibitionEntry(this.e);
  final Exhibition e;
  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 16),
    child: InkWell(
      key: ValueKey('exhibition-entry-${e.slug}'),
      onTap: () => context.go(exhibitionPath(e.slug)),
      child: Container(
        padding: const EdgeInsets.all(20),
        decoration: BoxDecoration(border: Border.all(color: museumLine)),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Eyebrow(
              e.isSample ? 'NOW ON VIEW · 예시' : 'NOW ON VIEW',
              color: museumMuted,
            ),
            const SizedBox(height: 8),
            Text(e.title, style: serif(22, color: museumText)),
            const SizedBox(height: 6),
            Text(
              [
                if (e.venue.isNotEmpty) e.venue,
                '${_dots(e.startDate)} ~ ${_dots(e.endDate)}',
              ].join(' · '),
              style: sans(13, color: museumMuted),
            ),
            // A few promo works; the rest opens at the venue.
            if (e.promoArtworks.isNotEmpty) ...[
              const SizedBox(height: 16),
              Wrap(
                spacing: 10,
                runSpacing: 10,
                children: [
                  for (final item in e.promoArtworks.take(4))
                    Semantics(
                      button: true,
                      label: item.art.title,
                      child: InkWell(
                        key: ValueKey('exhibition-promo-${item.art.slug}'),
                        onTap: () => context.go(
                          exhibitionArtworkPath(e.slug, item.art.id),
                        ),
                        child: ArtImage(
                          item.art.image,
                          width: 96,
                          height: 96,
                          label: item.art.title,
                        ),
                      ),
                    ),
                ],
              ),
            ],
            const SizedBox(height: 16),
            ArtButton(
              '전시 보기',
              outline: true,
              onTap: () => context.go(exhibitionPath(e.slug)),
            ),
          ],
        ),
      ),
    ),
  );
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
        return Column(
          key: const ValueKey('museum-content'),
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            PageHeader(
              eyebrow: nameOriginal.isEmpty ? 'MUSEUM' : nameOriginal,
              title: widget.name,
              subtitle: works == null
                  ? null
                  : '소장품 전체가 아니라, Docentalk에 해설이 준비된 ${works.length}점이에요.',
            ),
            const SizedBox(height: 24),
            if (snap.hasError)
              EmptyView('작품을 불러오지 못했어요.', description: '${snap.error}')
            else if (works == null)
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 80),
                child: Center(child: CircularProgressIndicator()),
              )
            else if (works.isEmpty)
              const EmptyView('이 미술관의 작품이 아직 없어요.')
            else
              ArtworkGrid(works),
          ],
        );
      },
    ),
  );
}
