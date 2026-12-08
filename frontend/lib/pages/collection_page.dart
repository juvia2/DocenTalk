import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import '../l10n/strings.dart';
import '../models.dart';
import '../mypage.dart';
import '../state.dart';
import '../ui/design.dart';
import '../ui/collection_workspace.dart';

class CollectionPage extends StatefulWidget {
  const CollectionPage({super.key, required this.id});
  final String id;
  @override
  State<CollectionPage> createState() => _CollectionPageState();
}

class _CollectionPageState extends State<CollectionPage> {
  final search = TextEditingController();
  final searchKey = GlobalKey();
  ArtCollection? group;
  List<Artwork> works = [];
  String? identity, cursor, error;
  int serial = 0;
  bool loading = true, managing = false;
  final Set<String> busy = {};

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final s = ArtlogScope.of(context);
    final next = '${s.userKey}/${s.authenticated}';
    if (identity == next) return;
    identity = next;
    ++serial;
    group = null;
    works = [];
    cursor = error = null;
    busy.clear();
    search.clear();
    managing = false;
    loading = s.authenticated;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted && s.authenticated) load(reset: true);
    });
  }

  @override
  void dispose() {
    ++serial;
    search.dispose();
    super.dispose();
  }

  Future<void> load({bool reset = false}) async {
    final s = ArtlogScope.of(context), owner = identity, request = ++serial;
    setState(() {
      loading = true;
      error = null;
    });
    try {
      final groups = await s.collections(force: reset);
      if (!mounted || request != serial || identity != owner) return;
      final collection = groups.where((c) => c.id == widget.id).firstOrNull;
      if (collection == null) {
        setState(() {
          group = null;
          works = [];
          cursor = null;
        });
        return;
      }
      final page = await s.collectionItems(
        widget.id,
        cursor: reset ? null : cursor,
      );
      if (!mounted || request != serial || identity != owner) return;
      setState(() {
        group = collection;
        works = {
          for (final a in [...(reset ? <Artwork>[] : works), ...page.items])
            a.id: a,
        }.values.toList();
        cursor = page.cursor;
      });
    } catch (e) {
      if (mounted && request == serial && identity == owner) {
        setState(() => error = ArtlogState.message(e));
      }
    } finally {
      if (mounted && request == serial && identity == owner) {
        setState(() => loading = false);
      }
    }
  }

  Future<void> collect(Artwork art, {bool remove = false}) async {
    if (loading || busy.isNotEmpty) return;
    final s = ArtlogScope.of(context), owner = identity;
    setState(() => busy.add(art.id));
    try {
      await s.collect(widget.id, art.id, remove: remove);
      if (!mounted || identity != owner) return;
      await load(reset: true);
      if (!mounted || identity != owner) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(remove ? tr.dCollectionRemoved : tr.dCollectionAdded),
        ),
      );
    } catch (e) {
      if (mounted && identity == owner) showError(context, e);
    } finally {
      if (mounted && identity == owner) setState(() => busy.remove(art.id));
    }
  }

  Future<void> edit() async {
    final s = ArtlogScope.of(context), owner = identity;
    final changed = await editCollection(context, s, collection: group);
    if (changed != null && mounted && identity == owner) {
      await load(reset: true);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = ArtlogScope.of(context);
    if (!s.authenticated) {
      return PageWidth(
        vertical: 40,
        child: EmptyView(
          tr.dCollectionLoginRequired,
          action: ArtButton(tr.dCommonLogin, onTap: () => ensureLogin(context)),
        ),
      );
    }
    if (group == null) {
      return PageWidth(
        vertical: 48,
        child: loading
            ? const Center(child: CircularProgressIndicator())
            : EmptyView(
                error ?? tr.dCollectionNotFound,
                description: error == null
                    ? tr.dCollectionNotFoundDetail
                    : '',
                action: ArtButton(
                  error == null ? tr.dCollectionToFolders : tr.dCommonReload,
                  onTap: error == null
                      ? () => context.go('/library?tab=collections')
                      : () => load(reset: true),
                ),
              ),
      );
    }
    final c = group!;
    final q = search.text.trim().toLowerCase();
    final results = q.isEmpty
        ? <Artwork>[]
        : s.artworks
              .where(
                (a) =>
                    '${a.title} ${s.artistName(a)}'.toLowerCase().contains(q),
              )
              .take(8)
              .toList();
    final known = {...c.artworkIds, ...works.map((a) => a.id)};
    final cover = c.previews.firstOrNull ?? works.firstOrNull;
    return PageWidth(
      vertical: 28,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Align(
            alignment: Alignment.centerLeft,
            child: TextButton.icon(
              key: const ValueKey('collection-back'),
              onPressed: () => context.canPop()
                  ? context.pop()
                  : context.go('/library?tab=collections'),
              icon: const Icon(Icons.arrow_back, size: 17),
              label: Text(tr.dCollectionFolders),
            ),
          ),
          const SizedBox(height: 20),
          Container(
            key: const ValueKey('collection-exhibition-header'),
            padding: EdgeInsets.all(compact(context) ? 24 : 40),
            decoration: surfaceDecoration(),
            child: LayoutBuilder(
              builder: (context, bounds) {
                final title = StaggeredColumn(
                  children: [
                    const Eyebrow('A PERSONAL EXHIBITION', color: museumMuted),
                    const SizedBox(height: 18),
                    Text(
                      keepWords(c.name),
                      style: serif(
                        compact(context) ? 28 : 38,
                        color: museumText,
                        height: 1.4,
                      ),
                    ),
                    const SizedBox(height: 14),
                    Text(
                      keepWords(
                        c.description.isEmpty
                            ? tr.dCollectionDefaultDescription
                            : c.description,
                      ),
                      style: sans(13, color: museumMuted),
                    ),
                    const SizedBox(height: 22),
                    Wrap(
                      spacing: 18,
                      runSpacing: 8,
                      children: [
                        Text(
                          tr.dCollectionWorkCount(c.count),
                          style: sans(12, color: museumText),
                        ),
                        Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            const Icon(
                              Icons.lock_outline,
                              size: 14,
                              color: museumMuted,
                            ),
                            const SizedBox(width: 5),
                            Text(
                              tr.dCollectionPrivate,
                              style: const TextStyle(
                                fontSize: 12,
                                color: museumMuted,
                              ),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ],
                );
                if (bounds.maxWidth < 720 || cover == null) return title;
                return Row(
                  children: [
                    Expanded(child: title),
                    const SizedBox(width: 48),
                    SizedBox(
                      key: const ValueKey('collection-cover'),
                      width: 320,
                      height: 210,
                      child: ArtImage(cover.image, label: cover.title),
                    ),
                  ],
                );
              },
            ),
          ),
          const SizedBox(height: 28),
          Wrap(
            alignment: WrapAlignment.spaceBetween,
            spacing: 12,
            runSpacing: 10,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              Text(tr.dCollectionWorksHeading, style: serif(24)),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  TextButton.icon(
                    onPressed: loading || busy.isNotEmpty ? null : edit,
                    icon: const Icon(Icons.edit_outlined, size: 16),
                    label: Text(tr.dCollectionEditIntro),
                  ),
                  TextButton.icon(
                    onPressed: loading || busy.isNotEmpty
                        ? null
                        : () => setState(() => managing = !managing),
                    icon: Icon(managing ? Icons.check : Icons.tune, size: 16),
                    label: Text(
                      managing
                          ? tr.dCollectionManageDone
                          : tr.dCollectionManage,
                    ),
                  ),
                  ArtButton(
                    tr.dCollectionAddWork,
                    icon: Icons.add,
                    onTap: () => Scrollable.ensureVisible(
                      searchKey.currentContext!,
                      alignment: .2,
                      duration: reduceMotion(context)
                          ? Duration.zero
                          : const Duration(milliseconds: 400),
                    ),
                  ),
                ],
              ),
            ],
          ),
          const SizedBox(height: 24),
          if (error != null)
            EmptyView(
              error!,
              action: ArtButton(
                tr.dCommonRetry,
                onTap: () => load(reset: true),
              ),
            ),
          if (works.isEmpty && !loading)
            EmptyView(
              tr.dCollectionEmpty,
              description: tr.dCollectionEmptyDetail,
            ),
          LayoutBuilder(
            builder: (context, bounds) {
              final desiredColumns = bounds.maxWidth >= 1000
                  ? 3
                  : bounds.maxWidth >= 340
                  ? 2
                  : 1;
              final columns = desiredColumns.clamp(1, works.length.clamp(1, 3));
              final gap = compact(context) ? 16.0 : 28.0;
              final width = ((bounds.maxWidth - gap * (columns - 1)) / columns)
                  .clamp(0.0, columns == 1 ? 560.0 : double.infinity);
              return Wrap(
                alignment: WrapAlignment.center,
                spacing: gap,
                runSpacing: 22,
                children: [
                  for (final (i, art) in works.indexed)
                    SizedBox(
                      width: width,
                      child: ScrollReveal(
                        key: ValueKey('collection-art-${art.id}'),
                        order: i % columns,
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            ArtworkCard(art),
                            if (managing)
                              OutlinedButton.icon(
                                onPressed: loading || busy.isNotEmpty
                                    ? null
                                    : () => collect(art, remove: true),
                                icon: const Icon(
                                  Icons.remove_circle_outline,
                                  size: 17,
                                ),
                                label: Text(
                                  busy.contains(art.id)
                                      ? tr.dCollectionChanging
                                      : tr.dCollectionRemoveWork,
                                ),
                              ),
                          ],
                        ),
                      ),
                    ),
                ],
              );
            },
          ),
          if (loading)
            const Padding(
              padding: EdgeInsets.all(24),
              child: Center(child: CircularProgressIndicator()),
            ),
          if (cursor != null && !loading)
            Center(
              child: ArtButton(
                tr.dCollectionMore,
                outline: true,
                onTap: () => load(),
              ),
            ),
          const SizedBox(height: 44),
          const Divider(),
          const SizedBox(height: 24),
          Text(tr.dCollectionSearchHeading, style: serif(24)),
          const SizedBox(height: 10),
          Text(tr.dCollectionSearchHelp, style: sans(12, color: muted)),
          const SizedBox(height: 20),
          TextField(
            key: searchKey,
            controller: search,
            onChanged: (_) => setState(() {}),
            decoration: InputDecoration(
              labelText: tr.dCollectionSearchLabel,
              hintText: tr.dCollectionSearchHint,
              prefixIcon: const Icon(Icons.search),
            ),
          ),
          const SizedBox(height: 16),
          if (q.isNotEmpty && results.isEmpty) EmptyView(tr.dCollectionNoMatch),
          for (final art in results)
            ListTile(
              leading: SizedBox(
                width: 48,
                height: 56,
                child: ArtImage(art.image),
              ),
              title: Text(art.title, style: sans(13)),
              subtitle: Text(s.artistName(art), style: sans(11, color: muted)),
              trailing: IconButton(
                tooltip: tr.dCollectionAddTooltip(art.title),
                onPressed: loading || busy.isNotEmpty || known.contains(art.id)
                    ? null
                    : () => collect(art),
                icon: Icon(
                  known.contains(art.id)
                      ? Icons.check
                      : Icons.add_circle_outline,
                ),
              ),
            ),
          const SizedBox(height: 32),
        ],
      ),
    );
  }
}

