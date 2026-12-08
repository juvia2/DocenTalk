import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import '../diary.dart';
import '../exhibition.dart';
import '../l10n/strings.dart';
import '../mypage.dart';
import '../social.dart';
import '../state.dart';
import '../ui/collection_workspace.dart';
import '../ui/design.dart';
import '../ui/feed_calendar.dart';
import '../ui/diary_feed.dart';
import 'exhibition_page.dart';

List<(String, String)> get feedTabs => [
  ('posts', tr.cFeedTabPosts),
  ('collections', tr.cFeedTabFolders),
  ('artists', tr.cFeedTabArtists),
  ('calendar', tr.cFeedTabCalendar),
  ('exhibitions', tr.cFeedTabExhibitions),
];

/// 내 피드: profile header, my impressions, collections, liked artists and calendar.
class MyFeedPage extends StatefulWidget {
  const MyFeedPage({super.key, this.initialTab = 'posts', this.initialDate});
  final String initialTab;
  final String? initialDate;
  @override
  State<MyFeedPage> createState() => _MyFeedPageState();
}

class _MyFeedPageState extends State<MyFeedPage> {
  late String tab = feedTabs.any((t) => t.$1 == widget.initialTab)
      ? widget.initialTab
      : 'posts';

  @override
  Widget build(BuildContext context) {
    final s = ArtlogScope.of(context);
    if (!s.authenticated) {
      return PageWidth(
        vertical: 40,
        child: EmptyView(
          tr.cFeedLoggedOut,
          action: ArtButton(tr.cCommonLogin, onTap: () => ensureLogin(context)),
        ),
      );
    }
    return PageWidth(
      vertical: 40,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          KeyedSubtree(
            key: ValueKey('header/${s.userKey}/${s.socialRevision}'),
            child: const _MyHeader(),
          ),
          const SizedBox(height: 32),
          UnderlineTabs(
            keyPrefix: 'profile-tab-',
            items: feedTabs,
            selected: tab,
            onSelected: (v) => setState(() => tab = v),
          ),
          const SizedBox(height: 28),
          Entrance(
            key: ValueKey('${s.userKey}/$tab'),
            rise: 14,
            duration: const Duration(milliseconds: 520),
            child: switch (tab) {
              'collections' => const CollectionWorkspace(),
              'artists' => const _LikedArtists(),
              'calendar' => FeedCalendar(initialDate: widget.initialDate),
              'exhibitions' => const _VisitedExhibitions(),
              _ => const _ImpressionList(),
            },
          ),
        ],
      ),
    );
  }
}

/// Nickname, AI one-line introduction and follow counts for the signed-in member.
class _MyHeader extends StatefulWidget {
  const _MyHeader();
  @override
  State<_MyHeader> createState() => _MyHeaderState();
}

class _MyHeaderState extends State<_MyHeader> {
  Future<PublicMember>? social;
  TasteIntro? taste;
  bool generating = false;
  String? tasteError;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (social != null) return;
    final s = ArtlogScope.of(context);
    social = s.mySocial();
    s.taste().then(
      (t) {
        if (mounted) setState(() => taste = t);
      },
      onError: (Object e) {
        if (mounted) setState(() => tasteError = ArtlogState.message(e));
      },
    );
  }

  Future<void> generate() async {
    if (generating) return;
    final s = ArtlogScope.of(context), identity = s.userKey;
    setState(() {
      generating = true;
      tasteError = null;
    });
    try {
      final intro = await s.taste(generate: true);
      if (mounted && s.userKey == identity) setState(() => taste = intro);
    } catch (e) {
      if (mounted && s.userKey == identity) {
        setState(() => tasteError = ArtlogState.message(e));
      }
    } finally {
      if (mounted) setState(() => generating = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = ArtlogScope.of(context);
    final nickname = s.memberProfile?.nickname ?? '';
    return FutureBuilder<PublicMember>(
      future: social,
      builder: (context, snapshot) {
        final member = snapshot.data;
        final name = nickname.isNotEmpty
            ? nickname
            : member?.nickname ?? tr.cFeedMyFeed;
        final intro = taste?.summary;
        return MemberHeader(
          name: name,
          member: member,
          intro: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                crossAxisAlignment: CrossAxisAlignment.center,
                children: [
                  Flexible(
                    child: Text(
                      intro ??
                          (s.config.demo
                              ? tr.cFeedIntroDemo
                              : tr.cFeedIntroHint),
                      key: const ValueKey('feed-ai-intro'),
                      maxLines: isEnglish ? 2 : 1,
                      overflow: TextOverflow.ellipsis,
                      style: sans(
                        13,
                        height: 1.3,
                        color: intro == null ? muted : ink,
                      ),
                    ),
                  ),
                  if (!s.config.demo) ...[
                    const SizedBox(width: 6),
                    SizedBox(
                      width: 24,
                      height: 24,
                      child: IconButton(
                        key: const ValueKey('feed-ai-intro-refresh'),
                        tooltip: intro == null
                            ? tr.cFeedIntroCreate
                            : tr.cFeedIntroUpdate,
                        onPressed: generating ? null : generate,
                        padding: EdgeInsets.zero,
                        style: IconButton.styleFrom(
                          minimumSize: const Size(24, 24),
                          fixedSize: const Size(24, 24),
                          padding: EdgeInsets.zero,
                          backgroundColor: Colors.transparent,
                          side: BorderSide.none,
                        ),
                        icon: generating
                            ? const SizedBox(
                                width: 12,
                                height: 12,
                                child: CircularProgressIndicator(
                                  strokeWidth: 1.5,
                                ),
                              )
                            : Icon(
                                intro == null ? Icons.add : Icons.refresh,
                                size: 15,
                                color: taste?.stale == true ? green : muted,
                              ),
                      ),
                    ),
                  ],
                ],
              ),
              if (tasteError != null)
                Text(tasteError!, style: sans(11, color: warn)),
            ],
          ),
        );
      },
    );
  }
}

