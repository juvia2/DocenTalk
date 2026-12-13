import 'dart:convert';
import 'dart:async';
import 'dart:math';
import 'auth/auth_session.dart';
import 'auth/browser_env.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'api/artlog_api.dart';
import 'config.dart';
import 'l10n/strings.dart';
import 'models.dart';
import 'member_profile.dart';
import 'diary.dart';
import 'mypage.dart';
import 'social.dart';
part 'state_mypage.dart';
part 'state_social.dart';

class ArtlogState extends ChangeNotifier {
  ArtlogState(
    this.config,
    this.api,
    this.prefs, {
    this.session,
    this.authError,
  }) {
    api.onUnauthorized = () {
      if (session != null) {
        libraryError = tr.aStateServerLoginCheckFailed;
        notifyListeners();
      } else {
        unawaited(logout());
      }
    };
    if (session != null) {
      api.tokenProvider = (refresh) => session!.idToken(forceRefresh: refresh);
      _authSubscription = session!.changes.listen(
        _authChanged,
        onError: (Object e) {
          authError = tr.aStateAuthCheckFailed;
          notifyListeners();
        },
      );
      _authChanged(session!.user);
      unawaited(_finishRedirect());
    }
  }
  final AuthSession? session;
  // redirectError: why the Google redirect we came back from failed; the
  // login dialog shows it once.
  String? authError, libraryError, redirectError;
  StreamSubscription<AuthUser?>? _authSubscription;
  String _uid = '';
  bool _guest = false;
  int _identityRevision = 0;
  bool _disposed = false;
  bool authUiOpen = false;
  int diaryRevision = 0, socialRevision = 0;
  // Bumped when a guest's visits move to this account.
  int visitRevision = 0;
  // My public id and the members I follow, for follow buttons in the feed.
  String? myPublicId;
  Set<String> followingMembers = {};
  final Set<String> pendingMemberFollows = {};
  Future<void>? _followingLoad;
  // Fixed for this visit so the main banner changes on each new visit only.
  final int heroSeed = Random().nextInt(1 << 30);
  final Map<String, Future<dynamic>> _requests = {};
  final Map<String, DateTime> _requestTimes = {};
  Future<T> _cached<T>(
    String key,
    Future<T> Function() fetch, {
    Duration ttl = const Duration(minutes: 5),
    bool force = false,
  }) {
    if (!force &&
        _requests.containsKey(key) &&
        DateTime.now().difference(_requestTimes[key]!) < ttl) {
      return _requests[key]! as Future<T>;
    }
    if (_requests.length >= 80 && !_requests.containsKey(key)) {
      final oldest = _requests.keys.first;
      _requests.remove(oldest);
      _requestTimes.remove(oldest);
    }
    late final Future<T> pending;
    pending = fetch().catchError((Object error, StackTrace stack) {
      if (identical(_requests[key], pending)) {
        _requests.remove(key);
        _requestTimes.remove(key);
      }
      Error.throwWithStackTrace(error, stack);
    });
    _requests[key] = pending;
    _requestTimes[key] = DateTime.now();
    return pending;
  }

  String get recommendationKey {
    final liked = likes.toList()..sort();
    final followed = follows.toList()..sort();
    return '$_identityRevision/${liked.join(',')}/${followed.join(',')}';
  }

  Future<List<Artwork>> personalArtworks({bool force = false}) => _cached(
    'recommended/works/$recommendationKey',
    api.recommendedArtworks,
    ttl: const Duration(seconds: 30),
    force: force,
  );
  Future<List<Artist>> personalArtists({bool force = false}) => _cached(
    'recommended/artists/$recommendationKey',
    api.recommendedArtists,
    ttl: const Duration(seconds: 30),
    force: force,
  );
  void setAuthUiOpen(bool value) {
    authUiOpen = value;
    notifyListeners();
  }

