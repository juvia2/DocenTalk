import 'dart:async';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import '../l10n/strings.dart';
import '../models.dart';
import '../state.dart';
import '../ui/design.dart';
import '../ui/docent_chat.dart';
import '../ui/diary_feed.dart';
import '../ui/collection_workspace.dart';

class DetailPage extends StatefulWidget {
  const DetailPage({super.key, required this.id});
  final String id;
  @override
  State<DetailPage> createState() => _DetailPageState();
}

class _DetailPageState extends State<DetailPage> {
  Future<Artwork>? future;
  Future<List<Artwork>>? related;
  bool info = false;
  final chatKey = GlobalKey();
  String? identity;
  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    future ??= _load();
    final s = ArtlogScope.of(context);
    final next = '${s.userKey}/${s.authenticated}';
    if (identity != next) {
      identity = next;
      _recordViewWhenLoaded(future!);
    }
  }

  void _recordViewWhenLoaded(Future<Artwork> work) {
    final s = ArtlogScope.of(context), currentIdentity = identity;
    unawaited(
      work
          .then((art) async {
            if (mounted && identity == currentIdentity) {
              await s.recordView(art.id);
            }
          })
          .catchError((Object e) {
            if (mounted && identity == currentIdentity) showError(context, e);
          }),
    );
  }

  Future<Artwork> _load() async {
    final s = ArtlogScope.of(context);
    final art = await s.detail(widget.id);
    related = s.similar(art);
    return art;
  }

  @override
  Widget build(BuildContext context) => PageWidth(
    vertical: 30,
    child: FutureBuilder<Artwork>(
      future: future,
      builder: (context, snapshot) {
        if (snapshot.hasError) {
          return EmptyView(
            ArtlogState.message(snapshot.error!),
            action: ArtButton(
              tr.bReload,
              onTap: () {
                setState(() {
                  future = _load();
                });
                _recordViewWhenLoaded(future!);
              },
            ),
          );
        }
        if (!snapshot.hasData) {
          return const SizedBox(
            height: 500,
            child: Center(child: CircularProgressIndicator(color: green)),
          );
        }
        final art = snapshot.data!,
            s = ArtlogScope.of(context),
            artist = s.artistFor(art.artistId);
        final left = Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            SizedBox(
              height: compact(context) ? 380 : 500,
              child: SizedBox(
                key: const ValueKey('detail-artwork-surface'),
                child: Stack(
                  fit: StackFit.expand,
                  children: [
                    // The picture settles onto the wall as the page opens.
                    ScrollReveal(
                      child: RevealSettle(
                        amount: .05,
                        child: ArtImage(
                          art.image,
                          fit: BoxFit.contain,
                          label: art.title,
                        ),
                      ),
                    ),
                    Positioned(
                      right: 12,
                      bottom: 12,
                      child: TextButton.icon(
                        style: TextButton.styleFrom(
                          backgroundColor: paper.withValues(alpha: 0.9),
                        ),
                        onPressed: () => showDialog(
                          context: context,
                          builder: (c) => Dialog.fullscreen(
                            backgroundColor: museumBlack,
                            child: Stack(
                              children: [
                                Positioned.fill(
                                  child: InteractiveViewer(
                                    minScale: 0.8,
                                    maxScale: 5,
                                    child: Padding(
                                      padding: const EdgeInsets.all(40),
                                      child: ArtImage(
                                        art.image,
                                        fit: BoxFit.contain,
                                        label: art.title,
                                      ),
                                    ),
                                  ),
                                ),
                                Positioned(
                                  top: 15,
                                  right: 15,
                                  child: IconButton(
                                    tooltip: tr.bDetailCloseZoom,
                                    style: editorialButtonStyle(
                                      dark: true,
                                      quiet: true,
                                    ),
                                    onPressed: () => Navigator.pop(c),
                                    icon: const Icon(
                                      Icons.close,
                                      color: Colors.white,
                                    ),
                                  ),
                                ),
                                Positioned(
                                  bottom: 15,
                                  left: 20,
                                  child: Text(
                                    '${s.artistName(art)} · ${art.title}',
                                    style: sans(12, color: Colors.white),
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ),
                        icon: const Icon(Icons.open_in_full, size: 15),
                        label: Text(tr.bDetailEnlarge, style: sans(12)),
                      ),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 25),
            Row(
              crossAxisAlignment: CrossAxisAlignment.center,
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Eyebrow('${s.movementName(art)} · ${art.year}'),
                      const SizedBox(height: 9),
                      Text(art.title, style: serif(29)),
                      if (!isEnglish || art.titleEn.isNotEmpty)
                        Text(art.titleEn, style: english(24, color: muted)),
                    ],
                  ),
                ),
                const SizedBox(width: 10),
                HoverLikeButton(
                  key: const ValueKey('detail-artwork-like'),
                  label: tr.bLikeArtwork,
                  liked: s.likes.contains(art.id),
                  subject: art.title,
                  onPressed: s.pendingLikes.contains(art.id)
                      ? null
                      : () => likeArtwork(context, art),
                ),
              ],
            ),
            const SizedBox(height: 24),
            if (artist != null)
              Row(
                children: [
                  artist.portrait.isEmpty
                      ? Semantics(
                          label: tr.bDetailPortraitPending(artist.name),
                          child: CircleAvatar(
                            radius: 21,
                            backgroundColor: soft,
                            child: Text(
                              artist.name.isEmpty
                                  ? tr.bDetailArtistInitial
                                  : artist.name.characters.first,
                              style: sans(16),
                            ),
                          ),
                        )
                      : ClipOval(
                          child: ArtImage(
                            artist.portrait,
                            width: 42,
                            height: 42,
                            label: tr.bDetailPortrait(artist.name),
                          ),
                        ),
                  const SizedBox(width: 11),
                  Expanded(
                    child: InkWell(
                      onTap: () => context.go('/artist/${art.artistId}'),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(artist.names.$1, style: english(15)),
                          Text(
                            [
                              artist.names.$2,
                              artist.years,
                            ].where((e) => e.isNotEmpty).join(' · '),
                            style: sans(10, color: muted),
                          ),
                        ],
                      ),
                    ),
                  ),
                  HoverLikeButton(
                    key: const ValueKey('detail-artist-like'),
                    label: tr.bLikeArtist,
                    liked: s.follows.contains(artist.id),
                    subject: artist.name,
                    onPressed: s.pendingFollows.contains(artist.id)
                        ? null
                        : () => likeArtist(context, artist),
                  ),
                ],
              ),
            const SizedBox(height: 24),
            UnderlineTabs(
              keyPrefix: 'detail-tab-',
              items: [('note', tr.bDetailTabNote), ('info', tr.bDetailTabInfo)],
              selected: info ? 'info' : 'note',
              onSelected: (v) => setState(() => info = v == 'info'),
            ),
            const SizedBox(height: 23),
            Entrance(
              key: ValueKey(info),
              rise: 10,
              duration: const Duration(milliseconds: 480),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  if (!info) ...[
                    Text(
                      tr.bDetailPause,
                      style: sans(13, weight: FontWeight.w600),
                    ),
                    const SizedBox(height: 14),
                    Text(
                      keepWords(
                        art.description.isEmpty
                            ? tr.bDetailShareImpression
                            : art.description,
                      ),
                      style: sans(14, color: muted, height: 2),
                    ),
                    if (isEnglish &&
                        art.descriptionLang == 'ko' &&
                        art.description.isNotEmpty) ...[
                      const SizedBox(height: 8),
                      Text(tr.textInKorean, style: sans(11, color: muted)),
                    ],
                    const SizedBox(height: 17),
                    Text(
                      tr.bDetailShareImpression,
                      style: sans(11, color: muted),
                    ),
                  ] else
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        for (final entry in [
                          (tr.bDetailArtist, s.artistName(art)),
                          (tr.bDetailDate, art.year),
                          (tr.bDetailMedium, art.medium),
                          (tr.bDetailDimensions, art.dimensions),
                          (tr.bDetailCollection, art.collection),
                          if (art.imageSource.isNotEmpty)
                            (tr.bDetailImageSource, art.imageSource),
                          (tr.bDetailImageLicense, art.imageLicense),
                        ])
                          Padding(
                            padding: const EdgeInsets.only(bottom: 12),
                            child: Row(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                SizedBox(
                                  width: 80,
                                  child: Text(
                                    entry.$1,
                                    style: sans(11, color: muted),
                                  ),
                                ),
                                Expanded(
                                  child: Text(
                                    entry.$2.isEmpty
                                        ? tr.bDetailPendingInfo
                                        : entry.$2,
                                    style: sans(12),
                                  ),
                                ),
                              ],
                            ),
                          ),
                        if (art.sourceUrl.isNotEmpty)
                          TextButton.icon(
                            onPressed: () => openSource(context, art.sourceUrl),
                            icon: const Icon(Icons.open_in_new, size: 14),
                            label: Text(tr.bDetailSourceLink),
                          ),
                      ],
                    ),
                ],
              ),
            ),
          ],
        );
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            TextButton.icon(
              onPressed: () => context.go('/artworks'),
              icon: const Icon(Icons.arrow_back, size: 15),
              label: Text(
                tr.bDetailBreadcrumb(s.artistName(art)),
                style: sans(11, color: muted),
              ),
            ),
            const SizedBox(height: 12),
            Wrap(
              spacing: 10,
              runSpacing: 10,
              children: [
                OutlinedButton.icon(
                  onPressed: () => pickCollectionForArtwork(context, s, art),
                  icon: const Icon(Icons.bookmark_border, size: 18),
                  label: Text(tr.bDetailAddToExhibition),
                ),
                if (compact(context))
                  TextButton(
                    onPressed: () {
                      if (chatKey.currentContext != null) {
                        Scrollable.ensureVisible(
                          chatKey.currentContext!,
                          alignment: .03,
                          duration: MediaQuery.disableAnimationsOf(context)
                              ? Duration.zero
                              : const Duration(milliseconds: 250),
                        );
                      }
                    },
                    child: Text(tr.bDetailTalk),
                  ),
              ],
            ),
            const SizedBox(height: 24),
            LayoutBuilder(
              builder: (context, c) => c.maxWidth > 800
                  ? Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Expanded(child: left),
                        const SizedBox(width: 38),
                        Expanded(
                          child: Entrance(
                            delay: const Duration(milliseconds: 220),
                            child: KeyedSubtree(
                              key: chatKey,
                              child: DocentChat(art, key: ValueKey(art.id)),
                            ),
                          ),
                        ),
                      ],
                    )
                  : Column(
                      children: [
                        left,
                        const SizedBox(height: 32),
                        KeyedSubtree(
                          key: chatKey,
                          child: DocentChat(art, key: ValueKey(art.id)),
                        ),
                      ],
                    ),
            ),
            const SizedBox(height: 28),
            DiaryFeedView(artworkId: art.id),
            const SizedBox(height: 55),
            const Divider(),
            const SizedBox(height: 25),
            SectionTitle(
              eyebrow: 'CONTINUE YOUR JOURNEY',
              title: tr.bDetailRelatedTitle,
              subtitle: s.config.demo
                  ? tr.bDetailRelatedDemo
                  : tr.bDetailRelated,
            ),
            const SizedBox(height: 25),
            FutureBuilder<List<Artwork>>(
              future: related,
              builder: (context, r) {
                if (r.hasError) {
                  return EmptyView(
                    tr.bDetailRelatedFailed,
                    description: ArtlogState.message(r.error!),
                    action: ArtButton(
                      tr.bDetailRelatedRetry,
                      outline: true,
                      onTap: () => setState(() {
                        related = s.similar(art);
                      }),
                    ),
                  );
                }
                if (!r.hasData) {
                  return const Padding(
                    padding: EdgeInsets.all(30),
                    child: Center(
                      child: CircularProgressIndicator(color: green),
                    ),
                  );
                }
                if (r.data!.isEmpty) {
                  return EmptyView(tr.bDetailRelatedEmpty);
                }
                return ArtworkGrid(r.data!, maxColumns: 3);
              },
            ),
            const SizedBox(height: 25),
          ],
        );
      },
    ),
  );
}