/// A collection computed from view history. Read-only; it can be saved as a
/// regular collection that the member then edits freely.
class AutoCollectionPage extends StatefulWidget {
  const AutoCollectionPage({super.key, required this.collectionKey});
  final String collectionKey;
  @override
  State<AutoCollectionPage> createState() => _AutoCollectionPageState();
}

class _AutoCollectionPageState extends State<AutoCollectionPage> {
  Future<(AutoCollection, List<Artwork>)>? future;
  String? identity;
  bool saving = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final s = ArtlogScope.of(context);
    final next = '${s.userKey}/${s.authenticated}';
    if (identity == next) return;
    identity = next;
    future = s.authenticated ? s.autoCollection(widget.collectionKey) : null;
  }

  Future<void> save(AutoCollection c, List<Artwork> works) async {
    final s = ArtlogScope.of(context);
    setState(() => saving = true);
    try {
      final saved = await s.saveCollection(
        c.name,
        c.description,
        artworkIds: [for (final a in works) a.id],
      );
      if (!mounted) return;
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(
        SnackBar(content: Text(tr.dCollectionSavedAs(saved.name))),
      );
      context.go('/collection/${Uri.encodeComponent(saved.id)}');
    } catch (e) {
      if (mounted) showError(context, e);
    } finally {
      if (mounted) setState(() => saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = ArtlogScope.of(context);
    return PageWidth(
      vertical: 28,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Align(
            alignment: Alignment.centerLeft,
            child: TextButton.icon(
              onPressed: () => context.canPop()
                  ? context.pop()
                  : context.go('/library?tab=collections'),
              icon: const Icon(Icons.arrow_back, size: 17),
              label: Text(tr.dCollectionFolders),
            ),
          ),
          const SizedBox(height: 20),
          if (!s.authenticated)
            EmptyView(
              tr.dCollectionAutoLoginRequired,
              action: ArtButton(
                tr.dCommonLogin,
                onTap: () => ensureLogin(context),
              ),
            )
          else
            FutureBuilder<(AutoCollection, List<Artwork>)>(
              future: future,
              builder: (context, snap) {
                if (snap.hasError) {
                  return EmptyView(
                    ArtlogState.message(snap.error!),
                    action: ArtButton(
                      tr.dCommonReload,
                      onTap: () => setState(
                        () => future = s.autoCollection(widget.collectionKey),
                      ),
                    ),
                  );
                }
                if (!snap.hasData) {
                  return const Padding(
                    padding: EdgeInsets.all(48),
                    child: Center(child: CircularProgressIndicator()),
                  );
                }
                final (c, works) = snap.data!;
                return Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Container(
                      key: const ValueKey('auto-collection-header'),
                      padding: EdgeInsets.all(compact(context) ? 24 : 40),
                      decoration: surfaceDecoration(),
                      child: LayoutBuilder(
                        builder: (context, bounds) {
                          final title = StaggeredColumn(
                            children: [
                              const Eyebrow(
                                'FROM YOUR VIEWING',
                                color: museumMuted,
                              ),
                              const SizedBox(height: 18),
                              Text(
                                keepWords(c.name),
                                style: serif(
                                  compact(context) ? 28 : 38,
                                  color: museumText,
                                  height: 1.4,
                                ),
                              ),
                              const SizedBox(height: 14),
                              Text(
                                keepWords(c.description),
                                style: sans(13, color: museumMuted),
                              ),
                              const SizedBox(height: 22),
                              Text(
                                tr.dCollectionAutoCount(works.length),
                                style: sans(12, color: museumText),
                              ),
                            ],
                          );
                          if (bounds.maxWidth < 720 || c.cover == null) {
                            return title;
                          }
                          return Row(
                            children: [
                              Expanded(child: title),
                              const SizedBox(width: 48),
                              SizedBox(
                                width: 320,
                                height: 210,
                                child: ArtImage(
                                  c.cover!.image,
                                  label: c.cover!.title,
                                ),
                              ),
                            ],
                          );
                        },
                      ),
                    ),
                    const SizedBox(height: 24),
                    if (works.isEmpty)
                      EmptyView(
                        tr.dCollectionAutoEmpty,
                        action: ArtButton(
                          tr.dCollectionBrowse,
                          onTap: () => context.go('/artworks'),
                        ),
                      )
                    else ...[
                      Align(
                        alignment: Alignment.centerRight,
                        child: ArtButton(
                          saving
                              ? tr.dCollectionSaving
                              : tr.dCollectionSaveAsMine,
                          key: const ValueKey('auto-collection-save'),
                          icon: Icons.bookmark_add_outlined,
                          onTap: saving ? null : () => save(c, works),
                        ),
                      ),
                      const SizedBox(height: 20),
                      ArtworkGrid(works),
                    ],
                  ],
                );
              },
            ),
        ],
      ),
    );
  }
}
