import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';
import 'package:http/http.dart' as http;
import '../models.dart';
import '../diary.dart';
import '../exhibition.dart';
import '../exhibition_access.dart';
import '../l10n/strings.dart';
import '../mypage.dart';
import '../member_profile.dart';
import '../social.dart';

class ApiException implements Exception {
  const ApiException(this.message, {this.status});
  final String message;
  final int? status;
  @override
  String toString() => message;
}

// Paths and response shapes follow docs/api.md.
class ArtlogApi {
  ArtlogApi({required String baseUrl, http.Client? client})
    : _base = Uri.parse(baseUrl.isEmpty ? Uri.base.origin : baseUrl),
      _client = client ?? http.Client();
  final Uri _base;
  final http.Client _client;
  String? token;
  void Function()? onUnauthorized;
  Future<String?> Function(bool forceRefresh)? tokenProvider;
  int _sessionRevision = 0;
  void invalidateSession() {
    ++_sessionRevision;
    token = null;
  }

  Uri uri(String path, [Map<String, String>? query]) {
    var prefix = _base.path.replaceAll(RegExp(r'/+$'), '');
    if (prefix.endsWith('/api')) {
      prefix = prefix.substring(0, prefix.length - 4);
    }
    // 한국어 요청 주소는 그대로 두고, 영어일 때만 lang 을 붙인다.
    final params = {...?query, if (isEnglish) 'lang': 'en'};
    return _base
        .replace(
          path: '$prefix/api/$path',
          queryParameters: params.isEmpty ? null : params,
        )
        .removeFragment();
  }

  Future<dynamic> _request(
    String method,
    String path, {
    Json? body,
    Map<String, String>? query,
    Map<String, String>? headers,
    bool authenticated = false,
    bool retryAuthentication = true,
    bool sessionBound = false,
    int? expectedSessionRevision,
  }) async {
    final revision = expectedSessionRevision ?? _sessionRevision;
    void checkSession() {
      if ((authenticated || sessionBound) && revision != _sessionRevision) {
        throw ApiException(tr.aApiSessionChanged, status: 401);
      }
    }

    checkSession();
    final accessToken = tokenProvider == null
        ? token
        : await tokenProvider!(false);
    checkSession();
    if (authenticated && accessToken == null) {
      throw ApiException(tr.aApiLoginRequired, status: 401);
    }
    final request = http.Request(method, uri(path, query));
    request.headers['Accept'] = 'application/json';
    if (headers != null) request.headers.addAll(headers);
    if (accessToken != null) {
      request.headers['Authorization'] = 'Bearer $accessToken';
    }
    if (body != null) {
      request.headers['Content-Type'] = 'application/json';
      request.body = jsonEncode(body);
    }
    try {
      final response = await _client
          .send(request)
          .then(http.Response.fromStream)
          .timeout(const Duration(seconds: 45));
      checkSession();
      if (response.statusCode < 200 || response.statusCode >= 300) {
        if (response.statusCode == 401) {
          if (tokenProvider != null &&
              accessToken != null &&
              retryAuthentication) {
            await tokenProvider!(true);
            checkSession();
            return await _request(
              method,
              path,
              body: body,
              query: query,
              headers: headers,
              authenticated: authenticated,
              retryAuthentication: false,
              sessionBound: sessionBound,
              expectedSessionRevision: revision,
            );
          }
          token = null;
          onUnauthorized?.call();
        }
        if (response.statusCode == 409) {
          final detail = object(
            jsonDecode(utf8.decode(response.bodyBytes)),
          )['detail'];
          // 한도 안내는 서버 문구를 그대로 보인다 (backend app/i18n.py 의 앞부분과 같아야 한다).
          const limitMessages = [
            '컬렉션은 ',
            '컬렉션에는 ',
            'Collections are limited ',
            'A collection can hold ',
          ];
          if (detail is String && limitMessages.any(detail.startsWith)) {
            throw ApiException(detail, status: 409);
          }
        }
        throw ApiException(switch (response.statusCode) {
          401 => tr.aApiSessionExpired,
          403 => tr.aApiForbidden,
          404 => tr.aApiNotFound,
          409 => tr.aApiConflict,
          422 => tr.aApiInvalidInput,
          429 => tr.aApiTooManyRequests,
          501 => tr.aApiNotReady,
          503 => tr.aApiUnavailable,
          _ => tr.aApiLoadFailed,
        }, status: response.statusCode);
      }
      if (response.bodyBytes.isEmpty || response.statusCode == 204) return null;
      return jsonDecode(utf8.decode(response.bodyBytes));
    } on TimeoutException {
      throw ApiException(tr.aApiTimeout);
    } on http.ClientException {
      throw ApiException(tr.aApiNoConnection);
    } on FormatException {
      throw ApiException(tr.aApiBadResponse);
    }
  }