/// Shared header for my feed and other members' profiles.
class MemberHeader extends StatelessWidget {
  const MemberHeader({
    super.key,
    required this.name,
    required this.member,
    required this.intro,
    this.action,
  });
  final String name;
  final PublicMember? member;
  final Widget intro;
  final Widget? action;
  @override
  Widget build(BuildContext context) {
    final small = compact(context);
    final m = member;
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Entrance(
          child: Container(
            width: small ? 60 : 84,
            height: small ? 76 : 106,
            alignment: Alignment.center,
            decoration: surfaceDecoration(),
            child: Text(
              name.isEmpty ? 'D' : name.characters.first,
              style: english(small ? 30 : 42),
            ),
          ),
        ),
        SizedBox(width: small ? 18 : 28),
        Expanded(
          child: StaggeredColumn(
            start: const Duration(milliseconds: 100),
            children: [
              const Eyebrow('VIEWER'),
              const SizedBox(height: 8),
              Wrap(
                spacing: 14,
                runSpacing: 8,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  Text(name, style: serif(small ? 26 : 32)),
                  ?action,
                ],
              ),
              const SizedBox(height: 6),
              intro,
              const SizedBox(height: 12),
              if (m != null)
                Wrap(
                  spacing: 18,
                  children: [
                    for (final followers in [false, true])
                      TextButton(
                        key: ValueKey(
                          'member-${followers ? 'followers' : 'following'}',
                        ),
                        style: editorialButtonStyle(
                          quiet: true,
                          minimumSize: const Size(0, 36),
                          padding: const EdgeInsets.symmetric(horizontal: 4),
                        ),
                        onPressed:
                            (followers ? m.followerCount : m.followingCount) ==
                                null
                            ? null
                            : () => showMemberList(
                                context,
                                m,
                                followers: followers,
                              ),
                        child: Text.rich(
                          TextSpan(
                            children: [
                              TextSpan(
                                text: followers
                                    ? tr.cFeedFollowersLabel
                                    : tr.cFeedFollowingLabel,
                                style: sans(13, color: muted),
                              ),
                              TextSpan(
                                text:
                                    '${(followers ? m.followerCount : m.followingCount) ?? tr.cFeedCountHidden}',
                                style: sans(13, weight: FontWeight.w600),
                              ),
                            ],
                          ),
                        ),
                      ),
                  ],
                ),
            ],
          ),
        ),
      ],
    );
  }
}

