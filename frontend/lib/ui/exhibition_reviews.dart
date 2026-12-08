import 'package:flutter/material.dart';
import 'package:intl/intl.dart' show DateFormat;
import '../exhibition.dart';
import '../l10n/strings.dart';
import '../state.dart';
import 'collection_workspace.dart';
import 'design.dart';

String _reviewDate(String iso) {
  // The server sends naive UTC; without a zone Dart would read it as local.
  final zoned = RegExp(r'(Z|[+-]\d\d:?\d\d)$').hasMatch(iso);
  final d = DateTime.tryParse(zoned ? iso : '${iso}Z')?.toLocal();
  if (d == null) return '';
  if (isEnglish) return DateFormat.yMMMd('en_US').format(d);
  String two(int v) => v.toString().padLeft(2, '0');
  return '${d.year}.${two(d.month)}.${two(d.day)}';
}

/// Reviews of one exhibition: anyone reads them, open or ended. Writing needs
/// a member who confirmed their location at the venue within 30 days; the
/// server says why not in [MyExhibitionReview.reason].
class ExhibitionReviews extends StatefulWidget {
  const ExhibitionReviews(this.slug, {super.key, this.ended = false});
  final String slug;
  final bool ended;
  @override
  State<ExhibitionReviews> createState() => _ExhibitionReviewsState();
}

