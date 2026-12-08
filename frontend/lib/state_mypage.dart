part of 'state.dart';

extension MyPageState on ArtlogState {
  List<ArtCollection> _demoCollections() {
    final raw = prefs.getString(_localKey('collections')) ?? '[]';
    try {
      return items(jsonDecode(raw)).map((e) {
        final c = ArtCollection.fromJson(object(e));
        return ArtCollection(
          id: c.id,
          name: c.name,
          description: c.description,
          count: c.artworkIds.length,
          artworkIds: c.artworkIds,
          previews: c.artworkIds
              .map(workFor)
              .whereType<Artwork>()
              .take(3)
              .toList(),
        );
      }).toList();
    } catch (_) {
      return [];
    }
  }

  void _requireMember() {
    if (!authenticated) {
      throw ApiException(tr.aApiLoginRequired, status: 401);
    }
  }

  void _checkMember(int revision) {
    if (revision != _identityRevision) {
      throw ApiException(tr.aStateAccountChangedCheck, status: 401);
    }
  }

  void _collectionsChanged() {
    ++collectionRevision;
    _requests.removeWhere((k, v) => k.startsWith('collections/'));
    _requestTimes.removeWhere((k, v) => k.startsWith('collections/'));
    notifyListeners();
  }

  Future<void> _persistCollections(List<ArtCollection> rows) async {
    if (!await prefs.setString(
      _localKey('collections'),
      jsonEncode(rows.map((c) => c.toJson()).toList()),
    )) {
      throw ApiException(tr.aCollectionSaveFailed);
    }
  }

  Future<List<ArtCollection>> collections({bool force = false}) async {
    _requireMember();
    return config.demo
        ? _demoCollections()
        : _cached(
            'collections/$_identityRevision/$collectionRevision',
            api.collections,
            force: force,
          );
  }

  Future<ArtCollection> saveCollection(
    String name,
    String description, {
    String? id,
    List<String> artworkIds = const [],
  }) async {
    _requireMember();
    final revision = _identityRevision;
    if (name.trim().isEmpty ||
        name.trim().length > 80 ||
        description.length > 500) {
      throw ApiException(tr.aCollectionLengthLimit);
    }
    late ArtCollection result;
    if (id == null && artworkIds.toSet().length > maxCollectionArtworks) {
      throw ApiException(
        tr.aCollectionArtworkLimit(maxCollectionArtworks),
      );
    }
    if (config.demo) {
      final rows = _demoCollections();
      if (rows.any(
        (c) => c.id != id && c.name.toLowerCase() == name.trim().toLowerCase(),
      )) {
        throw ApiException(tr.aCollectionDuplicateName);
      }
      if (id != null && !rows.any((c) => c.id == id)) {
        throw ApiException(tr.aCollectionMissing);
      }
      if (id == null && rows.length >= maxSavedCollections) {
        throw ApiException(tr.aCollectionCountLimit(maxSavedCollections));
      }
      final old = rows.where((c) => c.id == id).firstOrNull;
      final initial = old == null
          ? artworkIds.toSet().where((a) => workFor(a) != null).toList()
          : old.artworkIds;
      result = ArtCollection(
        id: id ?? DateTime.now().microsecondsSinceEpoch.toString(),
        name: name.trim(),
        description: description.trim(),
        artworkIds: initial,
        count: initial.length,
        previews: initial.map(workFor).whereType<Artwork>().take(3).toList(),
      );
      await _persistCollections([
        result,
        ...rows.where((c) => c.id != result.id),
      ]);
    } else {
      result = await api.saveCollection(
        name.trim(),
        description.trim(),
        id: id,
        artworkIds: artworkIds,
      );
    }
    _checkMember(revision);
    _collectionsChanged();
    return result;
  }

  Future<void> deleteCollection(String id) async {
    _requireMember();
    final revision = _identityRevision;
    if (config.demo) {
      await _persistCollections(
        _demoCollections().where((c) => c.id != id).toList(),
      );
    } else {
      await api.deleteCollection(id);
    }
    _checkMember(revision);
    _collectionsChanged();
  }

