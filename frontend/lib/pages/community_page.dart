import 'package:flutter/material.dart';
import '../l10n/strings.dart';
import '../ui/design.dart';
import '../ui/diary_feed.dart';

/// Every member's public impressions as equal-height cards.
class CommunityPage extends StatelessWidget {
  const CommunityPage({super.key});
  @override
  Widget build(BuildContext context) => PageWidth(
    vertical: 40,
    child: Column(
      key: const ValueKey('community-content'),
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        PageHeader(
          eyebrow: 'IMPRESSIONS',
          title: tr.cCommunityTitle,
          subtitle: tr.cCommunitySubtitle,
        ),
        const SizedBox(height: 28),
        const DiaryFeedView(),
      ],
    ),
  );
}