  MemberProfile? _serverProfile;
  bool profileLoaded = false;
  String? profileError;
  int collectionRevision = 0;
  String get _profileKey => config.firebaseAuth
      ? 'flutter.profile.firebase.$_uid'
      : 'flutter.profile.demo.$userKey';
  MemberProfile? get memberProfile {
    if (!authenticated) return null;
    if (!config.demo) return _serverProfile;
    final raw = prefs.getString(_profileKey);
    if (raw == null) return null;
    try {
      return MemberProfile.fromJson(object(jsonDecode(raw)));
    } catch (_) {
      return null;
    }
  }

  bool get needsOnboarding =>
      config.firebaseAuth &&
      authenticated &&
      (config.demo
          ? memberProfile == null
          : profileLoaded && memberProfile?.onboardingCompleted == false);
  Future<void> loadProfile() async {
    if (!authenticated || config.demo) return;
    final revision = _identityRevision;
    try {
      final result = await api.profile();
      if (revision != _identityRevision || _disposed) return;
      _serverProfile = result;
      profileLoaded = true;
      profileError = null;
    } catch (e) {
      if (revision != _identityRevision || _disposed) return;
      profileError = message(e);
    }
    notifyListeners();
  }

  Future<void> saveMemberProfile(MemberProfile profile) async {
    if (!authenticated) throw AuthFailure(tr.aStateLoginToSave);
    final revision = _identityRevision;
    if (config.demo) {
      if (!await prefs.setString(_profileKey, jsonEncode(profile.toJson()))) {
        throw AuthFailure(tr.aStateProfileSaveFailed);
      }
    } else {
      final result = await api.saveProfile(profile);
      if (revision != _identityRevision) throw AuthFailure(tr.aStateAccountChanged);
      _serverProfile = result;
      profileLoaded = true;
      profileError = null;
    }
    if (revision != _identityRevision) {
      throw AuthFailure(tr.aStateAccountChangedCheck);
    }
    notifyListeners();
  }

  bool get loginRequired => config.firebaseAuth || !config.demo;
  bool get canAuthenticate => !config.firebaseAuth || session != null;
  String get userKey => config.firebaseAuth ? _uid : email;
  String _localKey(String name) =>
      config.firebaseAuth ? 'flutter.demo.$_uid.$name' : 'flutter.demo.$name';

  void _loadLocalActivity() {
    if (!authenticated) {
      likes = {};
      follows = {};
      views = {};
      return;
    }
    likes = (prefs.getStringList(_localKey('likes')) ?? []).toSet();
    follows = (prefs.getStringList(_localKey('follows')) ?? []).toSet();
    try {
      final saved = object(
        jsonDecode(prefs.getString(_localKey('views')) ?? '{}'),
      );
      views = saved.map(
        (k, v) => MapEntry(k, (v as List).map((id) => text(id)).toList()),
      );
    } catch (_) {
      views = {};
    }
  }

  void _clearPrivateState() {
    ++_identityRevision;
    api.invalidateSession();
    pendingLikes.clear();
    pendingFollows.clear();
    likes = {};
    follows = {};
    views = {};
    _recordingViews.clear();
    _works.clear();
    _artists.clear();
    libraryError = null;
    _requests.clear();
    _requestTimes.clear();
    ++diaryRevision;
    ++collectionRevision;
    ++socialRevision;
    myPublicId = null;
    followingMembers = {};
    pendingMemberFollows.clear();
    _followingLoad = null;
    _serverProfile = null;
    profileLoaded = false;
    profileError = null;
  }

  void _authChanged(AuthUser? user) {
    final uid = user?.uid ?? '';
    final guest = user?.isGuest ?? false;
    if (_uid == uid && _guest == guest && email == (user?.email ?? '')) return;
    _clearPrivateState();
    _uid = uid;
    _guest = guest;
    email = user?.email ?? '';
    if (config.demo) {
      _loadLocalActivity();
    } else if (user != null && !guest) {
      unawaited(reloadLibrary());
      unawaited(loadProfile());
      unawaited(_claimGuestTransfer());
    }
    notifyListeners();
  }

