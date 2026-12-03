class AuthUser {
  const AuthUser({
    required this.uid,
    required this.email,
    this.isGuest = false,
  });
  final String uid, email;
  // An anonymous Firebase user made at the venue; the app shows it as signed out.
  final bool isGuest;
}

abstract class AuthSession {
  AuthUser? get user;
  Stream<AuthUser?> get changes;
  // What the Google redirect we came back from failed with; given out once.
  AuthFailure? takeRedirectFailure();
  Future<void> signIn(String email, String password);
  Future<void> register(String email, String password);
  Future<void> signInAsGuest();
  Future<void> signInWithGoogle({required bool redirect});
  Future<void> linkGoogle({required bool redirect});
  Future<void> linkEmail(String email, String password);
  // Signs in to the Google account a link collided with, replacing the guest.
  Future<void> signInExisting(AccountExists conflict, {required bool redirect});
  Future<void> resetPassword(String email);
  Future<void> signOut();
  Future<String?> idToken({bool forceRefresh = false});
}

class AuthFailure implements Exception {
  const AuthFailure(this.message);
  final String message;
  @override
  String toString() => message;
}

/// Linking the guest failed because the Google or email account already
/// exists. [credential] is the Google credential to sign in with, when given.
class AccountExists extends AuthFailure {
  const AccountExists(super.message, {this.credential});
  final Object? credential;
}