  Future<List<Movement>> movements() async => items(
    await _request('GET', 'movements'),
  ).map((j) => Movement.fromJson(object(j))).toList();
  Future<List<Artist>> artists({String? movementId}) async => items(
    await _request(
      'GET',
      'artists',
      query: movementId == null ? null : {'movement_id': movementId},
    ),
  ).map((j) => Artist.fromJson(object(j))).toList();
  Future<Artist> artist(String id) async => Artist.fromJson(
    object(await _request('GET', 'artists/${Uri.encodeComponent(id)}')),
  );
  Future<List<Artwork>> artworks({
    String? artistId,
    String? movementId,
    String? collection,
  }) async {
    final query = <String, String>{};
    if (collection != null) {
      query['collection'] = collection;
    }
    if (artistId != null) {
      query['artist_id'] = artistId;
    }
    if (movementId != null) {
      query['movement_id'] = movementId;
    }
    return items(
      await _request('GET', 'artworks', query: query),
    ).map((j) => Artwork.fromJson(object(j))).toList();
  }

  Future<List<Museum>> museums() async => items(
    await _request('GET', 'museums'),
  ).map((j) => Museum.fromJson(object(j))).toList();
  // Partner exhibitions live under x/<slug>. The server shows promo works to
  // everyone and the rest only with the on-site pass kept by ExhibitionAccess.
  Map<String, String>? _passHeader(String slug) {
    final pass = ExhibitionAccess.passFor(slug);
    return pass == null ? null : {'X-Exhibition-Pass': pass};
  }

  Future<dynamic> _exhibitionRequest(
    String method,
    String slug,
    String path, {
    Json? body,
  }) async {
    try {
      return await _request(
        method,
        'x/${Uri.encodeComponent(slug)}$path',
        body: body,
        headers: _passHeader(slug),
      );
    } on ApiException catch (e) {
      // An expired or rejected pass is useless; drop it so the page locks.
      if (e.status == 403) ExhibitionAccess.clear(slug);
      rethrow;
    }
  }

  // Exhibition images come from the API server and are checked there, so an
  // <img> needs an absolute address and carries the pass in the query.
  Json _exhibitionImages(String slug, Json j) {
    final pass = ExhibitionAccess.passFor(slug);
    Json fix(Json a, [String key = 'image_url']) {
      final raw = a[key];
      if (raw is! String || !raw.startsWith('/api/')) return a;
      return {
        ...a,
        key: uri(
          raw.substring(5),
          pass == null ? null : {'pass': pass},
        ).toString(),
      };
    }

    List<dynamic> list(dynamic v) =>
        items(v ?? const []).map((a) => fix(object(a))).toList();
    return {
      // The poster is public; the pass in its query is simply ignored.
      ...fix(fix(j), 'poster_url'),
      if (j['artworks'] != null) 'artworks': list(j['artworks']),
      if (j['promo_artworks'] != null)
        'promo_artworks': list(j['promo_artworks']),
    };
  }

  Future<List<Exhibition>> exhibitions() async =>
      items(await _request('GET', 'exhibitions')).map((j) {
        final card = object(j);
        return Exhibition.fromJson(_exhibitionImages(text(card['slug']), card));
      }).toList();
  Future<Exhibition> exhibition(String slug) async => Exhibition.fromJson(
    _exhibitionImages(slug, object(await _exhibitionRequest('GET', slug, ''))),
  );

  /// Sends the visitor's position; inside the venue the server answers with a
  /// pass. Outside it answers 403. Needs a guest or member token (401
  /// without), which the caller makes sure of with ensureVisitor().
  Future<String> enterExhibition(
    String slug, {
    required double lat,
    required double lng,
    required double accuracy,
  }) async => text(
    object(
      await _exhibitionRequest(
        'POST',
        slug,
        '/enter',
        body: {'lat': lat, 'lng': lng, 'accuracy': accuracy},
      ),
    )['pass'],
  );

