import 'dart:async';
import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/semantics.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'api/artlog_api.dart';
import 'auth/auth_session.dart';
import 'auth/firebase_session.dart';
import 'config.dart';
import 'l10n/strings.dart';
import 'state.dart';
import 'ui/design.dart';
import 'ui/app_theme.dart';
import 'ui/shell.dart';
import 'pages/gallery_page.dart';
import 'pages/detail_page.dart';
import 'pages/artists_page.dart';
import 'pages/feed_page.dart';
import 'pages/artworks_page.dart';
import 'pages/community_page.dart';
import 'pages/collection_page.dart';
import 'pages/exhibition_page.dart';
import 'pages/exhibition_artwork_page.dart';

Future<void> main() async {
  final binding = WidgetsFlutterBinding.ensureInitialized();
  const config = AppConfig();
  final prefs = await SharedPreferences.getInstance();
  useLang(
    pickLang(
      prefs.getString(langKey),
      binding.platformDispatcher.locale.languageCode,
    ),
  );
  AuthSession? session;
  String? authError;
  if (config.firebaseAuth) {
    try {
      session = await FirebaseSession.initialize(config.firebase);
    } catch (e) {
      authError = e is AuthFailure
          ? e.message
          : tr.bAuthConnectFailed;
    }
  }
  final state = ArtlogState(
    config,
    ArtlogApi(baseUrl: config.apiBaseUrl),
    prefs,
    session: session,
    authError: authError,
  );
  LicenseRegistry.addLicense(() async* {
    final licenses =
        jsonDecode(await rootBundle.loadString('assets/fonts/licenses.json'))
            as Map<String, dynamic>;
    for (final entry in licenses.entries) {
      yield LicenseEntryWithLineBreaks([
        entry.key,
      ], entry.value['license'] as String);
    }
  });
  runApp(ArtlogApp(state: state));
  unawaited(state.load());
}

// Direct page changes avoid compositing the artwork behind incoming reading pages.
NoTransitionPage<void> _contentPage(GoRouterState state, Widget child) =>
    NoTransitionPage<void>(
      key: state.pageKey,
      child: AppPage(key: ValueKey(state.uri.path), child: child),
    );

class ArtlogApp extends StatefulWidget {
  const ArtlogApp({
    super.key,
    required this.state,
    this.initialLocation = '/gallery',
  });
  final ArtlogState state;
  final String initialLocation;
  @override
  State<ArtlogApp> createState() => _ArtlogAppState();
}

class _ArtlogAppState extends State<ArtlogApp> {
  late final GoRouter router;
  SemanticsHandle? semantics;
  @override
  void initState() {
    super.initState();
    if (kIsWeb) semantics = SemanticsBinding.instance.ensureSemantics();
    // Collection pushes keep the originating profile tab in the back stack,
    // while the URL still identifies the collection for refresh and sharing.
    GoRouter.optionURLReflectsImperativeAPIs = true;
    router = GoRouter(
      initialLocation: widget.initialLocation,
      routes: [
        GoRoute(path: '/', redirect: (_, _) => '/gallery'),
        ShellRoute(
          builder: (context, state, child) =>
              AppShell(location: state.uri.path, child: child),
          routes: [
            GoRoute(
              path: '/gallery',
              pageBuilder: (_, state) =>
                  _contentPage(state, const GalleryPage()),
            ),
            GoRoute(
              path: '/artwork/:id',
              pageBuilder: (_, state) => _contentPage(
                state,
                DetailPage(
                  key: ValueKey(state.pathParameters['id']),
                  id: state.pathParameters['id']!,
                ),
              ),
            ),
            GoRoute(
              path: '/artworks',
              pageBuilder: (_, state) => _contentPage(
                state,
                ArtworksPage(
                  key: ValueKey(state.uri.queryParameters['view']),
                  initialView: state.uri.queryParameters['view'] ?? 'works',
                ),
              ),
            ),
            GoRoute(
              path: '/artists',
              redirect: (_, _) => '/artworks?view=artists',
            ),
            GoRoute(
              path: '/artist/:id',
              pageBuilder: (_, state) => _contentPage(
                state,
                ArtistDetailPage(
                  key: ValueKey(state.pathParameters['id']),
                  id: state.pathParameters['id']!,
                ),
              ),
            ),
            GoRoute(
              path: '/exhibition/:slug',
              pageBuilder: (_, state) => _contentPage(
                state,
                ExhibitionPage(
                  key: ValueKey(state.pathParameters['slug']),
                  slug: state.pathParameters['slug']!,
                  reviewCode: state.uri.queryParameters['review'],
                ),
              ),
            ),
            GoRoute(
              path: '/exhibition/:slug/artwork/:id',
              pageBuilder: (_, state) => _contentPage(
                state,
                ExhibitionArtworkPage(
                  key: ValueKey(state.uri.path),
                  slug: state.pathParameters['slug']!,
                  id: state.pathParameters['id']!,
                ),
              ),
            ),
            GoRoute(
              path: '/museum/:name',
              pageBuilder: (_, state) => _contentPage(
                state,
                MuseumPage(
                  key: ValueKey(state.pathParameters['name']),
                  name: state.pathParameters['name']!,
                ),
              ),
            ),
            GoRoute(
              path: '/community',
              pageBuilder: (_, state) =>
                  _contentPage(state, const CommunityPage()),
            ),
            GoRoute(
              path: '/mypage',
              redirect: (_, state) =>
                  state.uri.queryParameters['tab'] == 'collections'
                  ? '/library?tab=collections'
                  : '/library',
            ),
            GoRoute(
              path: '/user/:id',
              pageBuilder: (_, state) => _contentPage(
                state,
                MemberPage(
                  key: ValueKey(state.pathParameters['id']),
                  id: state.pathParameters['id']!,
                ),
              ),
            ),
            GoRoute(
              path: '/collection/auto/:key',
              pageBuilder: (_, state) => _contentPage(
                state,
                AutoCollectionPage(
                  key: ValueKey(state.pathParameters['key']),
                  collectionKey: state.pathParameters['key']!,
                ),
              ),
            ),
            GoRoute(
              path: '/collection/:id',
              pageBuilder: (_, state) => _contentPage(
                state,
                state.pathParameters['id'] == 'likes'
                    ? const LikedCollectionPage()
                    : CollectionPage(
                        key: ValueKey(state.pathParameters['id']),
                        id: state.pathParameters['id']!,
                      ),
              ),
            ),
            GoRoute(path: '/settings', redirect: (_, _) => '/library'),
            GoRoute(
              path: '/library',
              pageBuilder: (_, state) => _contentPage(
                state,
                MyFeedPage(
                  key: ValueKey(state.uri.query),
                  initialTab:
                      state.uri.queryParameters['tab'] ??
                      (state.uri.queryParameters['date'] != null
                          ? 'calendar'
                          : 'posts'),
                  initialDate: state.uri.queryParameters['date'],
                ),
              ),
            ),
          ],
        ),
      ],
      errorBuilder: (context, _) => Scaffold(
        body: EmptyView(
          tr.bPageNotFound,
          action: ArtButton(tr.bBrowseArtworks, onTap: () => context.go('/gallery')),
        ),
      ),
    );
  }

  @override
  void dispose() {
    router.dispose();
    semantics?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => ArtlogScope(
    state: widget.state,
    child: MaterialApp.router(
      title: tr.bAppTitle,
      debugShowCheckedModeBanner: false,
      routerConfig: router,
      locale: Locale(appLang),
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      theme: docentalkTheme(),
    ),
  );
}