  Future<void> reloadLibrary() async {
    if (!authenticated) return;
    final revision = _identityRevision;
    libraryError = null;
    notifyListeners();
    if (config.demo) {
      _loadLocalActivity();
      notifyListeners();
      return;
    }
    try {
      final result = await Future.wait([api.likes(), api.follows()]);
      if (revision != _identityRevision || _disposed) return;
      likes = (result[0] as List<Artwork>).map((a) => a.id).toSet();
      follows = (result[1] as List<Artist>).map((a) => a.id).toSet();
      for (final a in result[0] as List<Artwork>) {
        _works[a.id] = a;
      }
      for (final a in result[1] as List<Artist>) {
        _artists[a.id] = a;
      }
    } catch (e) {
      if (revision == _identityRevision) {
        libraryError = tr.aStateLikesLoadFailed(message(e));
      }
    }
    if (revision == _identityRevision) notifyListeners();
  }

  final AppConfig config;
  final ArtlogApi api;
  final SharedPreferences prefs;
  bool loading = true;
  String? error;
  String email = '';
  List<Artwork> artworks = [];
  List<Artist> artists = [];
  List<Movement> movements = [];
  Set<String> likes = {};
  Set<String> follows = {};
  final Set<String> pendingLikes = {};
  final Set<String> pendingFollows = {};
  Map<String, List<String>> views = {};
  final Set<String> _recordingViews = {};
  final Map<String, Artwork> _works = {};
  final Map<String, Artist> _artists = {};
  List<Artwork> get likedWorks =>
      likes.map(workFor).whereType<Artwork>().toList();
  List<Artist> get followedArtists =>
      follows.map(artistFor).whereType<Artist>().toList();
  // A guest made at an exhibition venue counts as signed out everywhere.
  bool get authenticated => config.firebaseAuth
      ? session?.user != null && !session!.user!.isGuest
      : config.demo || api.token != null;
  // Signed in at all, guest included: enough for exhibition visits.
  bool get hasVisitor =>
      config.firebaseAuth ? session?.user != null : authenticated;
  bool get isGuest => hasVisitor && !authenticated;
  // 작품·작가에 붙은 사조 이름은 한국어라, 영어는 사조 목록의 이름을 먼저 쓴다.
  String _movement(String id, String own) {
    final listed = movements.where((m) => m.id == id).firstOrNull?.name;
    if (isEnglish && listed != null) return listed;
    return own.isNotEmpty ? own : listed ?? tr.aStateUncategorized;
  }

  String artistMovement(Artist a) => _movement(a.movementId, a.movement);
  String artistName(Artwork a) {
    final listed = artistFor(a.artistId)?.name;
    // 서버 작품 카드에는 한국어 작가 이름만 있어, 영어는 작가 목록의 이름을 먼저 쓴다.
    if (isEnglish && listed != null) return listed;
    return a.artistName.isNotEmpty ? a.artistName : listed ?? tr.aStateArtistUnknown;
  }
  String artistEnglish(Artwork a) => a.artistEnglish.isNotEmpty
      ? a.artistEnglish
      : artistFor(a.artistId)?.english ?? '';
  (String, String) artistNamesOf(Artwork a) =>
      artistNames(
        artistEnglish(a),
        artistName(a),
        koreanFirst: isKoreanNationality(
          artistFor(a.artistId)?.nationality ?? '',
        ),
      );
  String movementName(Artwork a) => _movement(a.movementId, a.movement);
  Artist? artistFor(String id) =>
      _artists[id] ?? artists.where((a) => a.id == id).firstOrNull;
  Artwork? workFor(String id) =>
      _works[id] ?? artworks.where((a) => a.id == id).firstOrNull;
  String representativeImage(Artist a) => a.portrait.isNotEmpty
      ? a.portrait
      : artworks.where((w) => w.artistId == a.id).firstOrNull?.image ?? '';

  Future<void> load() async {
    loading = true;
    error = null;
    notifyListeners();
    try {
      if (config.demo) {
        final j = object(
          jsonDecode(await rootBundle.loadString('assets/catalog.json')),
        );
        artworks = items(
          j['artworks'],
        ).map((r) => Artwork.fromJson(object(r))).toList();
        artists = items(
          j['artists'],
        ).map((r) => Artist.fromJson(object(r))).toList();
        movements = items(
          j['movements'],
        ).map((r) => Movement.fromJson(object(r))).toList();
        _loadLocalActivity();
      } else {
        final result = await Future.wait([
          api.artworks(),
          api.artists(),
          api.movements(),
        ]);
        artworks = result[0] as List<Artwork>;
        artists = result[1] as List<Artist>;
        movements = result[2] as List<Movement>;
      }
    } catch (e) {
      error = message(e);
    }
    loading = false;
    notifyListeners();
  }

