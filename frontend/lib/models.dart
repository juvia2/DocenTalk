import 'l10n/strings.dart';

typedef Json = Map<String, dynamic>;

String text(Object? value, [String fallback = '']) =>
    value?.toString() ?? fallback;
Json object(Object? value) =>
    value is Map ? Map<String, dynamic>.from(value) : {};
List<dynamic> items(Object? value) {
  if (value is List) return value;
  final map = object(value);
  final nested = map['items'] ?? map['data'];
  if (nested is List) return nested;
  throw const FormatException('목록 응답은 배열 또는 items/data 배열이어야 합니다.');
}

class Movement {
  const Movement({required this.id, required this.name});
  final String id, name;
  factory Movement.fromJson(Json j) => Movement(
    id: text(j['id']),
    name: _localized(text(j['name']), text(j['name_en'])).$1,
  );
}

/// (이름, 영어 표기). 영어 화면에서는 영어 표기를 이름으로 올리고 아래 줄은 비워 같은 이름이 두 번 보이지 않게 한다.
(String, String) _localized(String name, String english) =>
    isEnglish && english.isNotEmpty ? (english, '') : (name, english);

// 영어 표기와 원어 표기가 다른 서양 작가만 적는다 (대부분은 같다).
const _nativeNames = {'Rembrandt van Rijn': 'Rembrandt Harmenszoon van Rijn'};
// 한국 작가는 한국어 이름이 원어다. 국적 값으로 가린다.
const _koreanNationalities = {'조선', '고려', '한국', '대한민국'};
bool isKoreanNationality(String nationality) =>
    _koreanNationalities.contains(nationality);

/// (원어 이름, 아래 줄) — 아래 줄은 "영어 · 한국어"에서 위와 겹치는 표기를 뺀다.
(String, String) artistNames(
  String english,
  String korean, {
  bool koreanFirst = false,
}) {
  if (english.isEmpty || koreanFirst) {
    return (korean, english);
  }
  final native = _nativeNames[english] ?? english;
  return (
    native,
    [
      if (english != native) english,
      korean,
    ].where((e) => e.isNotEmpty).join(' · '),
  );
}

class Artist {
  const Artist({
    required this.id,
    required this.slug,
    required this.name,
    this.english = '',
    this.years = '',
    this.movementId = '',
    this.movement = '',
    this.summary = '',
    this.portrait = '',
    this.reason = '',
    this.nationality = '',
    this.summaryLang = 'ko',
  });
  (String, String) get names => artistNames(
    english,
    name,
    koreanFirst: isKoreanNationality(nationality),
  );
  final String id,
      slug,
      name,
      english,
      years,
      movementId,
      movement,
      summary,
      portrait,
      reason,
      nationality,
      summaryLang;
  factory Artist.fromJson(Json j) {
    final (name, english) = _localized(text(j['name']), text(j['name_en']));
    final movement = object(j['movement']);
    return Artist(
      id: text(j['id']),
      slug: text(j['slug']),
      name: name,
      english: english,
      nationality: text(j['nationality']),
      years: text(
        j['years'],
        '${j['birth_year'] ?? '?'}–${j['death_year'] ?? '?'}',
      ),
      movementId: text(j['movement_id']),
      movement: text(
        j['movement_name'],
        _localized(text(movement['name']), text(movement['name_en'])).$1,
      ),
      summary: text(j['summary']),
      summaryLang: text(j['summary_lang'], 'ko'),
      portrait: text(j['portrait_url']),
      reason: text(j['reason']),
    );
  }
}

Map<String, String> get _imageSources => {
  'wikimedia.org': tr.aImageWikimedia,
  'museum.go.kr': tr.aImageNationalMuseumKorea,
  'vangoghmuseum.nl': tr.aImageVanGoghMuseum,
  'rijksmuseum.nl': tr.aImageRijksmuseum,
  'artic.edu': tr.aImageArtInstituteChicago,
  'metmuseum.org': tr.aImageMet,
  'clevelandart.org': tr.aImageCleveland,
  'getty.edu': tr.aImageGetty,
  'staedelmuseum.de': tr.aImageStaedel,
};

class Artwork {
  const Artwork({
    required this.id,
    required this.slug,
    required this.title,
    required this.artistId,
    this.titleEn = '',
    this.artistName = '',
    this.artistEnglish = '',
    this.year = '',
    this.movementId = '',
    this.movement = '',
    this.image = '',
    this.description = '',
    this.medium = '',
    this.dimensions = '',
    this.collection = '',
    this.sourceUrl = '',
    this.imageLicense = '',
    this.asset = false,
    this.reason = '',
    this.isFeatured = false,
    this.viewCount = 0,
    this.imageAspectRatio,
    this.descriptionLang = 'ko',
  });
  final String id,
      slug,
      title,
      titleEn,
      artistId,
      artistName,
      artistEnglish,
      year,
      movementId,
      movement,
      image,
      description,
      medium,
      dimensions,
      collection,
      sourceUrl,
      imageLicense,
      reason,
      descriptionLang;
  final bool asset, isFeatured;
  final int viewCount;
  final double? imageAspectRatio;

