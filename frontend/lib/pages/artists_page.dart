import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import '../l10n/strings.dart';
import '../models.dart';
import '../state.dart';
import '../ui/design.dart';

/// Artist cards used by the artwork list's artist view.
class ArtistGrid extends StatelessWidget {
  const ArtistGrid(this.artists, {super.key});
  final List<Artist> artists;
  @override
  Widget build(BuildContext context) {
    final s = ArtlogScope.of(context);
    if (artists.isEmpty) {
      return EmptyView(
        tr.bArtistSearchEmpty,
        description: tr.bArtistSearchEmptyHint,
      );
    }
    return LayoutBuilder(
      builder: (context, c) {
        final cols = c.maxWidth >= 1000
            ? 4
            : c.maxWidth >= 650
            ? 3
            : 2;
        final gap = compact(context) ? 16.0 : 28.0;
        final width = (c.maxWidth - (cols - 1) * gap) / cols;
        return Wrap(
          spacing: gap,
          runSpacing: 32,
          children: [
            for (final (index, a) in artists.indexed)
              SizedBox(
                key: ValueKey(a.id),
                width: width,
                child: ScrollReveal(
                  order: index % cols,
                  child: HoverLift(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        InkWell(
                          onTap: () => context.go('/artist/${a.id}'),
                          child: AspectRatio(
                            aspectRatio: .9,
                            child: ClipRRect(
                              borderRadius: BorderRadius.circular(4),
                              child: ArtImage(
                                s.representativeImage(a),
                                label: tr.bArtistWorkSample(a.name),
                              ),
                            ),
                          ),
                        ),
                        const SizedBox(height: 14),
                        Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Expanded(
                              child: InkWell(
                                onTap: () => context.go('/artist/${a.id}'),
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(a.names.$1, style: english(17)),
                                    if (!isEnglish || a.names.$2.isNotEmpty)
                                      Text(
                                        a.names.$2,
                                        style: sans(12, color: muted),
                                      ),
                                  ],
                                ),
                              ),
                            ),
                            HoverLikeButton(
                              label: tr.bLikeArtist,
                              liked: s.follows.contains(a.id),
                              subject: a.name,
                              onPressed: s.pendingFollows.contains(a.id)
                                  ? null
                                  : () => likeArtist(context, a),
                            ),
                          ],
                        ),
                        const SizedBox(height: 4),
                        Text(
                          s.artistMovement(a),
                          style: sans(11, color: muted),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
          ],
        );
      },
    );
  }
}

class ArtistDetailPage extends StatefulWidget {
  const ArtistDetailPage({super.key, required this.id});
  final String id;
  @override
  State<ArtistDetailPage> createState() => _ArtistDetailPageState();
}

class _ArtistDetailPageState extends State<ArtistDetailPage> {
  Future<(Artist, List<Artwork>)>? future;
  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    future ??= load();
  }

  Future<(Artist, List<Artwork>)> load() async {
    final s = ArtlogScope.of(context);
    final results = await Future.wait<Object>([
      s.artistDetail(widget.id),
      s.config.demo
          ? Future.value(
              s.artworks.where((a) => a.artistId == widget.id).toList(),
            )
          : s.api.artworks(artistId: widget.id),
    ]);
    return (results[0] as Artist, results[1] as List<Artwork>);
  }

  @override
  Widget build(BuildContext context) => PageWidth(
    vertical: 40,
    child: FutureBuilder<(Artist, List<Artwork>)>(
      future: future,
      builder: (context, snapshot) {
        if (snapshot.hasError) {
          return EmptyView(
            ArtlogState.message(snapshot.error!),
            action: ArtButton(
              tr.bReload,
              onTap: () => setState(() {
                future = load();
              }),
            ),
          );
        }
        if (!snapshot.hasData) {
          return const SizedBox(
            height: 450,
            child: Center(child: CircularProgressIndicator(color: green)),
          );
        }
        final (artist, works) = snapshot.data!;
        final s = ArtlogScope.of(context);
        final image = ScrollReveal(
          child: ClipRect(
            child: RevealSettle(
              child: ArtImage(
                artist.portrait.isNotEmpty
                    ? artist.portrait
                    : works.firstOrNull?.image ?? '',
                height: compact(context) ? 310 : 390,
                label: tr.bArtistWorkSample(artist.name),
              ),
            ),
          ),
        );
        final copy = StaggeredColumn(
          start: const Duration(milliseconds: 160),
          children: [
            Eyebrow('BEHIND THE CANVAS · ${s.artistMovement(artist)}'),
            const SizedBox(height: 18),
            Text(artist.names.$1, style: serif(35)),
            const SizedBox(height: 6),
            Text(
              [
                artist.names.$2,
                artist.years,
              ].where((e) => e.isNotEmpty).join('  '),
              style: sans(15, color: muted),
            ),
            const SizedBox(height: 23),
            Text(artist.summary, style: sans(14, color: muted, height: 2)),
            if (isEnglish &&
                artist.summaryLang == 'ko' &&
                artist.summary.isNotEmpty) ...[
              const SizedBox(height: 8),
              Text(tr.textInKorean, style: sans(11, color: muted)),
            ],
            const SizedBox(height: 27),
            HoverLikeButton(
              label: tr.bLikeArtist,
              liked: s.follows.contains(artist.id),
              subject: artist.name,
              onPressed: s.pendingFollows.contains(artist.id)
                  ? null
                  : () => likeArtist(context, artist),
            ),
          ],
        );
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            TextButton.icon(
              onPressed: () => context.go('/artworks?view=artists'),
              icon: const Icon(Icons.arrow_back, size: 16),
              label: Text(tr.bArtistList),
            ),
            const SizedBox(height: 25),
            LayoutBuilder(
              builder: (context, c) => c.maxWidth > 700
                  ? Row(
                      children: [
                        Expanded(child: image),
                        const SizedBox(width: 60),
                        Expanded(child: copy),
                      ],
                    )
                  : Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [image, const SizedBox(height: 28), copy],
                    ),
            ),
            const SizedBox(height: 50),
            SectionTitle(
              eyebrow: 'SELECTED WORKS',
              title: tr.bArtistWorksCount(artist.name, '${works.length}'),
            ),
            const SizedBox(height: 24),
            works.isEmpty
                ? EmptyView(tr.bArtistNoWorks)
                : ArtworkGrid(works),
          ],
        );
      },
    ),
  );
}
