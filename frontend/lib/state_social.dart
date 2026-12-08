part of 'state.dart';

/// Member profiles and follows. The preview keeps one local member, `me`.
extension SocialState on ArtlogState {
  static const demoMemberId = 'me';

  String get _myNickname {
    final name = memberProfile?.nickname ?? '';
    return name.isNotEmpty ? name : tr.aSocialMe;
  }

  bool get _demoFollowListPublic =>
      prefs.getBool(_localKey('follow_list_public')) ?? true;

  PublicMember _demoMe() => PublicMember(
    id: demoMemberId,
    nickname: _myNickname,
    followerCount: 0,
    followingCount: 0,
    followListPublic: _demoFollowListPublic,
    isMe: true,
  );

  /// My own header: counts are always visible to the owner.
  Future<PublicMember> mySocial({bool force = false}) async {
    _requireMember();
    if (config.demo) return _demoMe();
    return _cached(
      'social/me/$_identityRevision/$socialRevision',
      api.mySocial,
      force: force,
    );
  }

  Future<PublicMember> setFollowListPublic(bool value) async {
    _requireMember();
    final revision = _identityRevision;
    late PublicMember result;
    if (config.demo) {
      if (!await prefs.setBool(_localKey('follow_list_public'), value)) {
        throw ApiException(tr.aSocialSettingSaveFailed);
      }
      result = _demoMe();
    } else {
      result = await api.saveSocial(followListPublic: value);
    }
    _checkMember(revision);
    _socialChanged();
    return result;
  }

  Future<PublicMember> member(String id) async {
    if (config.demo) {
      if (id == demoMemberId && authenticated) return _demoMe();
      throw ApiException(tr.aSocialMemberMissing, status: 404);
    }
    return _cached(
      'social/member/$_identityRevision/$socialRevision/$id',
      () => api.member(id),
      ttl: const Duration(seconds: 30),
    );
  }

  Future<DiaryFeed> memberDiary(String id, {String? cursor}) async {
    if (!config.demo) return api.memberDiary(id, cursor: cursor);
    if (id != demoMemberId) return const DiaryFeed([], null);
    return diaryFeed(cursor: cursor);
  }

  /// Loads my public id and following list once per account.
  Future<void> loadFollowing() {
    if (!authenticated) return Future.value();
    return _followingLoad ??= () async {
      final revision = _identityRevision;
      try {
        final me = await mySocial();
        final rows = config.demo
            ? const <MemberCard>[]
            : await api.memberList(me.id, followers: false);
        if (revision != _identityRevision) return;
        myPublicId = me.id;
        followingMembers = rows.map((m) => m.id).toSet();
        notifyListeners();
      } catch (_) {
        if (revision == _identityRevision) _followingLoad = null;
      }
    }();
  }

  Future<void> followMember(String id, bool enable) async {
    _requireMember();
    if (config.demo) {
      throw ApiException(tr.aSocialDemoNoFollow);
    }
    if (!pendingMemberFollows.add(id)) return;
    final revision = _identityRevision;
    notifyListeners();
    try {
      await api.followMember(id, enable);
      _checkMember(revision);
      enable ? followingMembers.add(id) : followingMembers.remove(id);
      _socialChanged();
    } finally {
      if (revision == _identityRevision) {
        pendingMemberFollows.remove(id);
        notifyListeners();
      }
    }
  }

  Future<List<MemberCard>> memberList(
    String id, {
    required bool followers,
  }) async {
    if (config.demo) return const [];
    return api.memberList(id, followers: followers);
  }

  void _socialChanged() {
    ++socialRevision;
    _requests.removeWhere((k, v) => k.startsWith('social/'));
    _requestTimes.removeWhere((k, v) => k.startsWith('social/'));
    notifyListeners();
  }
}
