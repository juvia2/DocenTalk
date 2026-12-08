import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import '../api/artlog_api.dart';
import '../exhibition.dart';
import '../l10n/strings.dart';
import '../ui/design.dart';
import '../ui/docent_chat.dart';
import 'exhibition_page.dart';

/// One work of a partner exhibition. Away from the venue a promo work shows
/// its image, basic facts and a short introduction; the full commentary and
/// the docent open with the on-site pass. Exhibition works keep no likes,
/// diary entries, collections or chat history.
class ExhibitionArtworkPage extends StatefulWidget {
  const ExhibitionArtworkPage({
    super.key,
    required this.slug,
    required this.id,
  });
  final String slug, id;
  @override
  State<ExhibitionArtworkPage> createState() => _ExhibitionArtworkPageState();
}

class _ExhibitionArtworkPageState extends State<ExhibitionArtworkPage> {
  Future<ExhibitionArtwork>? request;
  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    request ??= ArtlogScope.of(
      context,
    ).api.exhibitionArtwork(widget.slug, widget.id);
  }

  void _toExhibition() => context.go(exhibitionPath(widget.slug));

  @override
  Widget build(BuildContext context) => PageWidth(
    vertical: 40,
    child: FutureBuilder<ExhibitionArtwork>(
      future: request,
      builder: (context, snap) {
        if (snap.hasError) {
          final status = switch (snap.error) {
            ApiException(:final status) => status,
            _ => null,
          };
          return EmptyView(
            switch (status) {
              403 => tr.dArtworkVenueOnly,
              404 => tr.dArtworkNotFound,
              _ => tr.dArtworkLoadFailed,
            },
            description: status == 403 ? tr.dArtworkVenueOnlyDetail : '',
            action: ArtButton(tr.dArtworkToGuide, onTap: _toExhibition),
          );
        }
        final item = snap.data;
        if (item == null) {
          return const Padding(
            padding: EdgeInsets.symmetric(vertical: 80),
            child: Center(child: CircularProgressIndicator()),
          );
        }
        final art = item.art;
        final facts = [
          (tr.dArtworkMedium, art.medium),
          (tr.dArtworkSize, art.dimensions),
          (tr.dArtworkHeldBy, art.collection),
          (tr.dArtworkImageSource, art.imageSource),
          (tr.dArtworkImageLicense, art.imageLicense),
        ].where((f) => f.$2.isNotEmpty);
        final left = Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            SizedBox(
              height: compact(context) ? 320 : 460,
              width: double.infinity,
              child: ArtImage(art.image, fit: BoxFit.contain, label: art.title),
            ),
            const SizedBox(height: 24),
            Text(
              art.title,
              style: serif(compact(context) ? 26 : 32, height: 1.3),
            ),
            const SizedBox(height: 8),
            Text(
              [
                art.artistName,
                art.year,
              ].where((v) => v.isNotEmpty).join(' · '),
              style: sans(14, color: muted),
            ),
            const SizedBox(height: 20),
            for (final f in facts)
              Padding(
                padding: const EdgeInsets.only(bottom: 6),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    SizedBox(
                      width: 80,
                      child: Text(f.$1, style: sans(11, color: muted)),
                    ),
                    Expanded(child: Text(f.$2, style: sans(12))),
                  ],
                ),
              ),
            if (art.description.isNotEmpty) ...[
              const SizedBox(height: 16),
              Text(keepWords(art.description), style: sans(14, height: 1.9)),
            ],
            if (art.sourceUrl.isNotEmpty)
              TextButton(
                onPressed: () => openSource(context, art.sourceUrl),
                child: Text(tr.dArtworkOriginal),
              ),
          ],
        );
        final right = item.unlocked
            ? DocentChat(art, key: ValueKey(art.id), exhibition: widget.slug)
            : Container(
                key: const ValueKey('exhibition-artwork-locked'),
                padding: const EdgeInsets.all(20),
                decoration: BoxDecoration(
                  border: Border.all(color: museumLine),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(tr.dArtworkLockedBody, style: serif(17, height: 1.5)),
                    const SizedBox(height: 16),
                    ArtButton(
                      tr.dArtworkToGuide,
                      outline: true,
                      onTap: _toExhibition,
                    ),
                  ],
                ),
              );
        return Column(
          key: const ValueKey('exhibition-artwork-content'),
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            TextButton(
              onPressed: _toExhibition,
              child: Text(tr.dArtworkBackToGuide, style: sans(12, color: muted)),
            ),
            const SizedBox(height: 16),
            LayoutBuilder(
              builder: (context, c) => c.maxWidth > 800
                  ? Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Expanded(child: left),
                        const SizedBox(width: 38),
                        Expanded(child: right),
                      ],
                    )
                  : Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [left, const SizedBox(height: 32), right],
                    ),
            ),
          ],
        );
      },
    ),
  );
}
