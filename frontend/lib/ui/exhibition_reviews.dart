import 'package:flutter/material.dart';
import '../exhibition.dart';
import '../state.dart';
import 'collection_workspace.dart';
import 'design.dart';

const _connectPrompt = '관람평을 남기려면 계정을 연결해 주세요';

String _reviewDate(String iso) {
  // The server sends naive UTC; without a zone Dart would read it as local.
  final zoned = RegExp(r'(Z|[+-]\d\d:?\d\d)$').hasMatch(iso);
  final d = DateTime.tryParse(zoned ? iso : '${iso}Z')?.toLocal();
  if (d == null) return '';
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
          title: Text('관람평을 지울까요?', style: serif(21)),
          content: Text('지운 관람평은 되돌릴 수 없어요.', style: sans(13)),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialog, false),
              child: const Text('취소'),
            ),
            TextButton(
              onPressed: () => Navigator.pop(dialog, true),
              child: const Text('지우기'),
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
        _connectPrompt,
        action: ArtButton(
          key: const ValueKey('review-login'),
          s.isGuest ? '계정 연결하기' : '로그인하기',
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
            Text('내 관람평', style: sans(12, color: muted)),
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
                    child: const Text('고치기'),
                  ),
                TextButton(
                  key: const ValueKey('review-delete'),
                  onPressed: busy ? null : _delete,
                  child: const Text('지우기'),
                ),
              ],
            ),
            if (!m.canWrite && m.reason == 'expired')
              Text('관람 후 30일이 지나 고칠 수 없어요', style: sans(12, color: muted)),
          ],
        ),
      );
    }
    if (!m.canWrite) {
      return _Notice(switch (m.reason) {
        'expired' => '관람 후 30일이 지나 남길 수 없어요',
        _ => '전시장에서 위치를 확인한 분만 남길 수 있어요',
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
            hintText: '전시를 보고 느낀 점을 남겨 주세요',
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
              busy ? '저장하고 있어요' : (editing ? '고친 내용 저장' : '관람평 남기기'),
              onTap: busy ? null : _save,
            ),
            if (editing)
              TextButton(
                onPressed: busy ? null : () => setState(() => editing = false),
                child: const Text('취소'),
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
        const SectionTitle(eyebrow: 'REVIEWS', title: '관람평'),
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
            widget.ended ? '남겨진 관람평이 없어요.' : '아직 관람평이 없어요.',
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
                  child: Text(loadingMore ? '불러오고 있어요' : '관람평 더 보기'),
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
            if (review.edited) '수정됨',
          ].where((v) => v.isNotEmpty).join(' · '),
          style: sans(12, color: muted),
        ),
        const SizedBox(height: 6),
        Text(keepWords(review.content), style: sans(14, height: 1.8)),
      ],
    ),
  );
}