  Future<void> collect(
    String id,
    String artworkId, {
    bool remove = false,
  }) async {
    _requireMember();
    final revision = _identityRevision;
    if (config.demo) {
      final rows = _demoCollections();
      final old = rows.where((c) => c.id == id).firstOrNull;
      if (old == null || workFor(artworkId) == null) {
        throw ApiException(tr.aCollectionItemMissing);
      }
      final ids = old.artworkIds.toSet();
      if (remove) {
        ids.remove(artworkId);
      } else {
        if (ids.length >= maxCollectionArtworks && !ids.contains(artworkId)) {
          throw ApiException(
            tr.aCollectionArtworkLimit(maxCollectionArtworks),
          );
        }
        ids.add(artworkId);
      }
      final updated = ArtCollection(
        id: old.id,
        name: old.name,
        description: old.description,
        artworkIds: ids.toList(),
        count: ids.length,
      );
      await _persistCollections([updated, ...rows.where((c) => c.id != id)]);
    } else {
      if (remove) {
        await api.uncollect(id, artworkId);
      } else {
        await api.collect(id, artworkId);
      }
    }
    _checkMember(revision);
    _collectionsChanged();
  }

  Future<ArtworkPage> collectionItems(String id, {String? cursor}) async {
    _requireMember();
    if (!config.demo) return api.collectionItems(id, cursor: cursor);
    final row = _demoCollections().where((c) => c.id == id).firstOrNull;
    if (row == null) throw ApiException(tr.aCollectionMissing);
    final works = row.artworkIds.map(workFor).whereType<Artwork>().toList();
    final offset = int.tryParse(cursor ?? '0') ?? 0;
    return ArtworkPage(
      works.skip(offset).take(12).toList(),
      works.length > offset + 12 ? '${offset + 12}' : null,
    );
  }

  Future<CritiquePage> critiques({String? cursor}) async {
    _requireMember();
    if (!config.demo) return api.critiques(cursor: cursor);
    final rows = _demoDiary()..sort((a, b) => b.id.compareTo(a.id));
    final offset = int.tryParse(cursor ?? '0') ?? 0;
    return CritiquePage(
      rows.skip(offset).take(12).toList(),
      rows.length > offset + 12 ? '${offset + 12}' : null,
    );
  }

  Future<List<MemberActivity>> activity({int offset = 0}) async {
    _requireMember();
    if (!config.demo) return api.activity(offset: offset);
    final rows = <MemberActivity>[
      for (final day in views.entries)
        for (final id in day.value.toSet())
          MemberActivity(
            kind: 'view',
            title: workFor(id)?.title ?? tr.aCollectionViewedArtwork,
            at: '${day.key}T12:00:00+09:00',
            artworkId: id,
            date: day.key,
          ),
      for (final d in _demoDiary())
        MemberActivity(
          kind: 'diary',
          title: tr.aCollectionWroteReview,
          at: '${d.date}T12:00:00+09:00',
          date: d.date,
          artworkId: d.artwork?.id,
        ),
    ]..sort((a, b) => b.at.compareTo(a.at));
    return rows.skip(offset).take(20).toList();
  }

  Future<TasteIntro> taste({bool generate = false}) async {
    _requireMember();
    if (config.demo) {
      if (generate) {
        throw ApiException(
          tr.aCollectionDemoNoTaste,
        );
      }
      return TasteIntro(
        evidence: [
          ...likedWorks,
          ..._demoCollections().expand(
            (c) => c.artworkIds.map(workFor).whereType<Artwork>(),
          ),
        ].take(100).toList(),
      );
    }
    return api.taste(generate: generate);
  }

  Future<CollectionReply> collectionChat(
    String message, {
    String? collectionId,
  }) async {
    _requireMember();
    if (message.trim().isEmpty || message.runes.length > 500) {
      throw ApiException(tr.aCollectionRequestLength);
    }
    if (config.demo) {
      return CollectionReply(
        tr.aCollectionDemoNoChat,
      );
    }
    return api.collectionChat(message, collectionId: collectionId);
  }

