import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import '../api/artlog_api.dart';
import '../exhibition.dart';
import '../models.dart';
import '../ui/design.dart';

String _dots(String isoDate) => isoDate.replaceAll('-', '.');

/// On-site guide for one exhibition, opened from a QR code: the works in
/// viewing order, phone first. Outside the exhibition period the API answers
/// 404 and the page says so.
class ExhibitionPage extends StatefulWidget {
  const ExhibitionPage({super.key, required this.slug});
  final String slug;
  @override
  State<ExhibitionPage> createState() => _ExhibitionPageState();
}

class _ExhibitionPageState extends State<ExhibitionPage> {
  Future<Exhibition>? request;
  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    request ??= ArtlogScope.of(context).api.exhibition(widget.slug);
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
          );
        }
        final e = snap.data;
        if (e == null) {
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
            Text(
              '작품 ${e.artworks.length}점 · 관람 순서',
              style: sans(12, color: muted),
            ),
            const SizedBox(height: 8),
            for (final (i, item) in e.artworks.indexed)
              _GuideRow(index: i + 1, item: item),
          ],
        );
      },
    ),
  );
}

class _GuideRow extends StatelessWidget {
  const _GuideRow({required this.index, required this.item});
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
        onTap: () => context.go('/artwork/${a.id}'),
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
class MuseumsAndExhibitions extends StatefulWidget {
  const MuseumsAndExhibitions({super.key});
  @override
  State<MuseumsAndExhibitions> createState() => _MuseumsAndExhibitionsState();
}

class _MuseumsAndExhibitionsState extends State<MuseumsAndExhibitions> {
  static const _shownMuseums = 12;
  Future<(List<Exhibition>, List<Museum>)>? request;
  bool allMuseums = false;
  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final api = ArtlogScope.of(context).api;
    request ??= (
      api.exhibitions().catchError((_) => <Exhibition>[]),
      api.museums().catchError((_) => <Museum>[]),
    ).wait;
  }

  @override
  Widget build(BuildContext context) =>
      FutureBuilder<(List<Exhibition>, List<Museum>)>(
        future: request,
        builder: (context, snap) {
          final (exhibitions, museums) = snap.data ?? (const [], const []);
          if (exhibitions.isEmpty && museums.isEmpty) {
            return const SizedBox.shrink();
          }
          return Padding(
            padding: const EdgeInsets.only(top: sectionGap),
            child: PageWidth(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const SectionTitle(
                    eyebrow: 'MUSEUMS & EXHIBITIONS',
                    title: '미술관과 전시로 찾아보기',
                  ),
                  const SizedBox(height: 20),
                  for (final e in exhibitions) _ExhibitionEntry(e),
                  if (museums.isNotEmpty) ...[
                    const SizedBox(height: 8),
                    Wrap(
                      spacing: 10,
                      runSpacing: 10,
                      children: [
                        for (final m in allMuseums
                            ? museums
                            : museums.take(_shownMuseums))
                          OutlinedButton(
                            key: ValueKey('museum-${m.name}'),
                            onPressed: () => context.go(
                              '/museum/${Uri.encodeComponent(m.name)}',
                            ),
                            child: Text.rich(
                              TextSpan(
                                text: m.name,
                                children: [
                                  if (m.nameOriginal.isNotEmpty)
                                    TextSpan(
                                      text: '  ${m.nameOriginal}',
                                      style: sans(11, color: muted),
                                    ),
                                  TextSpan(
                                    text: '  ${m.artworkCount}',
                                    style: sans(11, color: muted),
                                  ),
                                ],
                              ),
                            ),
                          ),
                      ],
                    ),
                    if (museums.length > _shownMuseums) ...[
                      const SizedBox(height: 12),
                      Align(
                        alignment: Alignment.centerLeft,
                        child: TextButton(
                          onPressed: () =>
                              setState(() => allMuseums = !allMuseums),
                          child: Text(
                            allMuseums
                                ? '접기'
                                : '소장처 모두 보기 (${museums.length}곳)',
                          ),
                        ),
                      ),
                    ],
                  ],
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
      onTap: () => context.go('/exhibition/${Uri.encodeComponent(e.slug)}'),
      child: Container(
        padding: const EdgeInsets.all(20),
        decoration: BoxDecoration(border: Border.all(color: museumLine)),
        child: Row(
          children: [
            Expanded(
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
                ],
              ),
            ),
            Text('현장 가이드 ↗', style: sans(12, color: museumText)),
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
