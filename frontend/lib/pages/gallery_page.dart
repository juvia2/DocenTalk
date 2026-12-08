import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import '../l10n/strings.dart';
import '../ui/design.dart';
import '../ui/personal_recommendations.dart';
import '../ui/daily_artwork_hero.dart';
import '../ui/exhibition_banner.dart';

class GalleryPage extends StatefulWidget {
  const GalleryPage({super.key});
  @override
  State<GalleryPage> createState() => _GalleryPageState();
}

class _GalleryPageState extends State<GalleryPage> {
  final collectionKey = GlobalKey();

  @override
  Widget build(BuildContext context) {
    final s = ArtlogScope.of(context);
    if (s.artworks.isEmpty) {
      return PageWidth(
        child: EmptyView(
          tr.bGalleryEmptyTitle,
          description: tr.bGalleryEmptyDescription,
        ),
      );
    }
    final list = [
      ...s.artworks.where((a) => a.isFeatured),
      ...s.artworks.where((a) => !a.isFeatured),
    ];
    return ColoredBox(
      color: museumBlack,
      child: Column(
        children: [
          DailyArtworkHero(
            works: randomArtworks(s.artworks, s.heroSeed),
            onExplore: () => Scrollable.ensureVisible(
              collectionKey.currentContext!,
              alignment: 0,
              duration: reduceMotion(context)
                  ? Duration.zero
                  : const Duration(milliseconds: 350),
            ),
          ),
          const ExhibitionBanner(),
          const PersonalRecommendations(),
          const _ArtistStories(),
          const SizedBox(height: sectionGap),
          PageWidth(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                SectionTitle(
                  key: collectionKey,
                  eyebrow: 'COLLECTION',
                  title: tr.bGalleryCollectionTitle,
                  subtitle: tr.bGalleryCollectionSubtitle,
                  trailing: Column(
                    children: [
                      Text(
                        '${s.artworks.length}',
                        style: english(28, color: museumMuted),
                      ),
                      const Eyebrow('ARTWORKS', color: museumMuted),
                    ],
                  ),
                ),
                const SizedBox(height: 8),
                ArtworkGrid(list.take(6).toList()),
                Padding(
                  padding: const EdgeInsets.only(top: 38),
                  child: Center(
                    child: OutlinedButton.icon(
                      key: const ValueKey('gallery-more-artworks'),
                      label: Text(tr.bGalleryMore),
                      icon: const Icon(Icons.add, size: 18),
                      onPressed: () => context.go('/artworks?view=works'),
                    ),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: sectionGap),
          PageWidth(
            child: Container(
              padding: const EdgeInsets.symmetric(vertical: 28),
              decoration: const BoxDecoration(
                border: Border(
                  top: BorderSide(color: museumLine),
                  bottom: BorderSide(color: museumLine),
                ),
              ),
              child: Wrap(
                alignment: WrapAlignment.spaceBetween,
                spacing: 24,
                runSpacing: 18,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        tr.bGalleryFeedTitle,
                        style: serif(24, color: museumText),
                      ),
                      const SizedBox(height: 6),
                      Text(
                        tr.bGalleryFeedSubtitle,
                        style: sans(13, color: museumMuted),
                      ),
                    ],
                  ),
                  ArtButton(
                    tr.bGalleryFeedButton,
                    onTap: () => context.go('/community'),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

/// Artist cards that used to close the page now follow the recommendations.
class _ArtistStories extends StatelessWidget {
  const _ArtistStories();
  @override
  Widget build(BuildContext context) {
    final s = ArtlogScope.of(context);
    return Padding(
      padding: const EdgeInsets.only(top: sectionGap),
      child: PageWidth(
        child: Column(
          children: [
            SectionTitle(
              eyebrow: 'BEHIND THE CANVAS',
              title: tr.bGalleryArtistsTitle,
              trailing: TextButton(
                onPressed: () => context.go('/artworks?view=artists'),
                child: Text(
                  tr.bGalleryAllArtists,
                  style: sans(11, color: museumText),
                ),
              ),
            ),
            const SizedBox(height: 25),
            LayoutBuilder(
              builder: (context, c) {
                if (c.maxWidth <= 0) return const SizedBox.shrink();
                final cols = c.maxWidth > 800
                    ? 4
                    : c.maxWidth >= 280
                    ? 2
                    : 1;
                final width = (c.maxWidth - (cols - 1) * 24) / cols;
                return Wrap(
                  spacing: 24,
                  runSpacing: 20,
                  children: [
                    for (final a in s.artists.take(4))
                      SizedBox(
                        width: width,
                        child: InkWell(
                          onTap: () => context.go('/artist/${a.id}'),
                          child: Row(
                            children: [
                              ClipRRect(
                                borderRadius: BorderRadius.circular(12),
                                child: ArtImage(
                                  s.representativeImage(a),
                                  width: 50,
                                  height: 64,
                                ),
                              ),
                              const SizedBox(width: 13),
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      s.artistMovement(a),
                                      style: sans(9, color: museumMuted),
                                    ),
                                    Text(
                                      a.names.$1,
                                      style: english(14, color: museumText),
                                    ),
                                    if (!isEnglish || a.names.$2.isNotEmpty)
                                      Text(
                                        a.names.$2,
                                        style: sans(11, color: museumMuted),
                                      ),
                                  ],
                                ),
                              ),
                            ],
                          ),
                        ),
                      ),
                  ],
                );
              },
            ),
          ],
        ),
      ),
    );
  }
}