  /// For the host's reviewers away from the venue: the private code from their
  /// link buys a pass without a location check. 403 means a wrong code, 404
  /// that the server has no review code set.
  Future<String> reviewEnterExhibition(String slug, String code) async => text(
    object(
      await _exhibitionRequest(
        'POST',
        slug,
        '/review-enter',
        body: {'code': code},
      ),
    )['pass'],
  );

  Future<ExhibitionArtwork> exhibitionArtwork(String slug, String id) async =>
      ExhibitionArtwork.fromJson(
        _exhibitionImages(
          slug,
          object(
            await _exhibitionRequest(
              'GET',
              slug,
              '/artworks/${Uri.encodeComponent(id)}',
            ),
          ),
        ),
      );
  Future<Artwork> artwork(String id) async => Artwork.fromJson(
    object(await _request('GET', 'artworks/${Uri.encodeComponent(id)}')),
  );

  // Exhibition records and reviews live in the main DB, so they answer after
  // the exhibition closed. Guests pass the token but are not members.
  String _record(String slug) => 'exhibitions/${Uri.encodeComponent(slug)}';
  Future<ExhibitionRecord> exhibitionRecord(String slug) async =>
      ExhibitionRecord.fromJson(object(await _request('GET', _record(slug))));
  Future<ExhibitionReviewPage> exhibitionReviews(
    String slug, {
    int? beforeId,
  }) async => ExhibitionReviewPage.fromJson(
    object(
      await _request(
        'GET',
        '${_record(slug)}/reviews',
        query: {'limit': '12', 'before_id': ?beforeId?.toString()},
      ),
    ),
  );
  Future<MyExhibitionReview> myExhibitionReview(String slug) async =>
      MyExhibitionReview.fromJson(
        object(
          await _request(
            'GET',
            '${_record(slug)}/reviews/me',
            authenticated: true,
          ),
        ),
      );
  Future<ExhibitionReview> saveExhibitionReview(
    String slug,
    String content,
  ) async => ExhibitionReview.fromJson(
    object(
      await _request(
        'PUT',
        '${_record(slug)}/reviews/me',
        authenticated: true,
        body: {'content': content},
      ),
    ),
  );
  Future<void> deleteExhibitionReview(String slug) async {
    await _request(
      'DELETE',
      '${_record(slug)}/reviews/me',
      authenticated: true,
    );
  }

  Future<List<ExhibitionVisit>> exhibitionVisits() async => items(
    await _request('GET', 'me/exhibition-visits', authenticated: true),
  ).map((v) => ExhibitionVisit.fromJson(object(v))).toList();

  /// Asked with the guest's token before signing in to an existing account.
  Future<String> guestTransferCode() async => text(
    object(
      await _request('POST', 'me/guest-transfer', authenticated: true),
    )['code'],
  );
  Future<void> claimGuestTransfer(String code) async {
    await _request(
      'POST',
      'me/guest-transfer/claim',
      authenticated: true,
      body: {'code': code},
    );
  }

  Future<ChatReply> chat(
    String id,
    String question,
    List<ChatTurn> history, {
    String style = 'standard',
  }) async {
    if (question.trim().isEmpty || question.runes.length > 500) {
      throw ApiException(tr.aApiQuestionLength, status: 422);
    }
    final previous = history.length > 12
        ? history.sublist(history.length - 12)
        : history;
    return ChatReply.fromJson(
      object(
        await _request(
          'POST',
          'artworks/${Uri.encodeComponent(id)}/chat',
          sessionBound: true,
          body: {
            'question': question,
            'history': previous.map((h) => h.toHistory()).toList(),
            'explanation_style': style,
          },
        ),
      ),
    );
  }

  /// Read the project's POST SSE endpoint without buffering the response body.
  /// `onSentence` receives each verified answer sentence as it completes.
  Future<ChatReply> chatStream(
    String id,
    String question,
    List<ChatTurn> history, {
    required Future<void> Function(SpokenSentence) onSentence,
    String style = 'standard',
    // Slug of a partner exhibition: the question goes to that exhibition's
    // docent with the on-site pass, and nothing is saved.
    String? exhibition,
  }) => _chatStream(
    id,
    question,
    history,
    onSentence: onSentence,
    style: style,
    exhibition: exhibition,
    revision: _sessionRevision,
  );