  Future<void> applyCollectionProposal(CollectionProposal p) async {
    if (p.action == 'create' && p.name != null) {
      await saveCollection(p.name!, '', artworkIds: p.artworkIds);
    } else if (p.action == 'add' &&
        p.collectionId != null &&
        p.artworkId != null) {
      await collect(p.collectionId!, p.artworkId!);
    } else {
      throw ApiException(tr.aCollectionCheckRequest);
    }
  }

  /// Collections computed from view history, like auto playlists.
  Future<(List<AutoCollection>, String?)> themeCollections() async {
    _requireMember();
    if (config.demo) return (<AutoCollection>[], null);
    return api.refreshThemeCollections();
  }

  Future<List<AutoCollection>> autoCollections() async {
    _requireMember();
    if (!config.demo) return api.autoCollections();
    final month = seoulDate().substring(0, 7);
    final keys = [
      'recent',
      'frequent',
      for (final id in _demoTopArtists()) 'artist-$id',
      'month-$month',
    ];
    return [
      for (final key in keys)
        if (_demoAuto(key) case final works when works.isNotEmpty)
          AutoCollection(
            key: key,
            name: _autoName(key, works.first),
            description: _autoDescriptions[key.split('-').first] ?? '',
            count: works.length,
            cover: works.first,
          ),
    ];
  }

  Future<(AutoCollection, List<Artwork>)> autoCollection(String key) async {
    _requireMember();
    if (!config.demo) return api.autoCollection(key);
    final works = _demoAuto(key);
    return (
      AutoCollection(
        key: key,
        name: works.isEmpty ? tr.aAutoFolder : _autoName(key, works.first),
        description: _autoDescriptions[key.split('-').first] ?? '',
        count: works.length,
        cover: works.firstOrNull,
      ),
      works,
    );
  }

  static Map<String, String> get _autoDescriptions => {
    'recent': tr.aAutoRecentDescription,
    'frequent': tr.aAutoFrequentDescription,
    'artist': tr.aAutoArtistDescription,
    'month': tr.aAutoMonthDescription,
  };

  String _autoName(String key, Artwork first) {
    if (key == 'recent') return tr.aAutoRecent;
    if (key == 'frequent') return tr.aAutoFrequent;
    if (key.startsWith('artist-')) return tr.aAutoArtist(artistName(first));
    final [year, month] = key.substring(6).split('-');
    return year == seoulDate().substring(0, 4)
        ? tr.aAutoMonth('${int.parse(month)}')
        : tr.aAutoMonthYear(year, '${int.parse(month)}');
  }

  /// Demo view history (date -> artworks in viewing order), same rules as the server.
  List<Artwork> _demoAuto(String key) {
    final month = key.startsWith('month-') ? key.substring(6) : null;
    final last = <String, String>{}, days = <String, int>{};
    for (final day in views.entries) {
      if (month != null && !day.key.startsWith(month)) continue;
      for (final (i, id) in day.value.indexed) {
        final order = '${day.key}/${i.toString().padLeft(5, '0')}';
        if ((last[id] ?? '').compareTo(order) < 0) last[id] = order;
        days[id] = (days[id] ?? 0) + 1;
      }
    }
    var ids = last.keys.where((id) => workFor(id) != null).toList()
      ..sort((a, b) => last[b]!.compareTo(last[a]!));
    if (key == 'frequent') {
      ids = ids.where((id) => days[id]! >= 2).toList()
        ..sort((a, b) => days[b]!.compareTo(days[a]!));
    } else if (key.startsWith('artist-')) {
      final artist = key.substring(7);
      ids = ids.where((id) => workFor(id)!.artistId == artist).toList();
    } else if (key != 'recent' && month == null) {
      return [];
    }
    return ids
        .take(maxCollectionArtworks)
        .map(workFor)
        .whereType<Artwork>()
        .toList();
  }

  List<String> _demoTopArtists() {
    final works = <String, Set<String>>{};
    for (final a in _demoAuto('recent')) {
      works.putIfAbsent(a.artistId, () => {}).add(a.id);
    }
    final ranked = works.entries.where((e) => e.value.length >= 2).toList()
      ..sort((a, b) => b.value.length.compareTo(a.value.length));
    return ranked.take(3).map((e) => e.key).toList();
  }
}
