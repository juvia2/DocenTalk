import 'package:flutter/material.dart';
import '../l10n/strings.dart';
import '../models.dart';
import '../state.dart';
import '../ui/design.dart';
import 'artists_page.dart';

/// Artwork list with one search for artworks and artists, and a
/// 그림 리스트 / 작가 리스트 toggle.
class ArtworksPage extends StatefulWidget {
  const ArtworksPage({super.key, this.initialView = 'works'});
  final String initialView;
  @override
  State<ArtworksPage> createState() => _ArtworksPageState();
}

class _ArtworksPageState extends State<ArtworksPage> {
  late bool artistsView = widget.initialView == 'artists';
  String movement = '', query = '';
  int visible = 12;
  final search = TextEditingController();

  @override
  void dispose() {
    search.dispose();
    super.dispose();
  }

  bool _matchesWork(ArtlogState s, Artwork a) =>
      query.isEmpty ||
      '${a.title} ${a.titleEn} ${s.artistName(a)} ${s.artistEnglish(a)}'
          .toLowerCase()
          .contains(query.toLowerCase());

  void _setView(bool artists) => setState(() {
    artistsView = artists;
    visible = 12;
  });

  @override
  Widget build(BuildContext context) {
    final s = ArtlogScope.of(context);
    final lower = query.toLowerCase();
    final matchedWorks = s.artworks.where((a) => _matchesWork(s, a));
    final works = matchedWorks
        .where((a) => movement.isEmpty || a.movementId == movement)
        .toList();
    final artistIdsFromWorks = matchedWorks.map((a) => a.artistId).toSet();
    final artists = s.artists
        .where(
          (a) =>
              query.isEmpty ||
              '${a.name} ${a.english} ${s.artistMovement(a)}'
                  .toLowerCase()
                  .contains(lower) ||
              artistIdsFromWorks.contains(a.id),
        )
        .toList();
    return PageWidth(
      vertical: 40,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          PageHeader(
            eyebrow: 'THE COLLECTION',
            title: tr.bNavArtworks,
            subtitle: tr.bListSubtitle,
          ),
          const SizedBox(height: 26),
          TextField(
            key: const ValueKey('artworks-search'),
            controller: search,
            style: sans(14),
            onChanged: (v) => setState(() {
              query = v.trim();
              visible = 12;
            }),
            decoration: InputDecoration(
              hintText: tr.bListSearchHint,
              prefixIcon: const Icon(Icons.search, size: 20),
              suffixIcon: query.isEmpty
                  ? null
                  : IconButton(
                      tooltip: tr.bListSearchClear,
                      onPressed: () {
                        search.clear();
                        setState(() => query = '');
                      },
                      icon: const Icon(Icons.close, size: 18),
                    ),
            ),
          ),
          const SizedBox(height: 20),
          _ViewToggle(artists: artistsView, onChanged: _setView),
          const SizedBox(height: 18),
          if (!artistsView)
            UnderlineTabs(
              keyPrefix: 'artworks-tab-',
              items: [
                ('', tr.bListAll),
                for (final m in s.movements) (m.id, m.name),
              ],
              selected: movement,
              onSelected: (id) => setState(() {
                movement = id;
                visible = 12;
              }),
            ),
          const SizedBox(height: 24),
          if (!artistsView) ...[
            Text(tr.bListTotal(works.length), style: sans(12, color: muted)),
            const SizedBox(height: 16),
            if (works.isEmpty)
              EmptyView(
                tr.bListEmpty,
                description: tr.bListEmptyHint,
              )
            else
              ArtworkGrid(works.take(visible).toList()),
            if (works.length > visible)
              Padding(
                padding: const EdgeInsets.only(top: 32),
                child: Center(
                  child: ArtButton(
                    tr.bListMore,
                    key: const ValueKey('artworks-more'),
                    icon: Icons.add,
                    outline: true,
                    onTap: () => setState(() => visible += 12),
                  ),
                ),
              ),
          ] else
            Entrance(child: ArtistGrid(artists)),
        ],
      ),
    );
  }
}

class _ViewToggle extends StatelessWidget {
  const _ViewToggle({required this.artists, required this.onChanged});
  final bool artists;
  final ValueChanged<bool> onChanged;
  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(3),
    decoration: BoxDecoration(
      border: Border.all(color: line),
      borderRadius: BorderRadius.circular(4),
    ),
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        for (final item in [
          (false, tr.bListViewWorks),
          (true, tr.bArtistList),
        ])
          Semantics(
            selected: artists == item.$1,
            child: TextButton(
              key: ValueKey('artworks-view-${item.$1 ? 'artists' : 'works'}'),
              onPressed: () => onChanged(item.$1),
              style: editorialButtonStyle(
                dark: artists == item.$1,
                quiet: artists != item.$1,
                radius: 2,
                minimumSize: const Size(120, 40),
                padding: const EdgeInsets.symmetric(horizontal: 18),
              ),
              child: Text(
                item.$2,
                style: sans(
                  13,
                  height: 1.2,
                  color: artists == item.$1 ? onInk : muted,
                  weight: artists == item.$1
                      ? FontWeight.w600
                      : FontWeight.w400,
                ),
              ),
            ),
          ),
      ],
    ),
  );
}
