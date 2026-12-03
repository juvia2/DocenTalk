import 'models.dart';

/// An artwork in an exhibition. [onView] is false while a rotating work is
/// not hanging today; the dates are empty when it hangs for the whole run.
class ExhibitionArtwork {
  const ExhibitionArtwork(this.art, this.onView, this.showFrom, this.showUntil);
  final Artwork art;
  final bool onView;
  final String showFrom, showUntil;
  factory ExhibitionArtwork.fromJson(Json j) => ExhibitionArtwork(
    Artwork.fromJson(j),
    j['on_view'] != false,
    text(j['show_from']),
    text(j['show_until']),
  );
}

/// An exhibition open today. [artworks] is in viewing order and is only
/// filled by the detail request.
class Exhibition {
  const Exhibition({
    required this.slug,
    required this.title,
    required this.venue,
    required this.startDate,
    required this.endDate,
    required this.summary,
    required this.officialUrl,
    required this.isSample,
    this.artworks = const [],
  });
  final String slug, title, venue, startDate, endDate, summary, officialUrl;
  final bool isSample;
  final List<ExhibitionArtwork> artworks;
  factory Exhibition.fromJson(Json j) => Exhibition(
    slug: text(j['slug']),
    title: text(j['title']),
    venue: text(j['venue_name']),
    startDate: text(j['start_date']),
    endDate: text(j['end_date']),
    summary: text(j['summary']),
    officialUrl: text(j['official_url']),
    isSample: j['is_sample'] == true,
    // List cards carry no artworks; only the detail response does.
    artworks: items(
      j['artworks'] ?? const [],
    ).map((a) => ExhibitionArtwork.fromJson(object(a))).toList(),
  );
}

/// A holding museum and how many of its works have commentary here.
class Museum {
  const Museum(this.name, this.nameOriginal, this.artworkCount);
  final String name;
  // English or native name; empty when the Korean name is the original.
  final String nameOriginal;
  final int artworkCount;
  factory Museum.fromJson(Json j) => Museum(
    text(j['name']),
    text(j['name_original']),
    (j['artwork_count'] as num?)?.toInt() ?? 0,
  );
}