  Future<Artwork> detail(String id) async {
    if (config.demo) {
      final result = workFor(id);
      if (result == null) {
        throw ApiException(tr.aStateArtworkMissing, status: 404);
      }
      return result;
    }
    final result = await _cached('detail/$id', () => api.artwork(id));
    _works[id] = result;
    return result;
  }

  Future<Artist> artistDetail(String id) async {
    if (!config.demo) {
      final result = await _cached('artist/$id', () => api.artist(id));
      _artists[id] = result;
      return result;
    }
    final result = artistFor(id);
    if (result == null) {
      throw ApiException(tr.aStateArtistMissing, status: 404);
    }
    return result;
  }

  Future<void> login(String email, String password) async {
    if (config.firebaseAuth) {
      final auth = session;
      if (auth == null) throw AuthFailure(authError ?? tr.aStateLoginNotReady);
      // Logging in means an existing account, so a guest's visits move to it
      // instead of linking (a mistyped email would create a new account).
      if (isGuest) {
        await _moveGuest(() => auth.signIn(email, password));
      } else {
        await auth.signIn(email, password);
      }
      _authChanged(auth.user);
      return;
    }
    final accessToken = await api.login(email, password);
    _clearPrivateState();
    api.token = accessToken;
    this.email = email;
    notifyListeners();
    await reloadLibrary();
    await loadProfile();
  }

  Future<void> register(String email, String password) async {
    final auth = session;
    if (auth == null) throw AuthFailure(tr.aStateRegisterNotReady);
    if (isGuest) {
      try {
        await auth.linkEmail(email, password);
      } on AccountExists {
        await _moveGuest(() => auth.signIn(email, password));
      }
    } else {
      await auth.register(email, password);
    }
    _authChanged(auth.user);
  }

  Future<void> resetPassword(String email) async {
    final auth = session;
    if (auth == null) throw AuthFailure(tr.aStateResetNotReady);
    await auth.resetPassword(email);
  }

  Future<void> loginWithGoogle() async {
    final auth = session;
    if (auth == null || !config.firebaseAuth) {
      throw AuthFailure(tr.aStateGooglePreparing);
    }
    if (isGuest) {
      try {
        await auth.linkGoogle();
      } on AccountExists catch (e) {
        await _moveGuest(() => auth.signInExisting(e));
      }
    } else {
      await auth.signInWithGoogle();
    }
    _authChanged(auth.user);
  }

  /// Makes an anonymous guest for an exhibition visit, only when nobody at
  /// all is signed in; a guest or member keeps their session.
  Future<void> ensureVisitor() async {
    final auth = session;
    if (!config.firebaseAuth || auth == null || auth.user != null) return;
    await auth.signInAsGuest();
    _authChanged(auth.user);
  }

  static const _transferKey = 'guest-transfer';

  // The account already exists, so the guest's visits move to it: a code
  // asked with the guest token, then sign-in (which drops the guest for
  // good), then the claim. The code waits in sessionStorage in case
  // sign-in leaves the page.
  Future<void> _moveGuest(Future<void> Function() signIn) async {
    try {
      setSessionValue(_transferKey, await api.guestTransferCode());
    } catch (_) {
      // Signing in drops the guest for good, so stay a guest and let them retry.
      throw AuthFailure(tr.aStateTransferPrepareFailed);
    }
    try {
      await signIn();
    } catch (_) {
      // A redirect never returns here; a throw means sign-in failed, so the
      // code must not be claimed later by whoever signs in next.
      setSessionValue(_transferKey, null);
      rethrow;
    }
    // Switch identity first: the token event arriving mid-claim would
    // otherwise invalidate the session and fail the claim on the client.
    // The switch to a member already starts the claim; this joins it.
    _authChanged(session!.user);
    await _claimGuestTransfer();
  }

