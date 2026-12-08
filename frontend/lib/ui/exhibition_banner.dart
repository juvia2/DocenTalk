import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import '../exhibition.dart';
import '../l10n/strings.dart';
import '../pages/exhibition_page.dart';
import 'design.dart';

/// The main page's exhibition banner, right under the hero. It is the only
/// promotion an exhibition gets here, so it is large: poster (or the first
/// promo work until a poster is allowed), title, organizer, place, dates and
/// a way in. Several exhibitions take turns, the one closing soonest first.
/// Hidden when nothing is open or the list fails.
class ExhibitionBanner extends StatefulWidget {
  const ExhibitionBanner({super.key});
  @override
  State<ExhibitionBanner> createState() => _ExhibitionBannerState();
}

class _ExhibitionBannerState extends State<ExhibitionBanner> {
  Future<List<Exhibition>>? request;
  int index = 0;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    request ??= ArtlogScope.of(context).api
        .exhibitions()
        .then((list) => list..sort((a, b) => a.endDate.compareTo(b.endDate)))
        .catchError((_) => <Exhibition>[]);
  }

  @override
  Widget build(BuildContext context) => FutureBuilder<List<Exhibition>>(
    future: request,
    builder: (context, snap) {
      final list = snap.data ?? const <Exhibition>[];
      if (list.isEmpty) return const SizedBox.shrink();
      final i = index % list.length;
      void turn(int by) =>
          setState(() => index = (i + by + list.length) % list.length);
      return Padding(
        padding: EdgeInsets.only(top: compact(context) ? 48 : 72),
        child: PageWidth(
          child: ScrollReveal(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                GestureDetector(
                  onHorizontalDragEnd: list.length < 2
                      ? null
                      : (d) {
                          final v = d.primaryVelocity ?? 0;
                          if (v.abs() > 200) turn(v < 0 ? 1 : -1);
                        },
                  child: AnimatedSwitcher(
                    duration: reduceMotion(context)
                        ? Duration.zero
                        : const Duration(milliseconds: 300),
                    child: _Slide(list[i], key: ValueKey(list[i].slug)),
                  ),
                ),
                if (list.length > 1)
                  Row(
                    mainAxisAlignment: MainAxisAlignment.end,
                    children: [
                      IconButton(
                        key: const ValueKey('exhibition-banner-prev'),
                        tooltip: tr.bBannerPrevious,
                        onPressed: () => turn(-1),
                        icon: const Icon(Icons.chevron_left),
                        color: museumText,
                      ),
                      Text(
                        '${i + 1} / ${list.length}',
                        style: english(13, color: museumMuted),
                      ),
                      IconButton(
                        key: const ValueKey('exhibition-banner-next'),
                        tooltip: tr.bBannerNext,
                        onPressed: () => turn(1),
                        icon: const Icon(Icons.chevron_right),
                        color: museumText,
                      ),
                    ],
                  ),
              ],
            ),
          ),
        ),
      );
    },
  );
}

class _Slide extends StatelessWidget {
  const _Slide(this.e, {super.key});
  final Exhibition e;

  @override
  Widget build(BuildContext context) {
    void open() => context.go(exhibitionPath(e.slug));
    final hasPoster = e.posterUrl.isNotEmpty;
    final cover = hasPoster ? null : e.promoArtworks.firstOrNull;
    final image = hasPoster ? e.posterUrl : cover?.art.image ?? '';
    // The work standing in for the poster is not repeated among thumbnails.
    final thumbs = e.promoArtworks.skip(cover == null ? 0 : 1).take(4);
    return LayoutBuilder(
      builder: (context, c) {
        final wide = c.maxWidth >= 760;
        final picture = image.isEmpty
            ? null
            : Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Semantics(
                    button: true,
                    label: tr.bBannerViewSubject(e.title),
                    child: InkWell(
                      onTap: open,
                      child: SizedBox(
                        width: double.infinity,
                        height: wide ? null : 360,
                        child: wide
                            ? AspectRatio(
                                aspectRatio: 3 / 4,
                                child: ArtImage(image, label: e.title),
                              )
                            : ArtImage(image, label: e.title),
                      ),
                    ),
                  ),
                  if (hasPoster && e.posterCredit.isNotEmpty)
                    Padding(
                      padding: EdgeInsets.fromLTRB(wide ? 0 : 20, 8, 20, 0),
                      child: Text(
                        e.posterCredit,
                        style: sans(11, color: museumMuted),
                      ),
                    ),
                ],
              );
        final info = Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              e.isSample ? tr.bBannerNowSample : tr.bBannerNow,
              style: sans(13, color: green, weight: FontWeight.w600),
            ),
            const SizedBox(height: 12),
            Text(
              keepWords(e.title),
              style: serif(wide ? 40 : 28, color: museumText, height: 1.3),
            ),
            const SizedBox(height: 14),
            if (e.organizer.isNotEmpty)
              Text(keepWords(e.organizer), style: sans(14, color: museumText)),
            Text(
              keepWords([
                if (e.venue.isNotEmpty) e.venue,
                exhibitionPeriod(e.startDate, e.endDate),
              ].join(' · ')),
              style: sans(14, color: museumMuted),
            ),
            if (e.summary.isNotEmpty) ...[
              const SizedBox(height: 16),
              Text(
                keepWords(e.summary),
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: sans(15, color: museumMuted, height: 1.8),
              ),
            ],
            if (thumbs.isNotEmpty) ...[
              const SizedBox(height: 22),
              Wrap(
                spacing: 10,
                runSpacing: 10,
                children: [
                  for (final item in thumbs)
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
                          width: wide ? 88 : 64,
                          height: wide ? 88 : 64,
                          label: item.art.title,
                        ),
                      ),
                    ),
                ],
              ),
            ],
            const SizedBox(height: 26),
            Wrap(
              spacing: 16,
              runSpacing: 8,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                ArtButton(
                  key: ValueKey('exhibition-banner-${e.slug}'),
                  tr.bBannerView,
                  onTap: open,
                ),
                TextButton(
                  onPressed: open,
                  child: Text(
                    tr.bBannerReviews('${e.reviewCount}'),
                    style: sans(13, color: museumText),
                  ),
                ),
              ],
            ),
          ],
        );
        return Container(
          key: const ValueKey('exhibition-banner'),
          decoration: BoxDecoration(
            color: pearl,
            border: Border.all(color: museumLine),
          ),
          padding: EdgeInsets.all(wide ? 32 : 0),
          child: wide
              ? Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    if (picture != null) ...[
                      SizedBox(width: 320, child: picture),
                      const SizedBox(width: 40),
                    ],
                    Expanded(child: info),
                  ],
                )
              : Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    ?picture,
                    Padding(padding: const EdgeInsets.all(20), child: info),
                  ],
                ),
        );
      },
    );
  }
}
