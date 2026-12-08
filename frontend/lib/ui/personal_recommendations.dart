import 'package:flutter/material.dart';
import '../l10n/strings.dart';
import '../models.dart';
import '../state.dart';
import 'design.dart';

class PersonalRecommendations extends StatefulWidget {
  const PersonalRecommendations({super.key});
  @override
  State<PersonalRecommendations> createState() =>
      _PersonalRecommendationsState();
}

class _PersonalRecommendationsState extends State<PersonalRecommendations> {
  String? signature;
  Future<List<Artwork>>? works;
  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final s = ArtlogScope.of(context);
    // Only an account change refetches. A like on this page must not swap the
    // section for a spinner (it looked like the whole page reloading); new
    // likes are reflected the next time the page opens.
    final next = '${s.userKey}/${s.authenticated}';
    if (signature != next) {
      signature = next;
      if (s.authenticated) {
        works = s.config.demo
            ? Future.value(demoRecommendations(s))
            : s.personalArtworks();
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = ArtlogScope.of(context);
    // Signed-out visitors do not see this section at all.
    if (!s.authenticated) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.only(top: sectionGap),
      child: PageWidth(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            SectionTitle(
              eyebrow: 'CURATED FOR YOU',
              title: tr.bRecTitle,
              subtitle: tr.bRecSubtitle,
            ),
            const SizedBox(height: 24),
            FutureBuilder<List<Artwork>>(
              key: ValueKey('works/$signature'),
              future: works,
              builder: (context, snapshot) {
                if (snapshot.connectionState == ConnectionState.waiting) {
                  return _loading();
                }
                if (snapshot.hasError) {
                  return _error(
                    snapshot.error!,
                    () => setState(() {
                      works = s.personalArtworks(force: true);
                    }),
                  );
                }
                if (snapshot.data?.isEmpty ?? true) {
                  return EmptyView(
                    tr.bRecEmptyTitle,
                    description: tr.bRecEmptyDescription,
                  );
                }
                return ArtworkGrid(
                  snapshot.data!.take(3).toList(),
                  maxColumns: 3,
                );
              },
            ),
          ],
        ),
      ),
    );
  }

  Widget _loading() => Padding(
    padding: const EdgeInsets.all(24),
    child: Center(child: CircularProgressIndicator(color: ink)),
  );
  Widget _error(Object error, VoidCallback retry) => EmptyView(
    ArtlogState.message(error),
    action: ArtButton(tr.bRecReload, onTap: retry),
  );
}

/// Preview recommendations from local likes: same artists and movements first.
List<Artwork> demoRecommendations(ArtlogState s) {
  final liked = s.likes.map(s.workFor).whereType<Artwork>().toList();
  if (liked.isEmpty && s.follows.isEmpty) return const [];
  final artists = {...liked.map((a) => a.artistId), ...s.follows};
  final movements = liked.map((a) => a.movementId).toSet();
  int score(Artwork a) =>
      (artists.contains(a.artistId) ? 2 : 0) +
      (movements.contains(a.movementId) ? 1 : 0);
  final candidates =
      s.artworks.where((a) => !s.likes.contains(a.id) && score(a) > 0).toList()
        ..sort((a, b) => score(b).compareTo(score(a)));
  return candidates.take(3).toList();
}
