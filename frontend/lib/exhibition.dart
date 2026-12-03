import 'models.dart';

/// An artwork in an exhibition. [onView] is false while a rotating work is
/// not hanging today; the dates are empty when it hangs for the whole run.
class ExhibitionArtwork {
  const ExhibitionArtwork(
    this.art,
    this.onView,
    this.showFrom,
    this.showUntil, {
    this.isPromo = false,
    this.unlocked = false,
  });
  final Artwork art;
  final bool onView;
  final String showFrom, showUntil;
  // Shown outside the venue too. Everything else opens only on site.
  final bool isPromo;
  // Only the single-artwork response says this; while false the description
  // is a short introduction and the docent stays closed.
  final bool unlocked;
  factory ExhibitionArtwork.fromJson(Json j) => ExhibitionArtwork(
    Artwork.fromJson(j),
    j['on_view'] != false,
    text(j['show_from']),
    text(j['show_until']),
    isPromo: j['is_promo'] == true,
    unlocked: j['unlocked'] == true,
  );
}

/// An exhibition open today. [artworks] is in viewing order and is only
/// filled by the detail request: promo works while locked, every work once
/// the visitor's location was confirmed at the venue ([unlocked]).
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
    this.organizer = '',
    this.posterUrl = '',
    this.posterCredit = '',
    this.reviewCount = 0,
    this.artworks = const [],
    this.promoArtworks = const [],
    this.unlocked = false,
  });
  final String slug, title, venue, startDate, endDate, summary, officialUrl;
  final bool isSample;
  // Poster fields are empty until the organizer allows one; the banner then
  // shows the first promo work instead.
  final String organizer, posterUrl, posterCredit;
  final int reviewCount;
  final List<ExhibitionArtwork> artworks, promoArtworks;
  final bool unlocked;
  factory Exhibition.fromJson(Json j) => Exhibition(
    slug: text(j['slug']),
    title: text(j['title']),
    venue: text(j['venue_name']),
    startDate: text(j['start_date']),
    endDate: text(j['end_date']),
    summary: text(j['summary']),
    officialUrl: text(j['official_url']),
    isSample: j['is_sample'] == true,
    organizer: text(j['organizer']),
    posterUrl: text(j['poster_url']),
    posterCredit: text(j['poster_credit']),
    reviewCount: (j['review_count'] as num?)?.toInt() ?? 0,
    // List cards carry no artworks; only the detail response does.
    artworks: items(
      j['artworks'] ?? const [],
    ).map((a) => ExhibitionArtwork.fromJson(object(a))).toList(),
    promoArtworks: items(
      j['promo_artworks'] ?? const [],
    ).map((a) => ExhibitionArtwork.fromJson(object(a))).toList(),
    unlocked: j['unlocked'] == true,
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

/// What the main DB keeps of an exhibition, so it answers after it closed.
class ExhibitionRecord {
  const ExhibitionRecord({
    required this.slug,
    required this.title,
    required this.organizer,
    required this.venueName,
    required this.startDate,
    required this.endDate,
    required this.reviewCount,
  });
  final String slug, title, organizer, venueName, startDate, endDate;
  final int reviewCount;
  factory ExhibitionRecord.fromJson(Json j) => ExhibitionRecord(
    slug: text(j['slug']),
    title: text(j['title']),
    organizer: text(j['organizer']),
    venueName: text(j['venue_name']),
    startDate: text(j['start_date']),
    endDate: text(j['end_date']),
    reviewCount: (j['review_count'] as num?)?.toInt() ?? 0,
  );
}

class ExhibitionReview {
  const ExhibitionReview({
    required this.id,
    required this.authorNickname,
    required this.authorPublicId,
    required this.content,
    required this.createdAt,
    required this.edited,
  });
  final int id;
  final String authorNickname, authorPublicId, content, createdAt;
  final bool edited;
  factory ExhibitionReview.fromJson(Json j) => ExhibitionReview(
    id: (j['id'] as num?)?.toInt() ?? 0,
    authorNickname: text(j['author_nickname']),
    authorPublicId: text(j['author_public_id']),
    content: text(j['content']),
    createdAt: text(j['created_at']),
    edited: j['edited'] == true,
  );
}

/// Newest first; pass [nextCursor] as `beforeId` for the next page.
class ExhibitionReviewPage {
  const ExhibitionReviewPage(this.items, this.nextCursor);
  final List<ExhibitionReview> items;
  final int? nextCursor;
  factory ExhibitionReviewPage.fromJson(Json j) => ExhibitionReviewPage(
    // The field shadows the items() helper here.
    [
      for (final v in j['items'] as List? ?? const [])
        ExhibitionReview.fromJson(object(v)),
    ],
    int.tryParse(text(j['next_cursor'])),
  );
}

/// My review and whether I may write one. [reason] is `guest`, `not_visited`
/// or `expired` while [canWrite] is false.
class MyExhibitionReview {
  const MyExhibitionReview(this.review, this.canWrite, this.reason);
  final ExhibitionReview? review;
  final bool canWrite;
  final String? reason;
  factory MyExhibitionReview.fromJson(Json j) => MyExhibitionReview(
    j['review'] == null ? null : ExhibitionReview.fromJson(object(j['review'])),
    j['can_write'] == true,
    j['reason']?.toString(),
  );
}

/// One exhibition I visited, on its latest visit day.
class ExhibitionVisit {
  const ExhibitionVisit({
    required this.slug,
    required this.title,
    required this.venueName,
    required this.visitedOn,
    required this.hasReview,
  });
  final String slug, title, venueName, visitedOn;
  final bool hasReview;
  factory ExhibitionVisit.fromJson(Json j) => ExhibitionVisit(
    slug: text(j['slug']),
    title: text(j['title']),
    venueName: text(j['venue_name']),
    visitedOn: text(j['visited_on']),
    hasReview: j['has_review'] == true,
  );
}