  Future<void>? _claim;
  // One attempt at a time; a kept code is tried again on the next sign-in
  // or app start, never in a loop.
  Future<void> _claimGuestTransfer() =>
      _claim ??= _tryClaim().whenComplete(() => _claim = null);

  Future<void> _tryClaim() async {
    final code = sessionValue(_transferKey);
    if (code == null || !authenticated) return;
    try {
      await api.claimGuestTransfer(code);
      setSessionValue(_transferKey, null);
      if (_disposed) return;
      // The visits now belong to this account, so reviews may be writable.
      ++visitRevision;
      notifyListeners();
    } catch (e) {
      final status = e is ApiException ? e.status : null;
      if (status == 400 || status == 410) {
        // Expired, already used or not for this account: never valid again.
        setSessionValue(_transferKey, null);
      } else if (!_disposed) {
        // 401/403, a session switch or the network: keep the code for a retry.
        libraryError = tr.aStateTransferFailed;
        notifyListeners();
      }
    }
  }

  // Finishes a Google sign-in or link that left the page.
  Future<void> _finishRedirect() async {
    final auth = session!;
    final failure = auth.takeRedirectFailure();
    try {
      if (failure is AccountExists && isGuest) {
        await _moveGuest(() => auth.signInExisting(failure));
        _authChanged(auth.user);
      } else if (failure != null) {
        redirectError = failure.message;
      }
      await _claimGuestTransfer();
    } catch (e) {
      redirectError = message(e);
    }
    if (!_disposed) notifyListeners();
  }

  Future<void> logout() async {
    if (session != null) await session!.signOut();
    api.token = null;
    _uid = '';
    _guest = false;
    email = '';
    _clearPrivateState();
    notifyListeners();
  }

  Future<void> toggleLike(String id) async {
    if (!authenticated) {
      throw ApiException(tr.aApiLoginRequired, status: 401);
    }
    final revision = _identityRevision;
    if (pendingLikes.contains(id)) return;
    pendingLikes.add(id);
    notifyListeners();
    try {
      final enable = !likes.contains(id);
      if (!config.demo) await api.like(id, enable);
      if (revision != _identityRevision) return;
      enable ? likes.add(id) : likes.remove(id);
      if (config.demo) {
        await prefs.setStringList(_localKey('likes'), likes.toList());
      }
    } catch (_) {
      if (revision == _identityRevision) rethrow;
    } finally {
      if (revision == _identityRevision) pendingLikes.remove(id);
      notifyListeners();
    }
  }

  Future<void> toggleFollow(String id) async {
    if (!authenticated) {
      throw ApiException(tr.aApiLoginRequired, status: 401);
    }
    final revision = _identityRevision;
    if (pendingFollows.contains(id)) return;
    pendingFollows.add(id);
    notifyListeners();
    try {
      final enable = !follows.contains(id);
      if (!config.demo) await api.follow(id, enable);
      if (revision != _identityRevision) return;
      enable ? follows.add(id) : follows.remove(id);
      if (config.demo) {
        await prefs.setStringList(_localKey('follows'), follows.toList());
      }
    } catch (_) {
      if (revision == _identityRevision) rethrow;
    } finally {
      if (revision == _identityRevision) pendingFollows.remove(id);
      notifyListeners();
    }
  }

  Future<void> recordView(String id) async {
    if (!authenticated) return;
    final revision = _identityRevision;
    final today = seoulDate();
    // Suppress simultaneous calls, but record a later reopening of the work.
    // The server increments view_count on the same user/day/artwork row.
    final key = '$revision/$today/$id';
    if (!_recordingViews.add(key)) return;
    try {
      if (!config.demo) {
        await api.view(id);
        _requests.removeWhere((key, _) => key.startsWith('recommended/'));
        _requestTimes.removeWhere((key, _) => key.startsWith('recommended/'));
        return;
      }
      final day = views.putIfAbsent(today, () => []);
      if (!day.contains(id)) day.add(id);
      await prefs.setString(_localKey('views'), jsonEncode(views));
      notifyListeners();
    } catch (_) {
      if (revision != _identityRevision) return;
      rethrow;
    } finally {
      _recordingViews.remove(key);
    }
  }