Future<void> showMemberList(
  BuildContext context,
  PublicMember member, {
  required bool followers,
}) => showDialog<void>(
  context: context,
  builder: (c) => SurfaceDialog(
    title: Text(
      followers ? tr.cFeedFollowers : tr.cFeedFollowing,
      style: serif(22),
    ),
    content: SizedBox(
      width: 380,
      height: 420,
      child: FutureBuilder<List<MemberCard>>(
        future: ArtlogScope.of(
          context,
        ).memberList(member.id, followers: followers),
        builder: (context, snapshot) {
          if (snapshot.hasError) {
            return EmptyView(ArtlogState.message(snapshot.error!));
          }
          if (!snapshot.hasData) {
            return const Center(child: CircularProgressIndicator());
          }
          final rows = snapshot.data!;
          if (rows.isEmpty) {
            return Center(
              child: Text(
                followers ? tr.cFeedNoFollowers : tr.cFeedNoFollowing,
                style: sans(13, color: muted),
              ),
            );
          }
          return ListView(
            children: [
              for (final r in rows)
                ListTile(
                  key: ValueKey('member-row-${r.id}'),
                  leading: CircleAvatar(
                    backgroundColor: soft,
                    child: Text(
                      r.nickname.isEmpty ? 'D' : r.nickname.characters.first,
                      style: sans(13, weight: FontWeight.w600),
                    ),
                  ),
                  title: Text(r.nickname, style: sans(14)),
                  trailing: const Icon(Icons.chevron_right, size: 18),
                  onTap: () {
                    Navigator.pop(c);
                    context.go('/user/${Uri.encodeComponent(r.id)}');
                  },
                ),
            ],
          );
        },
      ),
    ),
    actions: [
      TextButton(
        onPressed: () => Navigator.pop(c),
        child: Text(tr.cCommonClose),
      ),
    ],
  ),
);

/// My impressions as a list: artist, title and one line, private ones locked.
class _ImpressionList extends StatefulWidget {
  const _ImpressionList();
  @override
  State<_ImpressionList> createState() => _ImpressionListState();
}

class _ImpressionListState extends State<_ImpressionList> {
  List<DiaryEntry> entries = [];
  String? cursor, error;
  bool loading = false, started = false, more = true;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (started) return;
    started = true;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) load();
    });
  }

  Future<void> load({bool reset = false}) async {
    if (loading) return;
    final s = ArtlogScope.of(context), identity = s.userKey;
    setState(() {
      loading = true;
      error = null;
      if (reset) {
        entries = [];
        cursor = null;
        more = true;
      }
    });
    try {
      final page = await s.critiques(cursor: cursor);
      if (!mounted || s.userKey != identity) return;
      setState(() {
        entries.addAll(page.entries);
        cursor = page.cursor;
        more = cursor != null;
      });
    } catch (e) {
      if (mounted && s.userKey == identity) {
        setState(() => error = ArtlogState.message(e));
      }
    } finally {
      if (mounted) setState(() => loading = false);
    }
  }

  @override
  Widget build(BuildContext context) => ImpressionRows(
    entries: entries,
    loading: loading,
    error: error,
    hasMore: more,
    onMore: load,
    onRefresh: () => load(reset: true),
    emptyMessage: tr.cFeedNoImpressions,
  );
}

/// List rows without images. Used on my feed and other members' profiles.
class ImpressionRows extends StatelessWidget {
  const ImpressionRows({
    super.key,
    required this.entries,
    required this.loading,
    required this.error,
    required this.hasMore,
    required this.onMore,
    required this.onRefresh,
    required this.emptyMessage,
    this.onOpen,
  });
  final List<DiaryEntry> entries;
  final bool loading, hasMore;
  final String? error;
  final VoidCallback onMore, onRefresh;
  final ValueChanged<DiaryEntry>? onOpen;
  final String emptyMessage;

  @override
  Widget build(BuildContext context) {
    final s = ArtlogScope.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            Expanded(
              child: Text(
                tr.cFeedImpressionCount(entries.length),
                style: serif(22),
              ),
            ),
            IconButton(
              tooltip: tr.cFeedRefreshImpressions,
              onPressed: loading ? null : onRefresh,
              icon: const Icon(Icons.refresh),
            ),
          ],
        ),
        const SizedBox(height: 8),
        if (!loading && error == null && entries.isEmpty)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 28),
            child: Text(emptyMessage, style: sans(13, color: muted)),
          ),
        for (final (i, e) in entries.indexed)
          Entrance(
            key: ValueKey('impression-row-${e.id}'),
            delay: Duration(milliseconds: 50 * i.clamp(0, 8)),
            rise: 12,
            child: DecoratedBox(
              decoration: const BoxDecoration(
                border: Border(bottom: BorderSide(color: line)),
              ),
              child: ListTile(
                contentPadding: const EdgeInsets.symmetric(
                  horizontal: 4,
                  vertical: 6,
                ),
                onTap: onOpen == null
                    ? (e.artwork == null
                          ? null
                          : () => context.go('/artwork/${e.artwork!.id}'))
                    : () => onOpen!(e),
                title: Text(
                  e.artwork == null
                      ? tr.cFeedNoArtwork
                      : '${e.artwork!.artistName.isEmpty ? s.artistName(e.artwork!) : e.artwork!.artistName} · ${e.artwork!.title}',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: sans(12, color: muted),
                ),
                subtitle: Text(
                  e.content.replaceAll('\n', ' '),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: sans(14, color: ink),
                ),
                trailing: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    if (!e.isPublic)
                      Tooltip(
                        message: tr.cFeedPrivateImpression,
                        child: const Icon(
                          Icons.lock_outline,
                          size: 16,
                          color: muted,
                        ),
                      ),
                    const SizedBox(width: 8),
                    Text(
                      e.date.replaceAll('-', '.'),
                      style: sans(11, color: muted),
                    ),
                    ImpressionDeleteButton(
                      entry: e,
                      onDeleted: onRefresh,
                      enabled: !loading,
                    ),
                  ],
                ),
              ),
            ),
          ),
        if (error != null)
          EmptyView(
            error!,
            action: ArtButton(tr.cCommonRetry, onTap: onMore),
          ),
        if (loading)
          const Padding(
            padding: EdgeInsets.all(20),
            child: Center(child: CircularProgressIndicator()),
          ),
        if (hasMore && !loading && error == null && entries.isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(top: 18),
            child: Center(
              child: ArtButton(
                tr.cFeedMoreImpressions,
                outline: true,
                onTap: onMore,
              ),
            ),
          ),
      ],
    );
  }
}