  Future<ChatReply> _chatStream(
    String id,
    String question,
    List<ChatTurn> history, {
    required Future<void> Function(SpokenSentence) onSentence,
    required int revision,
    String style = 'standard',
    String? exhibition,
    bool retryAuthentication = true,
  }) async {
    if (question.trim().isEmpty || question.runes.length > 500) {
      throw ApiException(tr.aApiQuestionLength, status: 422);
    }
    void checkSession() {
      if (revision != _sessionRevision) {
        throw ApiException(tr.aApiSessionChanged, status: 401);
      }
    }

    checkSession();
    final accessToken = tokenProvider == null
        ? token
        : await tokenProvider!(false);
    checkSession();
    final previous = history.length > 12
        ? history.sublist(history.length - 12)
        : history;
    final request = http.Request(
      'POST',
      uri(
        '${exhibition == null ? '' : 'x/${Uri.encodeComponent(exhibition)}/'}'
        'artworks/${Uri.encodeComponent(id)}/chat/stream',
      ),
    );
    request.headers['Accept'] = 'text/event-stream';
    request.headers['Content-Type'] = 'application/json';
    if (exhibition != null) {
      request.headers.addAll(_passHeader(exhibition) ?? const {});
    }
    if (accessToken != null) {
      request.headers['Authorization'] = 'Bearer $accessToken';
    }
    request.body = jsonEncode({
      'question': question,
      'history': previous.map((h) => h.toHistory()).toList(),
      'explanation_style': style,
    });

    try {
      final response = await _client
          .send(request)
          .timeout(const Duration(seconds: 45));
      checkSession();
      if (response.statusCode == 401 &&
          tokenProvider != null &&
          accessToken != null &&
          retryAuthentication) {
        await response.stream.drain<void>().timeout(
          const Duration(seconds: 45),
        );
        await tokenProvider!(true);
        checkSession();
        return await _chatStream(
          id,
          question,
          history,
          onSentence: onSentence,
          style: style,
          exhibition: exhibition,
          revision: revision,
          retryAuthentication: false,
        );
      }
      if (response.statusCode < 200 || response.statusCode >= 300) {
        await response.stream.drain<void>().timeout(
          const Duration(seconds: 45),
        );
        checkSession();
        // Only an unsupported endpoint can safely fall back. Never replay a
        // generation that has started or failed midway: it may already be saved.
        if (exhibition != null && response.statusCode == 403) {
          // The pass expired (or was never valid): lock the guide again.
          ExhibitionAccess.clear(exhibition);
          throw ApiException(tr.aApiVenueCheckAgain, status: 403);
        }
        // Exhibitions have no non-streaming endpoint to fall back to.
        if (exhibition == null &&
            {404, 405, 501}.contains(response.statusCode)) {
          return ChatReply.fromJson(
            object(
              await _request(
                'POST',
                'artworks/${Uri.encodeComponent(id)}/chat',
                sessionBound: true,
                expectedSessionRevision: revision,
                retryAuthentication: retryAuthentication,
                body: {
                  'question': question,
                  'history': previous.map((h) => h.toHistory()).toList(),
                  'explanation_style': style,
                },
              ),
            ),
          );
        }
        if (response.statusCode == 401) onUnauthorized?.call();
        throw ApiException(switch (response.statusCode) {
          401 => tr.aApiSessionExpired,
          404 => tr.aApiArtworkNotFound,
          422 => tr.aApiQuestionLength,
          429 => tr.aApiTooManyRequests,
          503 => tr.aApiAiUnavailable,
          _ => tr.aApiAnswerFailed,
        }, status: response.statusCode);
      }
      if (!(response.headers['content-type']?.contains('text/event-stream') ??
          false)) {
        throw ApiException(tr.aApiBadStream);
      }

      String event = 'message';
      final data = <String>[];
      ChatReply? reply;
      Future<void> dispatch() async {
        if (data.isEmpty) return;
        final payload = jsonDecode(data.join('\n'));
        if (event == 'sentence') {
          await onSentence(SpokenSentence.fromJson(object(payload)));
        } else if (event == 'done') {
          reply = ChatReply.fromJson(object(payload));
        } else if (event == 'error') {
          throw ApiException(
            object(payload)['message'] as String? ?? tr.aApiAiStopped,
          );
        }
      }

      await for (final line
          in response.stream
              .transform(utf8.decoder)
              .transform(const LineSplitter())
              .timeout(const Duration(seconds: 45))) {
        checkSession();
        if (line.isEmpty) {
          await dispatch();
          event = 'message';
          data.clear();
          if (reply != null) break;
        } else if (line.startsWith('event:')) {
          event = line.substring(6).trim();
        } else if (line.startsWith('data:')) {
          data.add(line.substring(5).trimLeft());
        }
      }
      if (data.isNotEmpty) await dispatch();
      checkSession();
      if (reply == null) throw ApiException(tr.aApiStreamCut);
      return reply!;
    } on TimeoutException {
      throw ApiException(tr.aApiTimeout);
    } on http.ClientException {
      throw ApiException(tr.aApiNoConnection);
    } on FormatException {
      throw ApiException(tr.aApiBadChatResponse);
    }
  }