  /// 이미지를 가져온 곳의 이름. 촬영자·크레디트는 [imageLicense]에 함께 적혀 있다.
  String get imageSource {
    final host = Uri.tryParse(sourceUrl)?.host ?? '';
    for (final e in _imageSources.entries) {
      if (host.endsWith(e.key)) return e.value;
    }
    return host;
  }

  factory Artwork.fromJson(Json j) {
    final artist = object(j['artist']);
    final movement = object(j['movement']);
    final (title, titleEn) = _localized(text(j['title']), text(j['title_en']));
    final (artistName, artistEnglish) = _localized(
      text(j['artist_name'], text(artist['name'])),
      text(j['artist_name_en'], text(artist['name_en'])),
    );
    return Artwork(
      id: text(j['id']),
      slug: text(j['slug']),
      title: title,
      titleEn: titleEn,
      artistId: text(j['artist_id'], text(artist['id'])),
      artistName: artistName,
      artistEnglish: artistEnglish,
      year: text(j['year_label'], text(j['year_start'])),
      movementId: text(j['movement_id']),
      movement: text(
        j['movement_name'],
        _localized(text(movement['name']), text(movement['name_en'])).$1,
      ),
      image: text(j['image_url']),
      description: text(j['description']),
      descriptionLang: text(j['description_lang'], 'ko'),
      medium: text(j['medium']),
      dimensions: text(j['dimensions']),
      collection: text(j['collection']),
      sourceUrl: text(j['image_source_url']),
      imageLicense: text(j['image_license']),
      asset: j['is_asset'] == true,
      reason: text(j['reason']),
      isFeatured: j['is_featured'] == true,
      viewCount: (j['view_count'] as num?)?.toInt() ?? 0,
      imageAspectRatio: (j['image_aspect_ratio'] as num?)?.toDouble(),
    );
  }
}

class CalendarDay {
  const CalendarDay({
    required this.date,
    required this.artworkCount,
    required this.totalViews,
    this.artwork,
  });
  final String date;
  final int artworkCount, totalViews;
  // Most recently viewed artwork that day, shown in the calendar cell.
  final Artwork? artwork;
  factory CalendarDay.fromJson(Json j) => CalendarDay(
    date: text(j['date']),
    artworkCount: (j['artwork_count'] as num?)?.toInt() ?? 0,
    totalViews: (j['total_views'] as num?)?.toInt() ?? 0,
    artwork: j['artwork'] is Map
        ? Artwork.fromJson(object(j['artwork']))
        : null,
  );
}

class BasisSource {
  const BasisSource({required this.name, required this.url});
  final String name, url;
  factory BasisSource.fromJson(Json j) =>
      BasisSource(name: text(j['source_name']), url: text(j['source_url']));
}

class Source {
  const Source({
    required this.id,
    required this.title,
    required this.name,
    required this.url,
    required this.type,
    this.license = '',
    this.basisSources = const [],
    this.paragraphs = const [],
  });
  final String id, title, name, url, type, license;
  final List<BasisSource> basisSources;
  // 1-based paragraphs of the answer this source supports.
  final List<int> paragraphs;
  String get typeLabel => switch (type) {
    'artist_bio' => tr.aSourceArtistBio,
    'artwork_commentary' => tr.aSourceCommentary,
    'artist_comparison' => tr.aSourceComparison,
    'art_history' => tr.aSourceArtHistory,
    _ => tr.aSourceOther,
  };
  factory Source.fromJson(Json j) => Source(
    id: text(j['document_id']),
    title: text(j['title']),
    name: text(j['source_name']),
    url: text(j['source_url']),
    type: text(j['doc_type']),
    license: text(j['license']),
    basisSources: j['basis_sources'] is List
        ? (j['basis_sources'] as List)
              .map((s) => BasisSource.fromJson(object(s)))
              .where((s) => s.name.isNotEmpty || s.url.isNotEmpty)
              .toList()
        : const [],
    paragraphs: j['paragraphs'] is List
        ? (j['paragraphs'] as List).whereType<int>().toList()
        : const [],
  );
}

/// Numbers, as shown on the source chips under an answer, of the sources
/// that support one paragraph of it.
List<int> sourceNumbers(List<Source> sources, int paragraph) => [
  for (var i = 0; i < sources.length; i++)
    if (sources[i].paragraphs.contains(paragraph)) i + 1,
];