  Future<List<Artwork>> similar(Artwork work) async {
    if (!config.demo) {
      return _cached('similar/${work.id}', () => api.similar(work.id));
    }
    final candidates = artworks.where((a) => a.id != work.id).toList();
    candidates.sort(
      (a, b) =>
          ((b.artistId == work.artistId ? 2 : 0) +
                  (b.movementId == work.movementId ? 1 : 0))
              .compareTo(
                (a.artistId == work.artistId ? 2 : 0) +
                    (a.movementId == work.movementId ? 1 : 0),
              ),
    );
    return candidates.take(3).toList();
  }

  Future<ChatReply> ask(
    Artwork art,
    String question,
    List<ChatTurn> history, {
    String style = 'standard',
  }) async {
    if (!config.demo) {
      return api.chat(art.id, question, history, style: style);
    }
    await Future<void>.delayed(const Duration(milliseconds: 350));
    final recommendation = RegExp(r'추천').firstMatch(question);
    final targetText = recommendation == null
        ? question
        : question.substring(0, recommendation.start);
    final artTargets = RegExp(
      r'작품|그림|회화|미술|화가|작가|전시|초상화|자화상|풍경화|정물화|유화|수채화',
    ).allMatches(targetText);
    final otherTargets = RegExp(
      r'아침|점심|저녁|야식|메뉴|음식|요리|식당|카페|영화|드라마|노래|음악|책|게임|옷|신발|가방|선물|여행|숙소|호텔',
    ).allMatches(targetText);
    final nonArtRecommendation =
        (recommendation != null ||
            RegExp(r'취향|좋아할|어울리는').hasMatch(question)) &&
        otherTargets.isNotEmpty &&
        (artTargets.isEmpty || otherTargets.last.start > artTargets.last.start);
    final unrelatedChat = RegExp(
      r'^\s*(?:욕\s?해\s?(?:봐|줘|주세요)?|나\s?(?:기분\s?나빠|심심해|외로워)|뭐\s?해\s?[?？]?\s*(?:나\s?심심해)?)\s*[.!?？]*\s*$',
    ).hasMatch(question);
    final mealChoice = RegExp(r'(?:뭐|뭘|무엇을)\s?먹').hasMatch(question) &&
        (RegExp(r'(^|[\s,.])(?:나|난|나는|내가|저|저는|우리|우리는)(?=$|[\s,.])').hasMatch(question) ||
            (RegExp(r'아침|점심|저녁|야식|끼니|메뉴|식사').hasMatch(question) &&
                !RegExp(r'(?:그림|작품|장면)\s?(?:속|에서|에 나오는|에 그려진)').hasMatch(question)) ||
            RegExp(r'^\s*(?:뭐|뭘|무엇을)\s?먹').hasMatch(question));
    if (unrelatedChat || mealChoice || nonArtRecommendation ||
        RegExp(r'주식|날씨|음식|피카소|달리|다빈치|마티스').hasMatch(question)) {
      return const ChatReply(
        '해당 작품과 작가에 대해서만 대화 할 수 있어요.',
        true,
        [],
      );
    }
    final answer = RegExp(r'언제|연도|몇 년').hasMatch(question)
        ? whenPaintedAnswer(art)
        : switch (style) {
            'easy' =>
              '${art.description.split('.').first}.\n\n쉽게 말하면, 먼저 그림 전체의 분위기를 느껴 보세요. 지금 답변은 미리보기용 쉬운 설명이에요.',
            'deep' =>
              '${art.description}\n\n${art.year} 무렵 ${art.medium.isEmpty ? '작가의 재료' : art.medium}로 제작된 이 작품은 구도와 시대 맥락을 함께 보면 더 깊이 읽을 수 있어요. 지금 답변은 미리보기용 깊이 있는 설명이에요.',
            _ =>
              '${art.description}\n\n어떤 부분이 가장 먼저 눈에 들어오나요? 지금 답변은 목업을 체험하기 위해 준비된 감상 안내예요.',
          };
    return ChatReply(answer, false, [
      Source(
        id: 'demo-${art.id}',
        title: art.title,
        name: '이미지·작품 출처 · 미리보기',
        url: art.sourceUrl,
        type: 'artwork_commentary',
      ),
    ]);
  }