  /// Server-voice MP3 for one signed sentence. Any non-200 (403 bad
  /// signature, 429 daily quota, 503 not configured, ...) keeps its status so
  /// the reader can fall back to the device voice.
  Future<Uint8List> synthesize(SpokenSentence s, String voice) async {
    final http.Response response;
    try {
      response = await _client
          .post(
            uri('tts'),
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode({...s.toJson(), 'voice': voice}),
          )
          .timeout(const Duration(seconds: 45));
    } on TimeoutException {
      throw ApiException(tr.aApiTimeout);
    } on http.ClientException {
      throw ApiException(tr.aApiNoConnection);
    }
    if (response.statusCode != 200) {
      throw ApiException(tr.aApiLoadFailed, status: response.statusCode);
    }
    return response.bodyBytes;
  }

  Future<List<ChatTurn>> chatMessages(String id) async => items(
    await _request(
      'GET',
      'artworks/${Uri.encodeComponent(id)}/chat/messages',
      authenticated: true,
    ),
  ).map((j) => ChatTurn.fromJson(object(j))).toList();

  Future<void> resetChat(String id) async {
    await _request(
      'DELETE',
      'artworks/${Uri.encodeComponent(id)}/chat',
      authenticated: true,
    );
  }

  Future<List<ChatSummary>> chats() async => items(
    await _request('GET', 'me/chats', authenticated: true),
  ).map((j) => ChatSummary.fromJson(object(j))).toList();

  Future<void> like(String id, bool enabled) async {
    await _request(
      enabled ? 'PUT' : 'DELETE',
      'artworks/${Uri.encodeComponent(id)}/like',
      authenticated: true,
    );
  }

  Future<void> follow(String id, bool enabled) async {
    await _request(
      enabled ? 'PUT' : 'DELETE',
      'artists/${Uri.encodeComponent(id)}/follow',
      authenticated: true,
    );
  }

  Future<List<Artwork>> likes() async => items(
    await _request('GET', 'me/likes', authenticated: true),
  ).map((j) => Artwork.fromJson(object(j))).toList();
  Future<List<Artist>> follows() async => items(
    await _request('GET', 'me/follows', authenticated: true),
  ).map((j) => Artist.fromJson(object(j))).toList();
  Future<void> view(String id) async {
    await _request(
      'POST',
      'artworks/${Uri.encodeComponent(id)}/views',
      authenticated: true,
    );
  }

  Future<List<Artwork>> similar(String id) async => items(
    await _request('GET', 'artworks/${Uri.encodeComponent(id)}/similar'),
  ).map((j) => Artwork.fromJson(object(j))).toList();
  Future<List<Artwork>> recommendedArtworks() async => items(
    await _request('GET', 'me/recommendations/artworks', authenticated: true),
  ).map((j) => Artwork.fromJson(object(j))).toList();
  Future<List<Artist>> recommendedArtists() async => items(
    await _request('GET', 'me/recommendations/artists', authenticated: true),
  ).map((j) => Artist.fromJson(object(j))).toList();
  Future<List<CalendarDay>> calendarDays(String month) async => items(
    await _request(
      'GET',
      'me/library/calendar',
      query: {'month': month},
      authenticated: true,
    ),
  ).map((j) => CalendarDay.fromJson(object(j))).toList();
  Future<Map<String, int>> calendar(String month) async => {
    for (final day in await calendarDays(month)) day.date: day.artworkCount,
  };