class _LikedArtists extends StatelessWidget {
  const _LikedArtists();
  @override
  Widget build(BuildContext context) {
    final s = ArtlogScope.of(context);
    final artists = s.followedArtists;
    if (artists.isEmpty) {
      return EmptyView(
        tr.cFeedNoLikedArtists,
        action: ArtButton(
          tr.cFeedBrowseArtists,
          onTap: () => context.go('/artworks?view=artists'),
        ),
      );
    }
    return Column(
      children: [
        for (final (i, a) in artists.indexed)
          Entrance(
            key: ValueKey(a.id),
            delay: Duration(milliseconds: 50 * i.clamp(0, 8)),
            rise: 12,
            child: ListTile(
              leading: SizedBox(
                width: 46,
                height: 52,
                child: ArtImage(s.representativeImage(a)),
              ),
              title: Text(a.names.$1, style: english(17)),
              subtitle: a.names.$2.isEmpty
                  ? null
                  : Text(a.names.$2, style: sans(12, color: muted)),
              trailing: LikeButton(
                compactIcon: true,
                liked: true,
                subject: a.name,
                onPressed: s.pendingFollows.contains(a.id)
                    ? null
                    : () => likeArtist(context, a),
              ),
              onTap: () => context.go('/artist/${a.id}'),
            ),
          ),
      ],
    );
  }
}

/// Exhibitions where I confirmed my location, latest visit first.
class _VisitedExhibitions extends StatefulWidget {
  const _VisitedExhibitions();
  @override
  State<_VisitedExhibitions> createState() => _VisitedExhibitionsState();
}

class _VisitedExhibitionsState extends State<_VisitedExhibitions> {
  Future<List<ExhibitionVisit>>? request;
  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    request ??= ArtlogScope.of(context).api.exhibitionVisits();
  }

  @override
  Widget build(BuildContext context) => FutureBuilder<List<ExhibitionVisit>>(
    future: request,
    builder: (context, snap) {
      if (snap.hasError) {
        return EmptyView(
          tr.cFeedVisitsError,
          description: ArtlogState.message(snap.error!),
        );
      }
      final visits = snap.data;
      if (visits == null) {
        return const Padding(
          padding: EdgeInsets.symmetric(vertical: 60),
          child: Center(child: CircularProgressIndicator()),
        );
      }
      if (visits.isEmpty) {
        return EmptyView(
          tr.cFeedNoVisits,
          description: tr.cFeedNoVisitsHint,
        );
      }
      return Column(
        children: [
          for (final v in visits)
            ListTile(
              key: ValueKey('visited-${v.slug}'),
              contentPadding: EdgeInsets.zero,
              title: Text(keepWords(v.title), style: serif(17, height: 1.4)),
              subtitle: Text(
                [
                  if (v.venueName.isNotEmpty) v.venueName,
                  tr.cFeedVisitedOn(v.visitedOn.replaceAll('-', '.')),
                ].join(' · '),
                style: sans(12, color: muted),
              ),
              trailing: Text(
                v.hasReview ? tr.cFeedReviewed : tr.cFeedNotReviewed,
                style: sans(12, color: v.hasReview ? ink : muted),
              ),
              onTap: () => context.go(exhibitionPath(v.slug)),
            ),
        ],
      );
    },
  );
}