  // Whether docent answers are read aloud as they arrive; null until chosen.
  bool? get autoplayAnswers => prefs.getBool('docent.autoplay');
  void setAutoplayAnswers(bool value) {
    unawaited(prefs.setBool('docent.autoplay', value));
    notifyListeners();
  }

  // 'female' or 'male' for the server voice; null until chosen or picked.
  String? get readVoice => prefs.getString('docent.voice');
  void setReadVoice(String value) {
    unawaited(prefs.setString('docent.voice', value));
    notifyListeners();
  }

  // No default gender (DECISIONS 2026-12-12): an unchosen voice is picked at
  // random on first playback and kept for later visits.
  String pickReadVoice() {
    final chosen = readVoice;
    if (chosen != null) return chosen;
    final picked = Random().nextBool() ? 'female' : 'male';
    setReadVoice(picked);
    return picked;
  }

  String _noteKey(String date) =>
      'flutter.notes.${config.firebaseAuth
          ? 'firebase:$_uid'
          : config.demo
          ? 'demo'
          : email}.$date';
  String note(String date) => prefs.getString(_noteKey(date)) ?? '';
  Future<void> saveNote(String date, String value) async {
    if (!await prefs.setString(_noteKey(date), value)) {
      throw ApiException(tr.aStateNoteSaveFailed);
    }
  }

  String get _diaryKey => _localKey('diary');
  List<DiaryEntry> _demoDiary() {
    if (!authenticated) return [];
    try {
      return items(
        jsonDecode(prefs.getString(_diaryKey) ?? '[]'),
      ).map((v) => DiaryEntry.fromJson(object(v))).toList();
    } catch (_) {
      return [];
    }
  }

  Future<List<DiaryEntry>> diaryMonth(String month) async {
    if (!authenticated) return [];
    if (!config.demo) return api.diaryMonth(month);
    return _demoDiary().where((e) => e.date.startsWith(month)).toList()
      ..sort((a, b) {
        final byDate = b.date.compareTo(a.date);
        return byDate != 0 ? byDate : b.id.compareTo(a.id);
      });
  }

  static String get duplicateArtworkMessage => tr.aStateDuplicateReview;

  /// Creates an entry when [id] is null, otherwise updates it. A member may
  /// write any number of entries a day but only one per artwork.
  Future<DiaryEntry> saveDiary(
    String date,
    String content,
    bool isPublic,
    String? artworkId, {
    String? id,
  }) async {
    if (!authenticated) {
      throw ApiException(tr.aStateLoginToWrite, status: 401);
    }
    final revision = _identityRevision;
    DiaryEntry result;
    if (config.demo) {
      final entries = _demoDiary();
      final previous = entries.where((e) => e.id == id).firstOrNull;
      if (id != null && previous == null) {
        throw ApiException(tr.aStateReviewMissing, status: 404);
      }
      if (artworkId != null &&
          entries.any((e) => e.artwork?.id == artworkId && e.id != id)) {
        throw ApiException(duplicateArtworkMessage, status: 409);
      }
      result = DiaryEntry(
        id: id ?? '${DateTime.now().microsecondsSinceEpoch}',
        date: previous?.date ?? date,
        content: content.trim(),
        isPublic: isPublic,
        author: _myNickname,
        authorId: SocialState.demoMemberId,
        artwork: artworkId == null ? null : workFor(artworkId),
      );
      entries
        ..removeWhere((e) => e.id == id)
        ..add(result);
      if (!await prefs.setString(
        _diaryKey,
        jsonEncode(entries.map((e) => e.toJson()).toList()),
      )) {
        throw ApiException(tr.aStateReviewSaveFailed);
      }
    } else {
      result = await api.saveDiary(date, content, isPublic, artworkId, id: id);
    }
    if (revision != _identityRevision) {
      throw ApiException(tr.aStateAccountChangedCheck);
    }
    await prefs.remove(_noteKey(result.date));
    ++diaryRevision;
    notifyListeners();
    return result;
  }

  /// The member's own entry for [artworkId], if any.
  Future<DiaryEntry?> diaryForArtwork(String artworkId) async {
    if (!authenticated) return null;
    if (!config.demo) return api.diaryForArtwork(artworkId);
    return _demoDiary().where((e) => e.artwork?.id == artworkId).firstOrNull;
  }

  Future<void> deleteDiary(String id) async {
    if (!authenticated) throw ApiException(tr.aStateLoginNeeded, status: 401);
    final revision = _identityRevision;
    if (config.demo) {
      final entries = _demoDiary()..removeWhere((e) => e.id == id);
      if (!await prefs.setString(
        _diaryKey,
        jsonEncode(entries.map((e) => e.toJson()).toList()),
      )) {
        throw ApiException(tr.aStateReviewDeleteFailed);
      }
    } else {
      await api.deleteDiary(id);
    }
    if (revision != _identityRevision) return;
    ++diaryRevision;
    notifyListeners();
  }

  Future<DiaryFeed> diaryFeed({String? cursor, String? artworkId}) async {
    if (!config.demo) {
      return api.diaryFeed(cursor: cursor, artworkId: artworkId);
    }
    final entries =
        _demoDiary()
            .where(
              (e) =>
                  e.isPublic &&
                  (artworkId == null || e.artwork?.id == artworkId),
            )
            .toList()
          ..sort((a, b) {
            final byDate = b.date.compareTo(a.date);
            return byDate != 0 ? byDate : b.id.compareTo(a.id);
          });
    final start = (int.tryParse(cursor ?? '') ?? 0).clamp(0, entries.length);
    final page = entries.skip(start).take(12).toList();
    final next = start + page.length;
    return DiaryFeed(page, next < entries.length ? '$next' : null);
  }

  static String message(Object e) => e is ApiException
      ? e.message
      : e is AuthFailure
      ? e.message
      : tr.aApiLoadFailedRetry;
  @override
  void notifyListeners() {
    if (!_disposed) super.notifyListeners();
  }

  @override
  void dispose() {
    _disposed = true;
    unawaited(_authSubscription?.cancel());
    api.close();
    super.dispose();
  }
}