class _ExhibitionReviewsState extends State<ExhibitionReviews> {
  final input = TextEditingController();
  List<ExhibitionReview> reviews = [];
  int? nextCursor;
  bool loading = true, loadingMore = false, busy = false, editing = false;
  String? error, myError;
  MyExhibitionReview? mine;
  // The account the composer was loaded for; signing in reloads it.
  String? loadedFor;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final s = ArtlogScope.of(context);
    // visitRevision: a guest's visits just moved here, so writing may open.
    final account = '${s.userKey}/${s.authenticated}/${s.visitRevision}';
    if (loadedFor == null) _loadList();
    if (loadedFor != account) {
      loadedFor = account;
      _loadMine(s);
    }
  }

  @override
  void dispose() {
    input.dispose();
    super.dispose();
  }

  Future<void> _loadList() async {
    try {
      final page = await ArtlogScope.of(
        context,
      ).api.exhibitionReviews(widget.slug);
      if (!mounted) return;
      setState(() {
        reviews = page.items;
        nextCursor = page.nextCursor;
        loading = false;
      });
    } catch (e) {
      if (mounted) {
        setState(() {
          error = ArtlogState.message(e);
          loading = false;
        });
      }
    }
  }

  Future<void> _more() async {
    final cursor = nextCursor;
    if (cursor == null || loadingMore) return;
    setState(() => loadingMore = true);
    try {
      final page = await ArtlogScope.of(
        context,
      ).api.exhibitionReviews(widget.slug, beforeId: cursor);
      if (!mounted) return;
      setState(() {
        reviews = [...reviews, ...page.items];
        nextCursor = page.nextCursor;
      });
    } catch (e) {
      if (mounted) showError(context, e);
    } finally {
      if (mounted) setState(() => loadingMore = false);
    }
  }

  Future<void> _loadMine(ArtlogState s) async {
    // Called from didChangeDependencies, which rebuilds anyway.
    mine = null;
    myError = null;
    editing = false;
    // The endpoint needs a token; without any session the prompt is enough.
    if (!s.hasVisitor) return;
    final account = loadedFor;
    try {
      final result = await s.api.myExhibitionReview(widget.slug);
      if (mounted && loadedFor == account) setState(() => mine = result);
    } catch (e) {
      if (mounted && loadedFor == account) {
        setState(() => myError = ArtlogState.message(e));
      }
    }
  }

  Future<void> _save() async {
    final content = input.text.trim();
    if (content.isEmpty || busy) return;
    setState(() => busy = true);
    try {
      final saved = await ArtlogScope.of(
        context,
      ).api.saveExhibitionReview(widget.slug, content);
      if (!mounted) return;
      setState(() {
        mine = MyExhibitionReview(saved, true, null);
        editing = false;
        reviews = [saved, ...reviews.where((r) => r.id != saved.id)];
      });
    } catch (e) {
      if (mounted) showError(context, e);
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> _delete() async {
    final s = ArtlogScope.of(context);
    final own = mine?.review;
    if (own == null || busy) return;
    final yes = await showDialog<bool>(
      context: context,
      builder: (dialog) => AccountGuard(
        state: s,
        child: SurfaceDialog(
          title: Text(tr.dReviewDeleteTitle, style: serif(21)),
          content: Text(tr.dReviewDeleteBody, style: sans(13)),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialog, false),
              child: Text(tr.dCommonCancel),
            ),
            TextButton(
              onPressed: () => Navigator.pop(dialog, true),
              child: Text(tr.dReviewDelete),
            ),
          ],
        ),
      ),
    );
    if (yes != true || !mounted) return;
    setState(() => busy = true);
    try {
      await s.api.deleteExhibitionReview(widget.slug);
      if (!mounted) return;
      setState(() {
        reviews = reviews.where((r) => r.id != own.id).toList();
        mine = MyExhibitionReview(null, mine!.canWrite, mine!.reason);
        input.clear();
      });
    } catch (e) {
      if (mounted) showError(context, e);
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Widget _composer(ArtlogState s) {
    final m = mine;
    // Guests look signed out, so they get the same prompt to connect.
    if (!s.authenticated || m?.reason == 'guest') {
      return _Notice(
        tr.dReviewConnectPrompt,
        action: ArtButton(
          key: const ValueKey('review-login'),
          s.isGuest ? tr.dReviewConnect : tr.dReviewLogin,
          outline: true,
          onTap: () => ensureLogin(context),
        ),
      );
    }
    if (myError != null) return _Notice(myError!);
    if (m == null) return const SizedBox.shrink();
    final own = m.review;
    if (own != null && !editing) {
      return Container(
        key: const ValueKey('review-mine'),
        padding: const EdgeInsets.all(20),
        decoration: BoxDecoration(border: Border.all(color: line)),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(tr.dReviewMine, style: sans(12, color: muted)),
            const SizedBox(height: 8),
            Text(own.content, style: sans(14, height: 1.8)),
            const SizedBox(height: 8),
            Wrap(
              spacing: 4,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                if (m.canWrite)
                  TextButton(
                    key: const ValueKey('review-edit'),
                    onPressed: busy
                        ? null
                        : () => setState(() {
                            input.text = own.content;
                            editing = true;
                          }),
                    child: Text(tr.dReviewEdit),
                  ),
                TextButton(
                  key: const ValueKey('review-delete'),
                  onPressed: busy ? null : _delete,
                  child: Text(tr.dReviewDelete),
                ),
              ],
            ),
            if (!m.canWrite && m.reason == 'expired')
              Text(tr.dReviewEditExpired, style: sans(12, color: muted)),
          ],
        ),
      );
    }
    if (!m.canWrite) {
      return _Notice(switch (m.reason) {
        'expired' => tr.dReviewWriteExpired,
        _ => tr.dReviewVisitorsOnly,
      });
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        TextField(
          key: const ValueKey('review-input'),
          controller: input,
          enabled: !busy,
          maxLength: 1000,
          minLines: 3,
          maxLines: 8,
          style: sans(14),
          decoration: InputDecoration(
            hintText: tr.dReviewHint,
            hintStyle: sans(13, color: muted),
          ),
        ),
        const SizedBox(height: 12),
        Wrap(
          spacing: 12,
          runSpacing: 8,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            ArtButton(
              key: const ValueKey('review-save'),
              busy
                  ? tr.dReviewSaving
                  : (editing ? tr.dReviewSaveEdit : tr.dReviewSubmit),
              onTap: busy ? null : _save,
            ),
            if (editing)
              TextButton(
                onPressed: busy ? null : () => setState(() => editing = false),
                child: Text(tr.dCommonCancel),
              ),
          ],
        ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final s = ArtlogScope.of(context);
    return Column(
      key: const ValueKey('exhibition-reviews'),
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SectionTitle(eyebrow: 'REVIEWS', title: tr.dReviewTitle),
        const SizedBox(height: 20),
        _composer(s),
        const SizedBox(height: 24),
        if (loading)
          const Padding(
            padding: EdgeInsets.symmetric(vertical: 32),
            child: Center(child: CircularProgressIndicator()),
          )
        else if (error != null)
          Text(error!, style: sans(13, color: muted))
        else if (reviews.isEmpty)
          Text(
            widget.ended ? tr.dReviewNoneEnded : tr.dReviewNone,
            style: sans(13, color: muted),
          )
        else ...[
          for (final r in reviews) _ReviewRow(r),
          if (nextCursor != null)
            Padding(
              padding: const EdgeInsets.only(top: 16),
              child: Center(
                child: TextButton(
                  key: const ValueKey('reviews-more'),
                  onPressed: loadingMore ? null : _more,
                  child: Text(
                    loadingMore ? tr.dReviewLoading : tr.dReviewMore,
                  ),
                ),
              ),
            ),
        ],
      ],
    );
  }
}

class _Notice extends StatelessWidget {
  const _Notice(this.message, {this.action});
  final String message;
  final Widget? action;
  @override
  Widget build(BuildContext context) => Container(
    key: const ValueKey('review-notice'),
    padding: const EdgeInsets.all(20),
    decoration: BoxDecoration(border: Border.all(color: line)),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(message, style: sans(14, height: 1.7)),
        if (action != null) ...[const SizedBox(height: 14), action!],
      ],
    ),
  );
}

class _ReviewRow extends StatelessWidget {
  const _ReviewRow(this.review);
  final ExhibitionReview review;
  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(vertical: 16),
    decoration: const BoxDecoration(
      border: Border(bottom: BorderSide(color: line)),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          [
            review.authorNickname,
            _reviewDate(review.createdAt),
            if (review.edited) tr.dReviewEdited,
          ].where((v) => v.isNotEmpty).join(' · '),
          style: sans(12, color: muted),
        ),
        const SizedBox(height: 6),
        Text(keepWords(review.content), style: sans(14, height: 1.8)),
      ],
    ),
  );
}