  Future<List<Artwork>> day(String date) async => items(
    await _request(
      'GET',
      'me/library/days/${Uri.encodeComponent(date)}',
      authenticated: true,
    ),
  ).map((j) => Artwork.fromJson(object(j))).toList();
  Future<String> login(String email, String password) async {
    final j = object(
      await _request(
        'POST',
        'auth/login',
        body: {'email': email, 'password': password},
      ),
    );
    final value = text(j['access_token']);
    if (value.isEmpty) throw ApiException(tr.aApiNoAccessToken);
    token = value;
    return value;
  }

  Future<List<DiaryEntry>> diaryMonth(String month) async => items(
    await _request(
      'GET',
      'me/diary',
      query: {'month': month},
      authenticated: true,
    ),
  ).map((v) => DiaryEntry.fromJson(object(v))).toList();

  /// Creates an entry when [id] is null, otherwise updates that entry.
  /// One entry per artwork; any number per day.
  Future<DiaryEntry> saveDiary(
    String date,
    String content,
    bool isPublic,
    String? artworkId, {
    String? id,
  }) async {
    final body = {
      'content': content,
      'is_public': isPublic,
      'artwork_id': artworkId == null ? null : int.parse(artworkId),
    };
    return DiaryEntry.fromJson(
      object(
        id == null
            ? await _request(
                'POST',
                'me/diary',
                authenticated: true,
                body: {'entry_date': date, ...body},
              )
            : await _request(
                'PUT',
                'me/diary/${Uri.encodeComponent(id)}',
                authenticated: true,
                body: body,
              ),
      ),
    );
  }

  Future<DiaryEntry?> diaryForArtwork(String artworkId) async {
    final j = await _request(
      'GET',
      'me/diary/artworks/${Uri.encodeComponent(artworkId)}',
      authenticated: true,
    );
    return j == null ? null : DiaryEntry.fromJson(object(j));
  }

  Future<void> deleteDiary(String id) async {
    await _request(
      'DELETE',
      'me/diary/${Uri.encodeComponent(id)}',
      authenticated: true,
    );
  }

  Future<DiaryFeed> diaryFeed({String? cursor, String? artworkId}) async =>
      DiaryFeed.fromJson(
        object(
          await _request(
            'GET',
            'diary/feed',
            query: {
              'limit': '12',
              'before_id': ?cursor,
              'artwork_id': ?artworkId,
            },
          ),
        ),
      );

  Future<MemberProfile> profile() async => MemberProfile.fromServer(
    object(await _request('GET', 'me/profile', authenticated: true)),
  );
  Future<MemberProfile> saveProfile(MemberProfile profile) async =>
      MemberProfile.fromServer(
        object(
          await _request(
            'PUT',
            'me/profile',
            authenticated: true,
            body: profile.toServerJson(),
          ),
        ),
      );
  Future<List<ArtCollection>> collections() async => items(
    await _request('GET', 'me/collections', authenticated: true),
  ).map((e) => ArtCollection.fromJson(object(e))).toList();
  Future<ArtCollection> saveCollection(
    String name,
    String description, {
    String? id,
    List<String> artworkIds = const [],
  }) async => ArtCollection.fromJson(
    object(
      await _request(
        id == null ? 'POST' : 'PUT',
        id == null
            ? 'me/collections'
            : 'me/collections/${Uri.encodeComponent(id)}',
        authenticated: true,
        body: {
          'name': name,
          'description': description,
          // Only a new collection takes its first artworks (first is the cover).
          if (id == null && artworkIds.isNotEmpty)
            'artwork_ids': artworkIds.map(int.parse).toList(),
        },
      ),
    ),
  );
  Future<List<AutoCollection>> autoCollections() async => items(
    await _request('GET', 'me/collections/auto', authenticated: true),
  ).map((e) => AutoCollection.fromJson(object(e))).toList();
  Future<(List<AutoCollection>, String?)> refreshThemeCollections() async {
    final j = object(
      await _request(
        'POST',
        'me/collections/themes/refresh',
        authenticated: true,
      ),
    );
    return (
      items(j['items']).map((e) => AutoCollection.fromJson(object(e))).toList(),
      j['message'] as String?,
    );
  }