/// 한국어 조사(은/는, 이/가)를 앞말 끝 글자의 받침으로 고른다. 숫자는 읽는 소리 기준, 그 밖의 글자는 받침 없음으로 본다.
String josa(String word, String withFinal, String withoutFinal) {
  final s = word.replaceAll(RegExp(r'[\s)\]’」〉]+$'), '');
  if (s.isEmpty) return withoutFinal;
  final c = s.codeUnitAt(s.length - 1);
  final hasFinal = c >= 0xAC00 && c <= 0xD7A3
      ? (c - 0xAC00) % 28 != 0
      : '013678'.contains(s[s.length - 1]);
  return hasFinal ? withFinal : withoutFinal;
}

/// 미리보기의 '언제 그렸나' 답: 도슨트처럼 "‘작품’은 작가가 언제 그린 작품입니다."
String whenPaintedAnswer(Artwork art) {
  final title = '‘${art.title}’';
  final artist = art.artistName.trim();
  final known = artist.isNotEmpty && !artist.contains('미상');
  // "1745년 무렵 (화풍 추정)" 같은 괄호 단서는 문장 끝으로 뺀다.
  final note = RegExp(r'\s*\(([^)]*)\)').firstMatch(art.year);
  var year = art.year.replaceAll(RegExp(r'\s*\([^)]*\)'), '').trim();
  if (RegExp(r'\d$').hasMatch(year)) year = '$year년';
  final tail = note == null ? '.' : '(${note.group(1)}).';
  final head = '$title${josa(title, '은', '는')}';
  if (year.isEmpty) return known ? '$head $artist의 작품입니다.' : '$head 작가 미상의 작품입니다.';
  return known
      ? '$head $artist${josa(artist, '이', '가')} $year에 그린 작품입니다$tail'
      : '$head $year에 그려진 작가 미상의 작품입니다$tail';
}