/// Liked artworks shown as the default collection.
class LikedCollectionPage extends StatelessWidget {
  const LikedCollectionPage({super.key});
  @override
  Widget build(BuildContext context) {
    final s = ArtlogScope.of(context);
    return PageWidth(
      vertical: 40,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          TextButton.icon(
            onPressed: () => context.go('/library?tab=collections'),
            icon: const Icon(Icons.arrow_back, size: 16),
            label: Text(tr.cFeedTabFolders),
          ),
          const SizedBox(height: 18),
          PageHeader(
            eyebrow: 'DEFAULT FOLDER',
            title: tr.cFeedLikedWorks,
            subtitle: tr.cFeedLikedSubtitle,
          ),
          const SizedBox(height: 28),
          if (!s.authenticated)
            EmptyView(
              tr.cFeedLoginToView,
              action: ArtButton(
                tr.cCommonLogin,
                onTap: () => ensureLogin(context),
              ),
            )
          else if (s.likedWorks.isEmpty)
            EmptyView(
              tr.cFeedNoLikedWorks,
              action: ArtButton(
                tr.cCommonBrowseArtworks,
                onTap: () => context.go('/artworks'),
              ),
            )
          else
            ArtworkGrid(s.likedWorks),
        ],
      ),
    );
  }
}

/// Another member's public profile.
class MemberPage extends StatefulWidget {
  const MemberPage({super.key, required this.id});
  final String id;
  @override
  State<MemberPage> createState() => _MemberPageState();
}

class _MemberPageState extends State<MemberPage> {
  Future<PublicMember>? future;
  PublicMember? current;
  List<DiaryEntry> entries = [];
  String? cursor, error, identity;
  bool loading = false, more = true, following = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final s = ArtlogScope.of(context);
    final next = '${s.userKey}/${s.authenticated}/${s.socialRevision}';
    if (identity == next) return;
    final first = identity == null;
    identity = next;
    future = s.member(widget.id).then((m) => current = m);
    if (first) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) load();
      });
    }
  }

  Future<void> load({bool reset = false}) async {
    if (loading) return;
    final s = ArtlogScope.of(context);
    setState(() {
      loading = true;
      error = null;
      if (reset) {
        entries = [];
        cursor = null;
      }
    });
    try {
      final page = await s.memberDiary(widget.id, cursor: cursor);
      if (!mounted) return;
      setState(() {
        entries.addAll(page.entries);
        cursor = page.nextCursor;
        more = cursor != null;
      });
    } catch (e) {
      if (mounted) setState(() => error = ArtlogState.message(e));
    } finally {
      if (mounted) setState(() => loading = false);
    }
  }

  Future<void> toggleFollow(PublicMember m) async {
    if (!await ensureLogin(context) || !mounted) return;
    setState(() => following = true);
    try {
      await ArtlogScope.of(context).followMember(m.id, !m.isFollowing);
    } catch (e) {
      if (mounted) showError(context, e);
    } finally {
      if (mounted) setState(() => following = false);
    }
  }

  @override
  Widget build(BuildContext context) => PageWidth(
    vertical: 40,
    child: FutureBuilder<PublicMember>(
      future: future,
      builder: (context, snapshot) {
        final m = snapshot.data ?? current;
        if (snapshot.hasError && m == null) {
          return EmptyView(
            ArtlogState.message(snapshot.error!),
            action: ArtButton(
              tr.cFeedToCommunity,
              onTap: () => context.go('/community'),
            ),
          );
        }
        if (m == null) {
          return const SizedBox(
            height: 300,
            child: Center(child: CircularProgressIndicator()),
          );
        }
        return Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            MemberHeader(
              name: m.nickname,
              member: m,
              intro: Text(
                m.intro ?? tr.cFeedNoIntro,
                key: const ValueKey('member-intro'),
                style: sans(13, color: m.intro == null ? muted : ink),
              ),
              action: m.isMe
                  ? OutlinedButton(
                      onPressed: () => context.go('/library'),
                      child: Text(tr.cFeedToMyFeed),
                    )
                  : ArtButton(
                      m.isFollowing ? tr.cFeedFollowing : tr.cFeedFollow,
                      key: const ValueKey('member-follow'),
                      outline: m.isFollowing,
                      icon: m.isFollowing ? Icons.check : Icons.person_add_alt,
                      onTap: following ? null : () => toggleFollow(m),
                    ),
            ),
            const SizedBox(height: 32),
            const DrawnRule(),
            const SizedBox(height: 24),
            ImpressionRows(
              entries: entries,
              loading: loading,
              error: error,
              hasMore: more,
              onMore: load,
              onRefresh: () => load(reset: true),
              emptyMessage: tr.cFeedNoPublic,
            ),
          ],
        );
      },
    ),
  );
}