  Future<(AutoCollection, List<Artwork>)> autoCollection(String key) async {
    final j = object(
      await _request(
        'GET',
        'me/collections/auto/${Uri.encodeComponent(key)}',
        authenticated: true,
      ),
    );
    return (
      AutoCollection.fromJson(object(j['collection'])),
      items(j['items']).map((e) => Artwork.fromJson(object(e))).toList(),
    );
  }

  Future<void> deleteCollection(String id) async {
    await _request(
      'DELETE',
      'me/collections/${Uri.encodeComponent(id)}',
      authenticated: true,
    );
  }

  Future<ArtCollection> collect(
    String id,
    String artworkId,
  ) async => ArtCollection.fromJson(
    object(
      await _request(
        'PUT',
        'me/collections/${Uri.encodeComponent(id)}/items/${Uri.encodeComponent(artworkId)}',
        authenticated: true,
      ),
    ),
  );
  Future<void> uncollect(String id, String artworkId) async {
    await _request(
      'DELETE',
      'me/collections/${Uri.encodeComponent(id)}/items/${Uri.encodeComponent(artworkId)}',
      authenticated: true,
    );
  }

  Future<ArtworkPage> collectionItems(String id, {String? cursor}) async =>
      ArtworkPage.fromJson(
        object(
          await _request(
            'GET',
            'me/collections/${Uri.encodeComponent(id)}/items',
            authenticated: true,
            query: {'limit': '12', 'before_id': ?cursor},
          ),
        ),
      );
  Future<CritiquePage> critiques({String? cursor}) async =>
      CritiquePage.fromJson(
        object(
          await _request(
            'GET',
            'me/critiques',
            authenticated: true,
            query: {'limit': '12', 'before_id': ?cursor},
          ),
        ),
      );
  Future<List<MemberActivity>> activity({int offset = 0}) async => items(
    await _request(
      'GET',
      'me/activity',
      authenticated: true,
      query: {'limit': '20', 'offset': '$offset'},
    ),
  ).map((e) => MemberActivity.fromJson(object(e))).toList();
  Future<TasteIntro> taste({bool generate = false}) async =>
      TasteIntro.fromJson(
        object(
          await _request(
            generate ? 'POST' : 'GET',
            'me/taste',
            authenticated: true,
          ),
        ),
      );
  Future<CollectionReply> collectionChat(
    String message, {
    String? collectionId,
  }) async => CollectionReply.fromJson(
    object(
      await _request(
        'POST',
        'me/collections/chat',
        authenticated: true,
        body: {
          'message': message,
          'collection_id': collectionId == null
              ? null
              : int.parse(collectionId),
        },
      ),
    ),
  );

  Future<PublicMember> mySocial() async => PublicMember.fromJson(
    object(await _request('GET', 'me/social', authenticated: true)),
  );
  Future<PublicMember> saveSocial({required bool followListPublic}) async =>
      PublicMember.fromJson(
        object(
          await _request(
            'PUT',
            'me/social',
            authenticated: true,
            body: {'follow_list_public': followListPublic},
          ),
        ),
      );
  Future<PublicMember> member(String id) async => PublicMember.fromJson(
    object(await _request('GET', 'users/${Uri.encodeComponent(id)}')),
  );
  Future<DiaryFeed> memberDiary(String id, {String? cursor}) async =>
      DiaryFeed.fromJson(
        object(
          await _request(
            'GET',
            'users/${Uri.encodeComponent(id)}/diary',
            query: {'limit': '12', 'before_id': ?cursor},
          ),
        ),
      );
  Future<void> followMember(String id, bool enabled) async {
    await _request(
      enabled ? 'PUT' : 'DELETE',
      'users/${Uri.encodeComponent(id)}/follow',
      authenticated: true,
    );
  }

  Future<List<MemberCard>> memberList(
    String id, {
    required bool followers,
  }) async => items(
    await _request(
      'GET',
      'users/${Uri.encodeComponent(id)}/${followers ? 'followers' : 'following'}',
    ),
  ).map((e) => MemberCard.fromJson(object(e))).toList();

  void close() => _client.close();
}
