import 'package:firebase_auth/firebase_auth.dart';
import 'package:firebase_core/firebase_core.dart';
import '../config.dart';
import '../l10n/strings.dart';
import 'auth_session.dart';

class FirebaseSession implements AuthSession {
  FirebaseSession(this._auth, [this._redirectFailure]);
  final FirebaseAuth _auth;
  AuthFailure? _redirectFailure;

  static Future<FirebaseSession> initialize(FirebaseWebConfig config) async {
    if (!config.complete) {
      throw AuthFailure(tr.aAuthNotConfigured);
    }
    final app = await Firebase.initializeApp(
      options: FirebaseOptions(
        apiKey: config.apiKey,
        appId: config.appId,
        messagingSenderId: config.messagingSenderId,
        projectId: config.projectId,
        authDomain: config.authDomain,
      ),
    );
    final auth = FirebaseAuth.instanceFor(app: app);
    await auth.setPersistence(Persistence.LOCAL);
    await auth.setLanguageCode(appLang);
    await auth.authStateChanges().first;
    // A Google sign-in or link that left the page finishes here.
    AuthFailure? redirectFailure;
    try {
      await auth.getRedirectResult();
    } on FirebaseAuthException catch (e) {
      redirectFailure = _failure(e, linking: true);
    } catch (_) {}
    return FirebaseSession(auth, redirectFailure);
  }

  AuthUser? _user(User? user) => user == null
      ? null
      : AuthUser(
          uid: user.uid,
          email: user.email ?? '',
          isGuest: user.isAnonymous,
        );
  @override
  AuthUser? get user => _user(_auth.currentUser);
  @override
  Stream<AuthUser?> get changes => _auth.idTokenChanges().map(_user);
  @override
  AuthFailure? takeRedirectFailure() {
    final failure = _redirectFailure;
    _redirectFailure = null;
    return failure;
  }

  @override
  Future<void> signIn(String email, String password) => _guard(() async {
    await _auth.signInWithEmailAndPassword(email: email, password: password);
  });
  @override
  Future<void> register(String email, String password) => _guard(() async {
    await _auth.createUserWithEmailAndPassword(
      email: email,
      password: password,
    );
  });
  @override
  Future<void> signInAsGuest() => _guard(() async {
    // Only when nobody is signed in, so a member is never replaced by a guest.
    if (_auth.currentUser == null) await _auth.signInAnonymously();
  });
  static GoogleAuthProvider get _google =>
      GoogleAuthProvider()..setCustomParameters({'prompt': 'select_account'});
  // Popup everywhere: redirect sign-in loses the result on browsers that
  // block third-party storage (Safari, every iOS browser) while authDomain is
  // firebaseapp.com. Redirect only when the browser refuses the popup.
  static Future<void> _popupOr(
    Future<void> Function() popup,
    Future<void> Function() redirect,
  ) async {
    try {
      await popup();
    } on FirebaseAuthException catch (e) {
      if (e.code != 'popup-blocked' &&
          e.code != 'operation-not-supported-in-this-environment') {
        rethrow;
      }
      await redirect();
    }
  }

  @override
  Future<void> signInWithGoogle() => _guard(
    () => _popupOr(
      () => _auth.signInWithPopup(_google),
      () => _auth.signInWithRedirect(_google),
    ),
  );
  @override
  Future<void> linkGoogle() => _guard(() async {
    final user = _auth.currentUser;
    if (user == null) return signInWithGoogle();
    await _popupOr(
      () => user.linkWithPopup(_google),
      () => user.linkWithRedirect(_google),
    );
  }, linking: true);
  @override
  Future<void> linkEmail(String email, String password) => _guard(() async {
    final user = _auth.currentUser;
    if (user == null) return register(email, password);
    await user.linkWithCredential(
      EmailAuthProvider.credential(email: email, password: password),
    );
  }, linking: true);
  @override
  Future<void> signInExisting(AccountExists conflict) async {
    final credential = conflict.credential;
    if (credential is! AuthCredential) return signInWithGoogle();
    // Replaces the anonymous current user; the guest is never used again.
    await _guard(() => _auth.signInWithCredential(credential));
  }

  @override
  Future<void> resetPassword(String email) =>
      _guard(() => _auth.sendPasswordResetEmail(email: email));
  @override
  Future<void> signOut() => _guard(_auth.signOut);
  @override
  Future<String?> idToken({bool forceRefresh = false}) async =>
      _auth.currentUser?.getIdToken(forceRefresh);

  Future<void> _guard(
    Future<void> Function() action, {
    bool linking = false,
  }) async {
    try {
      await action();
    } on FirebaseAuthException catch (e) {
      throw _failure(e, linking: linking);
    }
  }

  static AuthFailure _failure(FirebaseAuthException e, {bool linking = false}) {
    if (e.code == 'credential-already-in-use' ||
        (linking && e.code == 'email-already-in-use')) {
      return AccountExists(
        tr.aAuthAccountExists,
        credential: e.credential,
      );
    }
    return AuthFailure(switch (e.code) {
      'invalid-email' => tr.aAuthInvalidEmail,
      'invalid-credential' ||
      'wrong-password' ||
      'user-not-found' => tr.aAuthWrongCredential,
      'email-already-in-use' => tr.aAuthEmailInUse,
      'weak-password' ||
      'password-does-not-meet-requirements' => tr.aAuthWeakPassword,
      'user-disabled' => tr.aAuthUserDisabled,
      'too-many-requests' => tr.aAuthTooManyAttempts,
      'operation-not-allowed' => tr.aAuthMethodNotReady,
      'popup-closed-by-user' ||
      'cancelled-popup-request' => tr.aAuthPopupCancelled,
      'popup-blocked' => tr.aAuthPopupBlocked,
      'unauthorized-domain' =>
        tr.aAuthUnauthorizedDomain,
      'account-exists-with-different-credential' =>
        tr.aAuthDifferentMethod,
      'network-request-failed' => tr.aAuthNetwork,
      _ => tr.aAuthFailed,
    });
  }
}