/// The docent's offer to collect the artwork after repeated questions.
/// Nothing is saved until the member picks an option.
class CollectionSuggestion {
  const CollectionSuggestion({
    required this.kind,
    required this.message,
    required this.artworkId,
    this.collections = const [],
    this.name,
    this.artworkIds = const [],
    this.artworks = const [],
  });
  // add_artwork | create_from_views
  final String kind, message, artworkId;
  // add_artwork: (id, name) of the member's collections.
  final List<(String, String)> collections;
  // create_from_views: the new collection and the viewed artworks it would hold.
  final String? name;
  final List<String> artworkIds;
  final List<Artwork> artworks;
  bool get createsCollection => kind == 'create_from_views';
  factory CollectionSuggestion.fromJson(Json j) {
    final proposal = j['proposal'] == null ? null : object(j['proposal']);
    return CollectionSuggestion(
      kind: text(j['kind']),
      message: text(j['message']),
      artworkId: text(j['artwork_id']),
      collections: [
        for (final c in items(j['collections'] ?? []))
          (text(object(c)['id']), text(object(c)['name'])),
      ],
      name: proposal?['name'] as String?,
      artworkIds: items(proposal?['artwork_ids'] ?? []).map(text).toList(),
      artworks: items(
        j['artworks'] ?? [],
      ).map((a) => Artwork.fromJson(object(a))).toList(),
    );
  }
}

/// One verified answer sentence with the server signature that lets
/// `/api/tts` read it aloud.
class SpokenSentence {
  const SpokenSentence(this.text, this.lang, this.sig, [this.paragraph = 1]);
  final String text, lang, sig;
  // 1-based paragraph of the answer this sentence belongs to.
  final int paragraph;
  factory SpokenSentence.fromJson(Json j) => SpokenSentence(
    j['text'] as String? ?? '',
    j['lang'] as String? ?? '',
    j['sig'] as String? ?? '',
    j['paragraph'] is int ? j['paragraph'] as int : 1,
  );
  Json toJson() => {
    'text': text,
    'lang': lang,
    'sig': sig,
    'paragraph': paragraph,
  };
}

List<SpokenSentence> _speech(Object? value) => value == null
    ? const []
    : items(value).map((s) => SpokenSentence.fromJson(object(s))).toList();

class ChatTurn {
  const ChatTurn(
    this.role,
    this.content, {
    this.sources = const [],
    this.refused = false,
    this.suggestion,
    this.speech = const [],
  });
  final String role, content;
  final List<Source> sources;
  final bool refused;
  final List<SpokenSentence> speech;
  // Shown under the latest answer only; never restored from saved history.
  final CollectionSuggestion? suggestion;
  factory ChatTurn.fromJson(Json j) {
    final role = text(j['role']);
    if ((role != 'user' && role != 'assistant') ||
        j['content'] is! String ||
        (j['content'] as String).isEmpty) {
      throw const FormatException('저장된 대화 형식을 확인해 주세요.');
    }
    return ChatTurn(
      role,
      j['content'] as String,
      refused: j['refused'] == true,
      sources: items(
        j['sources'],
      ).map((s) => Source.fromJson(object(s))).toList(),
      speech: _speech(j['speech']),
    );
  }
  Json toHistory() => {
    'role': role,
    'content': String.fromCharCodes(content.runes.take(4000)),
  };
}

class ChatSummary {
  const ChatSummary({
    required this.artwork,
    required this.lastMessage,
    required this.updatedAt,
  });
  final Artwork artwork;
  final String lastMessage;
  final DateTime updatedAt;
  factory ChatSummary.fromJson(Json j) => ChatSummary(
    artwork: Artwork.fromJson(object(j['artwork'])),
    lastMessage: text(j['last_message']),
    updatedAt: DateTime.parse(text(j['updated_at'])),
  );
  String get dateLabel {
    final seoul = updatedAt.toUtc().add(const Duration(hours: 9));
    return '${dateKey(seoul)} ${seoul.hour.toString().padLeft(2, '0')}:${seoul.minute.toString().padLeft(2, '0')}';
  }
}

class ChatReply {
  const ChatReply(
    this.answer,
    this.refused,
    this.sources, [
    this.suggestion,
    this.speech = const [],
  ]);
  final String answer;
  final bool refused;
  final List<Source> sources;
  final CollectionSuggestion? suggestion;
  final List<SpokenSentence> speech;
  factory ChatReply.fromJson(Json j) {
    if (j['answer'] is! String ||
        j['refused'] is! bool ||
        j['sources'] is! List) {
      throw const FormatException(
        '도슨트 응답의 answer/refused/sources 형식을 확인해 주세요.',
      );
    }
    return ChatReply(
      j['answer'],
      j['refused'],
      (j['sources'] as List).map((s) => Source.fromJson(object(s))).toList(),
      j['suggestion'] == null
          ? null
          : CollectionSuggestion.fromJson(object(j['suggestion'])),
      _speech(j['speech']),
    );
  }
}

String seoulDate([DateTime? now]) {
  final day = (now ?? DateTime.now()).toUtc().add(const Duration(hours: 9));
  return '${day.year}-${day.month.toString().padLeft(2, '0')}-${day.day.toString().padLeft(2, '0')}';
}

String dateKey(DateTime date) =>
    '${date.year}-${date.month.toString().padLeft(2, '0')}-${date.day.toString().padLeft(2, '0')}';
