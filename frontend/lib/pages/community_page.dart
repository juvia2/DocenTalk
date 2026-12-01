import 'package:flutter/material.dart';
import '../ui/design.dart';
import '../ui/diary_feed.dart';

/// Every member's public impressions as equal-height cards.
class CommunityPage extends StatelessWidget {
  const CommunityPage({super.key});
  @override
  Widget build(BuildContext context) => const PageWidth(
    vertical: 40,
    child: Column(
      key: ValueKey('community-content'),
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        PageHeader(
          eyebrow: 'IMPRESSIONS',
          title: '감상 피드',
          subtitle: '한 점의 그림에서 시작된, 각자의 이야기.',
        ),
        SizedBox(height: 28),
        DiaryFeedView(),
      ],
    ),
  );
}
