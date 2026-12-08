# 화면 영어 문구 검수표 (2026-12-08)

고칠 문구는 `영어` 칸을 말해 주거나 `frontend/lib/l10n/app_en.arb`의 같은 키를 고치면 된다. `{name}` 같은 괄호는 화면에서 값이 들어가는 자리다.

## 공통 안내·오류 (상태·서버 응답·로그인) (107)

| 키 | 한국어 | 영어 |
|---|---|---|
| `aApiSessionChanged` | 로그인 상태가 바뀌었어요. 다시 시도해 주세요. | Your sign-in status changed. Please try again. |
| `aApiLoginRequired` | 로그인 후 이용할 수 있어요. | Please sign in to use this. |
| `aApiSessionExpired` | 로그인이 만료되었어요. 다시 로그인해 주세요. | Your session has expired. Please sign in again. |
| `aApiForbidden` | 이 기능을 이용할 권한이 없어요. | You don't have permission to use this feature. |
| `aApiNotFound` | 요청한 자료를 찾을 수 없어요. | We couldn't find what you requested. |
| `aApiConflict` | 같은 이름이 있는지 확인하고, 취향 소개를 만들 때는 작품을 먼저 담아 주세요. | Check whether the name is already in use. To create a taste introduction, add artworks first. |
| `aApiInvalidInput` | 입력 내용을 확인해 주세요. 글자 수와 날짜가 올바른지 확인해 주세요. | Please check your input, including text length and dates. |
| `aApiTooManyRequests` | 요청이 잠시 많아요. 조금 뒤 다시 시도해 주세요. | There are too many requests right now. Please try again shortly. |
| `aApiNotReady` | 이 기능은 준비 중이에요. 조금 뒤 다시 이용해 주세요. | This feature is still being prepared. Please try again later. |
| `aApiUnavailable` | 서비스를 잠시 이용하기 어려워요. 조금 뒤 다시 시도해 주세요. | The service is temporarily unavailable. Please try again shortly. |
| `aApiLoadFailed` | 자료를 불러오지 못했어요. 잠시 뒤 다시 시도해 주세요. | We couldn't load the content. Please try again in a moment. |
| `aApiLoadFailedRetry` | 자료를 불러오지 못했어요. 다시 시도해 주세요. | We couldn't load the content. Please try again. |
| `aApiTimeout` | 응답이 늦어지고 있어요. 다시 시도해 주세요. | The response is taking too long. Please try again. |
| `aApiNoConnection` | 서버에 연결하지 못했어요. 연결 상태를 확인해 주세요. | We couldn't reach the server. Please check your connection. |
| `aApiBadResponse` | 서버 응답 형식을 확인해 주세요. | The server sent an unexpected response. |
| `aApiQuestionLength` | 질문은 1~500자까지 보낼 수 있어요. | Questions can be 1 to 500 characters long. |
| `aApiQuestionTooLong` | 질문은 500자까지 보낼 수 있어요. | Questions can be up to 500 characters long. |
| `aApiVenueCheckAgain` | 전시장 위치를 다시 확인해 주세요. | Please confirm your location at the venue again. |
| `aApiArtworkNotFound` | 요청한 작품을 찾을 수 없어요. | We couldn't find that artwork. |
| `aApiAiUnavailable` | AI 서비스를 잠시 이용하기 어려워요. | The AI service is temporarily unavailable. |
| `aApiAnswerFailed` | 답변을 불러오지 못했어요. 다시 시도해 주세요. | We couldn't load the answer. Please try again. |
| `aApiBadStream` | 서버의 채팅 스트림 형식을 확인해 주세요. | The server sent an unexpected chat stream. |
| `aApiAiStopped` | AI 응답이 중단되었어요. | The AI response was interrupted. |
| `aApiStreamCut` | 답변이 완료되기 전에 연결이 끊겼어요. | The connection was lost before the answer was complete. |
| `aApiBadChatResponse` | 서버의 채팅 응답 형식을 확인해 주세요. | The server sent an unexpected chat response. |
| `aApiNoAccessToken` | 로그인 응답에 access_token이 없어요. | The sign-in response has no access_token. |
| `aAuthNotConfigured` | 로그인 서비스가 아직 설정되지 않았어요. 잠시 뒤 다시 이용해 주세요. | Sign-in isn't set up yet. Please try again later. |
| `aAuthAccountExists` | 이미 가입한 계정이에요. 그 계정으로 로그인해 주세요. | This account already exists. Please sign in with it. |
| `aAuthInvalidEmail` | 이메일 주소를 확인해 주세요. | Please check your email address. |
| `aAuthWrongCredential` | 이메일 또는 비밀번호를 확인해 주세요. | Please check your email or password. |
| `aAuthEmailInUse` | 이미 가입된 이메일이에요. 로그인해 주세요. | This email is already registered. Please sign in. |
| `aAuthWeakPassword` | 비밀번호는 8자 이상으로 설정해 주세요. | Your password must be at least 8 characters. |
| `aAuthUserDisabled` | 이 계정은 사용할 수 없어요. 관리자에게 문의해 주세요. | This account can't be used. Please contact the administrator. |
| `aAuthTooManyAttempts` | 시도가 많아 잠시 쉬어가야 해요. 조금 뒤 다시 이용해 주세요. | Too many attempts. Please try again later. |
| `aAuthMethodNotReady` | 이 로그인 방법은 아직 준비 중이에요. 다른 방법으로 로그인해 주세요. | This sign-in method isn't available yet. Please use another one. |
| `aAuthPopupCancelled` | Google 로그인이 취소됐어요. 다시 시작할 수 있어요. | Google sign-in was cancelled. You can start again. |
| `aAuthPopupBlocked` | 브라우저에서 팝업을 허용한 뒤 Google 로그인을 다시 눌러주세요. | Allow pop-ups in your browser, then select Google sign-in again. |
| `aAuthUnauthorizedDomain` | 이 주소에서는 Google 로그인을 사용할 수 없어요. Docentalk 운영 주소를 이용해 주세요. | Google sign-in isn't available at this address. Please use the official Docentalk site. |
| `aAuthDifferentMethod` | 이미 다른 방법으로 가입한 이메일이에요. 처음 가입한 방법으로 로그인해 주세요. | This email is registered with a different method. Please sign in the way you first signed up. |
| `aAuthNetwork` | 로그인 서비스에 연결하지 못했어요. 인터넷 연결을 확인해 주세요. | We couldn't reach the sign-in service. Please check your internet connection. |
| `aAuthFailed` | 로그인을 완료하지 못했어요. 잠시 뒤 다시 시도해 주세요. | We couldn't complete sign-in. Please try again in a moment. |
| `aStateServerLoginCheckFailed` | 서버에서 로그인 정보를 확인하지 못했어요. 잠시 뒤 다시 시도해 주세요. | The server couldn't verify your sign-in. Please try again in a moment. |
| `aStateAuthCheckFailed` | 로그인 상태를 확인하지 못했어요. 새로고침해 다시 시도해 주세요. | We couldn't check your sign-in status. Please refresh and try again. |
| `aStateLoginToSave` | 로그인 후 저장할 수 있어요. | Please sign in to save. |
| `aStateProfileSaveFailed` | 프로필을 저장하지 못했어요. | We couldn't save your profile. |
| `aStateAccountChanged` | 계정이 바뀌었어요. | The account changed. |
| `aStateAccountChangedCheck` | 계정이 바뀌었어요. 다시 확인해 주세요. | The account changed. Please check again. |
| `aStateLikesLoadFailed` | 좋아요 목록을 불러오지 못했어요. {reason} | We couldn't load your liked list. {reason} |
| `aStateUncategorized` | 미분류 | Uncategorized |
| `aStateArtistUnknown` | 작가 정보 없음 | Artist unknown |
| `aStateArtworkMissing` | 이 작품을 찾을 수 없어요. | We couldn't find this artwork. |
| `aStateArtistMissing` | 이 작가를 찾을 수 없어요. | We couldn't find this artist. |
| `aStateLoginNotReady` | 로그인 서비스가 준비되지 않았어요. | Sign-in isn't ready. |
| `aStateRegisterNotReady` | 회원가입 서비스가 준비되지 않았어요. | Account registration isn't ready. |
| `aStateResetNotReady` | 비밀번호 재설정 서비스가 준비되지 않았어요. | Password reset isn't ready. |
| `aStateGooglePreparing` | Google 로그인을 준비하고 있어요. | Google sign-in is being prepared. |
| `aStateTransferPrepareFailed` | 관람 기록을 옮길 준비를 하지 못했어요. 다시 시도해 주세요. | We couldn't prepare to move your visit records. Please try again. |
| `aStateTransferFailed` | 관람 기록을 옮기지 못했어요. 새로고침하면 다시 시도해요. | We couldn't move your visit records. Refresh to try again. |
| `aStateNoteSaveFailed` | 이 브라우저에 메모를 저장하지 못했어요. | We couldn't save the note in this browser. |
| `aStateDuplicateReview` | 이 작품에는 이미 감상평을 남겼어요. 남긴 감상평을 수정해 주세요. | You've already left a review for this artwork. Please edit your existing review. |
| `aStateLoginToWrite` | 로그인 후 기록할 수 있어요. | Please sign in to write. |
| `aStateReviewMissing` | 감상평을 찾을 수 없어요. | We couldn't find that review. |
| `aStateReviewSaveFailed` | 감상평을 저장하지 못했어요. | We couldn't save your review. |
| `aStateLoginNeeded` | 로그인이 필요해요. | Sign-in is required. |
| `aStateReviewDeleteFailed` | 감상평을 삭제하지 못했어요. | We couldn't delete your review. |
| `aCollectionSaveFailed` | 전시를 저장하지 못했어요. | We couldn't save the collection. |
| `aCollectionLengthLimit` | 전시 이름은 1~80자, 소개는 500자까지 입력해 주세요. | Collection names can be 1 to 80 characters, and descriptions up to 500. |
| `aCollectionArtworkLimit` | 전시에는 작품을 {count}점까지 담을 수 있어요. | A collection can hold up to {count} artworks. |
| `aCollectionDuplicateName` | 같은 이름의 전시가 있어요. | A collection with that name already exists. |
| `aCollectionMissing` | 전시를 찾을 수 없어요. | We couldn't find that collection. |
| `aCollectionCountLimit` | 전시는 {count}개까지 만들 수 있어요. | Collections are limited to {count}. |
| `aCollectionItemMissing` | 작품이나 전시를 찾을 수 없어요. | We couldn't find that artwork or collection. |
| `aCollectionViewedArtwork` | 감상한 작품 | Viewed artwork |
| `aCollectionWroteReview` | 감상·비평을 남겼어요 | You left a review |
| `aCollectionDemoNoTaste` | 미리보기에서는 AI를 호출하지 않아요. 서버 연결 후 취향 소개를 만들 수 있어요. | The preview doesn't call the AI. You can create a taste introduction once a server is connected. |
| `aCollectionRequestLength` | 요청은 1~500자로 적어 주세요. | Requests can be 1 to 500 characters long. |
| `aCollectionDemoNoChat` | 미리보기에서는 AI 채팅을 호출하지 않아요. 위의 전시 만들기와 작품 담기는 직접 사용해 볼 수 있어요. | The preview doesn't call the AI chat. You can still create collections and add artworks above. |
| `aCollectionCheckRequest` | 요청 내용을 다시 확인해 주세요. | Please check your request again. |
| `aAutoFolder` | 자동 폴더 | Automatic folder |
| `aAutoRecentDescription` | 최근에 감상한 순서대로 모았어요. | Collected in the order you viewed them most recently. |
| `aAutoFrequentDescription` | 여러 번 다시 본 작품이에요. | Artworks you've returned to several times. |
| `aAutoArtistDescription` | 이 작가의 작품 중 감상한 그림이에요. | Paintings by this artist that you've viewed. |
| `aAutoMonthDescription` | 이 달에 감상한 작품이에요. | Artworks you viewed this month. |
| `aAutoRecent` | 최근 본 작품 | Recently viewed |
| `aAutoFrequent` | 자주 본 작품 | Often viewed |
| `aAutoArtist` | {name} 모음 | {name} collection |
| `aAutoMonth` | {month}월의 감상 | Viewed in {month, select, 1{January} 2{February} 3{March} 4{April} 5{May} 6{June} 7{July} 8{August} 9{September} 10{October} 11{November} 12{December} other{{month}}} |
| `aAutoMonthYear` | {year}년 {month}월의 감상 | Viewed in {month, select, 1{January} 2{February} 3{March} 4{April} 5{May} 6{June} 7{July} 8{August} 9{September} 10{October} 11{November} 12{December} other{{month}}} {year} |
| `aSocialMe` | 나 | Me |
| `aSocialViewer` | 감상가 | Art lover |
| `aSocialSettingSaveFailed` | 설정을 저장하지 못했어요. | We couldn't save the setting. |
| `aSocialMemberMissing` | 이용자를 찾을 수 없어요. | We couldn't find that user. |
| `aSocialDemoNoFollow` | 미리보기에서는 다른 감상가를 팔로우할 수 없어요. | You can't follow other members in the preview. |
| `aImageWikimedia` | 위키미디어 공용 | Wikimedia Commons |
| `aImageNationalMuseumKorea` | 국립중앙박물관 | National Museum of Korea |
| `aImageVanGoghMuseum` | 반 고흐 미술관 | Van Gogh Museum |
| `aImageRijksmuseum` | 암스테르담 국립미술관 | Rijksmuseum |
| `aImageArtInstituteChicago` | 시카고 미술관 | Art Institute of Chicago |
| `aImageMet` | 메트로폴리탄 미술관 | The Metropolitan Museum of Art |
| `aImageCleveland` | 클리블랜드 미술관 | Cleveland Museum of Art |
| `aImageGetty` | 게티 미술관 | J. Paul Getty Museum |
| `aImageStaedel` | 슈테델 미술관 | Städel Museum |
| `aSourceArtistBio` | 작가 이야기 | Artist story |
| `aSourceCommentary` | 작품 해설 | Artwork commentary |
| `aSourceComparison` | 작가 비교 | Artist comparison |
| `aSourceArtHistory` | 미술사 | Art history |
| `aSourceOther` | 근거 자료 | Reference |

## 첫 화면·작품·작가 (129)

| 키 | 한국어 | 영어 |
|---|---|---|
| `bAppTitle` | Docentalk · 일상에 한 점 | Docentalk · Art in your day |
| `bAuthConnectFailed` | 로그인 서비스에 연결하지 못했어요. 새로고침해 다시 시도해 주세요. | We couldn't reach the sign-in service. Please refresh and try again. |
| `bPageNotFound` | 이 페이지를 찾을 수 없어요. | We couldn't find this page. |
| `bBrowseArtworks` | 작품 둘러보기 | Browse artworks |
| `bReload` | 다시 불러오기 | Reload |
| `bBackToTop` | 맨 위로 | Back to top |
| `bHomeLink` | Docentalk 홈 | Docentalk home |
| `bNavDiscover` | 발견하기 | Discover |
| `bNavArtworks` | 작품 리스트 | Artworks |
| `bNavCommunity` | 감상 피드 | Community |
| `bNavMyFeed` | 내 피드 | My feed |
| `bSettingsClose` | 설정 닫기 | Close settings |
| `bDrawerSignInPrompt` | 로그인하고 감상과 그림을 아카이브해 보세요. | Log in to keep your reflections and paintings in one place. |
| `bAuthLogin` | 로그인 | Log in |
| `bDrawerMe` | 나 | Me |
| `bDrawerMeInitial` | 나 | M |
| `bDrawerFollowPublic` | 팔로잉/팔로워 공개 | Show following and followers |
| `bDrawerFollowHint` | 끄면 다른 감상가에게 팔로우 목록과 수가 보이지 않아요. | When off, others cannot see your follow lists or counts. |
| `bDrawerLogout` | 로그아웃 | Log out |
| `bFooterTagline` | © 2026 DOCENTALK · 그림을 만나고, 나의 시선을 기록합니다. | © 2026 DOCENTALK · Meet paintings and record your own way of seeing. |
| `bImageNone` | 제공되는 작품 이미지 없음 | No artwork image available |
| `bImageFailed` | 이미지를 불러오지 못했어요 | The image couldn't be loaded |
| `bLike` | 좋아요 | Like |
| `bLikeSubject` | {subject} 좋아요 | Like {subject} |
| `bUnlikeSubject` | {subject} 좋아요 취소 | Unlike {subject} |
| `bLikeArtwork` | 작품 좋아요 | Like artwork |
| `bLikeArtist` | 작가 좋아요 | Like artist |
| `bLikeSemantics` | {subject} {label} | {label}: {subject} |
| `bLikeSemanticsUndo` | {subject} {label} 취소 | Remove like: {subject} |
| `bAuthAddressCopied` | 주소를 복사했어요. 기본 브라우저에 붙여 넣어 주세요. | Address copied. Please paste it into your default browser. |
| `bAuthCopyFailed` | 주소를 복사하지 못했어요. 주소창의 주소를 직접 복사해 주세요. | We couldn't copy the address. Please copy it from the address bar. |
| `bAuthResetNeedsEmail` | 비밀번호를 재설정할 이메일을 먼저 입력해 주세요. | Enter your email first to reset your password. |
| `bAuthResetSent` | 가입된 이메일이라면 재설정 안내를 보냈어요. 받은 편지함을 확인해 주세요. | If that email is registered, we sent reset instructions. Please check your inbox. |
| `bAuthSignupTitle` | 나만의 미술관 시작하기 | Start your own museum |
| `bAuthLoginTitle` | 나만의 미술관에 로그인 | Log in to your museum |
| `bAuthGuestLink` | 관람 기록을 이어서 저장하려면 계정을 연결해 주세요. | Connect an account to keep saving your visit history. |
| `bAuthSignup` | 회원가입 | Sign up |
| `bAuthGoogle` | Google로 계속하기 | Continue with Google |
| `bAuthInAppBlocked` | 이 화면에서는 Google 로그인이 막혀 있어요. 기본 브라우저로 열어 주세요. | Google sign-in is blocked in this view. Please open this page in your default browser. |
| `bAuthCopyAddress` | 주소 복사 | Copy address |
| `bAuthGoogleNewAccount` | Google로 처음 이용하면 새 계정이 만들어져요. | A new account is created the first time you use Google. |
| `bAuthSignupHint` | 이메일로 새 계정을 만들어요. | Create a new account with your email. |
| `bAuthLoginHint` | 이미 가입한 이메일로 로그인해 주세요. | Log in with your registered email. |
| `bAuthDemoNote` | 작품 미리보기의 감상 기록은 이 브라우저에 저장돼요. | Reflections in the preview are saved in this browser. |
| `bAuthEmail` | 이메일 | Email |
| `bAuthEmailInvalid` | 이메일 주소를 확인해 주세요. | Please check your email address. |
| `bAuthPassword` | 비밀번호 | Password |
| `bAuthPasswordHelper` | 8자 이상 입력해 주세요. | Use at least 8 characters. |
| `bAuthShowPassword` | 비밀번호 표시 | Show password |
| `bAuthHidePassword` | 비밀번호 숨기기 | Hide password |
| `bAuthPasswordRequired` | 비밀번호를 입력해 주세요. | Please enter your password. |
| `bAuthPasswordShort` | 비밀번호를 8자 이상 입력해 주세요. | Your password must be at least 8 characters. |
| `bAuthForgot` | 비밀번호를 잊었어요 | Forgot password? |
| `bAuthPreparing` | 로그인 서비스를 준비하고 있어요. | The sign-in service is getting ready. |
| `bAuthHaveAccount` | 이미 계정이 있어요 · 로그인 | Already have an account? Log in |
| `bAuthNewHere` | 처음 오셨나요? 회원가입 | New here? Sign up |
| `bClose` | 닫기 | Close |
| `bAuthWait` | 잠시만 기다려 주세요… | Please wait… |
| `bViewArtworkSubject` | {title} 작품 보기 | View artwork: {title} |
| `bViewArtworkArrow` | 작품 보기 ↗ | View artwork ↗ |
| `bRecTitle` | 취향이 이어지는 다음 그림 | Your next paintings |
| `bRecSubtitle` | 마음에 담은 작품과 감상 기록을 따라 골랐어요. | Chosen from the works you liked and your reflections. |
| `bRecEmptyTitle` | 마음에 드는 그림에 좋아요를 눌러 보세요. | Like the paintings that speak to you. |
| `bRecEmptyDescription` | 좋아요와 감상 기록을 따라 다음 그림을 골라 드려요. | We'll choose your next paintings from your likes and reflections. |
| `bRecReload` | 추천 다시 불러오기 | Reload recommendations |
| `bArtistSearchEmpty` | 검색된 작가가 없어요. | No artists found. |
| `bArtistSearchEmptyHint` | 다른 이름이나 작품명으로 찾아보세요. | Try another name or artwork title. |
| `bArtistWorkSample` | {name}의 작품 일부 | A work by {name} |
| `bArtistList` | 작가 리스트 | Artists |
| `bArtistWorksCount` | {name}의 작품 {count} | Works by {name} ({count}) |
| `bArtistNoWorks` | 작품을 준비하고 있어요. | Works are on the way. |
| `bDetailCloseZoom` | 확대 화면 닫기 | Close enlarged view |
| `bDetailEnlarge` | 크게 보기 | Enlarge |
| `bDetailPortraitPending` | {name} 작가 사진 준비 중 | Portrait of {name} coming soon |
| `bDetailArtistInitial` | 작 | A |
| `bDetailPortrait` | {name} 작가 사진 | Portrait of {name} |
| `bDetailTabNote` | 감상 노트 | Viewing note |
| `bDetailTabInfo` | 작품 정보 · 출처 | Details and sources |
| `bDetailPause` | 잠시 멈추어, 그림을 바라보세요. | Pause for a moment and look at the painting. |
| `bDetailShareImpression` | 작품에서 느껴지는 첫인상을 도슨트와 나눠보세요. | Share your first impression with the docent. |
| `bDetailArtist` | 작가 | Artist |
| `bDetailDate` | 제작 시기 | Date |
| `bDetailMedium` | 재료 | Medium |
| `bDetailDimensions` | 크기 | Dimensions |
| `bDetailCollection` | 소장처 | Collection |
| `bDetailImageSource` | 이미지 출처 | Image source |
| `bDetailImageLicense` | 이미지 이용 | Image use |
| `bDetailPendingInfo` | 정보 확인 중 | Being confirmed |
| `bDetailSourceLink` | 원본 작품 정보와 이용 조건 | Original record and terms of use |
| `bDetailBreadcrumb` | 작품 리스트  ›  {artist} | Artworks  ›  {artist} |
| `bDetailAddToExhibition` | 내 전시에 담기 | Add to my collection |
| `bDetailTalk` | 도슨트와 대화 ↓ | Talk with the docent ↓ |
| `bDetailRelatedTitle` | 함께 보면 좋은 작품 | Works to see alongside |
| `bDetailRelatedDemo` | 작가와 사조를 따라 골라본 미리보기 작품이에요. | Preview works chosen by artist and movement. |
| `bDetailRelated` | 이 작품과 함께 살펴볼 만한 그림이에요. | Paintings worth exploring with this one. |
| `bDetailRelatedFailed` | 추천 작품을 불러오지 못했어요. | We couldn't load recommendations. |
| `bDetailRelatedRetry` | 추천 다시 보기 | Try again |
| `bDetailRelatedEmpty` | 다음 그림을 준비하고 있어요. | More paintings are on the way. |
| `bGalleryEmptyTitle` | 아직 전시 준비 중이에요. | The exhibition is still being prepared. |
| `bGalleryEmptyDescription` | 새로운 작품이 도착하면 이곳에서 만나볼 수 있어요. | New works will appear here when they arrive. |
| `bGalleryCollectionTitle` | 둘러볼 수 있는 작품 | Works to explore |
| `bGalleryCollectionSubtitle` | 작가와 사조를 따라, 다음 그림을 찾아보세요. | Follow artists and movements to your next painting. |
| `bGalleryMore` | 그림 더 만나보기 | See more paintings |
| `bGalleryFeedTitle` | 그림을 보는 다른 시선 | Other ways of seeing |
| `bGalleryFeedSubtitle` | 다른 감상가의 이야기를 만나고, 나의 생각도 남겨보세요. | Read other viewers' stories and leave your own thoughts. |
| `bGalleryFeedButton` | 감상 피드 둘러보기 | Explore the community |
| `bGalleryArtistsTitle` | 그림 너머, 작가의 이야기 | Artists beyond the canvas |
| `bGalleryAllArtists` | 작가 모두 보기 ↗ | All artists ↗ |
| `bHeroView` | 작품 감상하기 | View artwork |
| `bHeroSlide` | 오늘의 그림 {number}, {title} | Today's painting {number}, {title} |
| `bHeroPrevious` | 이전 오늘의 그림 | Previous painting of the day |
| `bHeroNext` | 다음 오늘의 그림 | Next painting of the day |
| `bHeroScroll` | 스크롤하여 둘러보기 | Scroll to explore |
| `bListSubtitle` | 그림과 작가를 한 번에 찾아보세요. | Search paintings and artists in one place. |
| `bListSearchHint` | 작가 이름이나 그림 제목으로 검색 | Search by artist or title |
| `bListSearchClear` | 검색어 지우기 | Clear search |
| `bListAll` | 전체 | All |
| `bListTotal` | 총 {count}점의 작품 | {count, plural, =1{1 artwork} other{{count} artworks}} |
| `bListEmpty` | 찾는 그림이 없어요. | No paintings found. |
| `bListEmptyHint` | 다른 사조를 고르거나 검색어를 바꿔 보세요. | Choose another movement or change your search. |
| `bListMore` | 더보기 | Load more |
| `bListViewWorks` | 그림 리스트 | Paintings |
| `bBannerPrevious` | 이전 전시 | Previous exhibition |
| `bBannerNext` | 다음 전시 | Next exhibition |
| `bBannerViewSubject` | {title} 전시 보기 | View exhibition: {title} |
| `bBannerNowSample` | 지금 열리는 전시 · 예시 | Now on view · Sample |
| `bBannerNow` | 지금 열리는 전시 | Now on view |
| `bBannerView` | 전시 보기 | View exhibition |
| `bBannerReviews` | 관람평 {count} | Reviews ({count}) |

## 내 피드·감상·캘린더·컬렉션 (128)

| 키 | 한국어 | 영어 |
|---|---|---|
| `cCommonLogin` | 로그인 | Log in |
| `cCommonCancel` | 취소 | Cancel |
| `cCommonDelete` | 삭제 | Delete |
| `cCommonClose` | 닫기 | Close |
| `cCommonRetry` | 다시 시도 | Try again |
| `cCommonReload` | 다시 불러오기 | Reload |
| `cCommonBrowseArtworks` | 작품 둘러보기 | Browse artworks |
| `cFeedTabPosts` | 공개 감상 | Public impressions |
| `cFeedTabFolders` | 아카이브 폴더 | Archive folders |
| `cFeedTabArtists` | 관심 작가 | Favorite artists |
| `cFeedTabCalendar` | 감상 캘린더 | Viewing calendar |
| `cFeedTabExhibitions` | 다녀온 전시 | Visited exhibitions |
| `cFeedLoggedOut` | 나의 감상과 취향을 모아두는 공간이에요. | This is where your impressions and tastes come together. |
| `cFeedMyFeed` | 나의 피드 | My feed |
| `cFeedIntroDemo` | 공개 감상을 남기면 AI가 나를 한 줄로 소개해 드려요. | Share a public impression and AI will introduce you in one line. |
| `cFeedIntroHint` | 공개 감상과 좋아요를 바탕으로 AI가 나를 한 줄로 소개해요. | AI introduces you in one line from your public impressions and likes. |
| `cFeedIntroCreate` | AI 한 줄 소개 만들기 | Create AI introduction |
| `cFeedIntroUpdate` | AI 한 줄 소개 업데이트 | Update AI introduction |
| `cFeedFollowersLabel` | 팔로워  | Followers  |
| `cFeedFollowingLabel` | 팔로잉  | Following  |
| `cFeedCountHidden` | 비공개 | Private |
| `cFeedFollowers` | 팔로워 | Followers |
| `cFeedFollowing` | 팔로잉 | Following |
| `cFeedFollow` | 팔로우 | Follow |
| `cFeedNoFollowers` | 아직 팔로워가 없어요. | No followers yet. |
| `cFeedNoFollowing` | 아직 팔로우한 감상가가 없어요. | Not following anyone yet. |
| `cFeedNoImpressions` | 아직 남긴 감상이 없어요. 작품을 보고 첫 감상을 남겨 보세요. | No impressions yet. View an artwork and write your first one. |
| `cFeedImpressionCount` | 감상 {count} | {count, plural, one{1 impression} other{{count} impressions}} |
| `cFeedRefreshImpressions` | 감상 새로고침 | Refresh impressions |
| `cFeedNoArtwork` | 작품 없이 남긴 감상 | Impression without an artwork |
| `cFeedPrivateImpression` | 비공개 감상 | Private impression |
| `cFeedMoreImpressions` | 감상 더 보기 | More impressions |
| `cFeedNoLikedArtists` | 마음에 드는 작가에게 좋아요를 눌러 보세요. | Like the artists you enjoy and find them here. |
| `cFeedBrowseArtists` | 작가 둘러보기 | Browse artists |
| `cFeedVisitsError` | 다녀온 전시를 불러오지 못했어요. | Could not load your visited exhibitions. |
| `cFeedNoVisits` | 아직 다녀온 전시가 없어요. | No visited exhibitions yet. |
| `cFeedNoVisitsHint` | 전시장에서 위치를 확인하면 이곳에 관람 기록이 남아요. | Verify your location at an exhibition to record your visit here. |
| `cFeedVisitedOn` | {date} 관람 | Visited {date} |
| `cFeedReviewed` | 관람평 남김 | Reviewed |
| `cFeedNotReviewed` | 관람평 없음 | No review |
| `cFeedLikedWorks` | 좋아요한 작품 | Liked artworks |
| `cFeedLikedSubtitle` | 작품에 좋아요를 누르면 이곳에 자동으로 담겨요. | Artworks you like are added here automatically. |
| `cFeedLoginToView` | 로그인 후 볼 수 있어요. | Log in to view this. |
| `cFeedNoLikedWorks` | 아직 좋아요한 작품이 없어요. | No liked artworks yet. |
| `cFeedToCommunity` | 감상 피드로 | Go to impression feed |
| `cFeedNoIntro` | 아직 AI 한 줄 소개가 없어요. | No AI introduction yet. |
| `cFeedToMyFeed` | 내 피드로 | Go to my feed |
| `cFeedNoPublic` | 아직 공개한 감상이 없어요. | No public impressions yet. |
| `cCommunityTitle` | 감상 피드 | Impression feed |
| `cCommunitySubtitle` | 한 점의 그림에서 시작된, 각자의 이야기. | Personal stories, each beginning with a single painting. |
| `cCalendarLoggedOut` | 감상의 순간을 모아보세요. | Collect your viewing moments. |
| `cCalendarLoginHint` | 로그인하면 감상 캘린더를 볼 수 있어요. | Log in to see your viewing calendar. |
| `cCalendarSampleNotice` | 예시 캘린더를 보고 있어요. 실제 감상 기록과 구분되어 표시됩니다. | You are viewing a sample calendar, shown separately from your real viewing history. |
| `cCalendarPrevMonth` | 이전 달 | Previous month |
| `cCalendarNextMonth` | 다음 달 | Next month |
| `cCalendarMonth` | {year}년 {month}월 | {month} {year} |
| `cCalendarToday` | 오늘 | Today |
| `cCalendarSummary` | {days}일의 감상 · 총 {views}회 감상 | {days, plural, one{1 day} other{{days} days}} of viewing · {views, plural, one{1 view} other{{views} views}} in total |
| `cCalendarSampleOff` | 예시 끄기 | Hide sample |
| `cCalendarSampleOn` | 예시 보기 | Show sample |
| `cCalendarDayLabel` | {month}월 {day}일, {count}점 감상 | {month} {day}, {count, plural, one{1 artwork} other{{count} artworks}} viewed |
| `cCalendarSheetTitle` | 이날 감상한 {count}점 | {count, plural, one{1 artwork} other{{count} artworks}} viewed this day |
| `cCalendarSheetClose` | 감상 작품 목록 닫기 | Close the list of viewed artworks |
| `cCalendarDayTitle` | {month}월 {day}일의 작품 | Artworks from {month} {day} |
| `cCalendarDayEmpty` | 이날 감상한 작품이 없어요. | No artworks viewed this day. |
| `cCalendarBrowse` | 작품 둘러보기 ↗ | Browse artworks ↗ |
| `cCalendarDayViews` | 이날 {count}회 감상 | Viewed {count, plural, one{1 time} other{{count} times}} this day |
| `cCalendarViewAll` | 전체 {count}점 보기 | View all {count, plural, one{1 artwork} other{{count} artworks}} |
| `cDiaryDeleteTitle` | 이 감상을 삭제할까요? | Delete this impression? |
| `cDiaryDeleteBody` | 피드와 감상 기록에서 삭제되며 되돌릴 수 없어요. | It will be removed from the feed and your records. This cannot be undone. |
| `cDiaryDeleted` | 감상을 삭제했어요. | Impression deleted. |
| `cDiaryDeleteTooltip` | 감상 삭제 | Delete impression |
| `cDiaryArtworkCount` | 이 작품의 감상 {count} | {count, plural, one{1 impression} other{{count} impressions}} of this artwork |
| `cDiaryRecent` | 최근 감상 | Recent impressions |
| `cDiaryRefresh` | 감상 피드 새로고침 | Refresh impression feed |
| `cDiaryNoComments` | 아직 남겨진 감상이 없어요. 첫 감상을 남겨 보세요. | No impressions yet. Be the first to share one. |
| `cDiaryNoPublic` | 아직 공개된 감상평이 없어요. | No public impressions yet. |
| `cDiaryNoPublicHint` | 그림을 보고 떠오른 생각을 나눠보세요. | Share the thoughts a painting brings to mind. |
| `cDiaryMore` | 감상평 더 보기 | More impressions |
| `cDiaryOnlyMe` | 나만 보는 감상 | Visible only to you |
| `cDiaryCollapse` | 접기 | Show less |
| `cDiaryExpand` | 더 보기 | Show more |
| `cDiaryReplaceTitle` | 이 작품의 감상을 바꿀까요? | Replace your impression of this artwork? |
| `cDiaryReplaceBody` | 감상은 작품마다 한 편 남길 수 있어요. 이 작품에 남긴 감상이 이 내용으로 바뀌어요. | You can keep one impression per artwork. Your earlier one will be replaced with this text. |
| `cDiaryReplace` | 바꾸기 | Replace |
| `cDiaryHint` | 이 그림에 대한 감상을 남겨 보세요 | Share your impression of this painting |
| `cDiaryVisibilityLabel` | 감상 공개 | Public impression |
| `cDiaryPublic` | 공개 | Public |
| `cDiaryPrivate` | 비공개 | Private |
| `cDiarySaving` | 저장 중 | Saving |
| `cDiaryPost` | 게시 | Post |
| `cDiaryMe` | 나 | Me |
| `cDiaryFollowing` | 팔로잉 | Following |
| `cDiaryFollow` | + 팔로우 | + Follow |
| `cDiaryViewArtwork` | {title} 작품 보기 | View {title} |
| `cDiaryAuthorTitle` | {author}의 감상 | Impression by {author} |
| `cDiaryRead` | 감상 읽기 | Read |
| `cCollectionCreateTitle` | 새 전시 만들기 | Create a collection |
| `cCollectionEditTitle` | 전시 편집 | Edit collection |
| `cCollectionEditorIntro` | 나만의 기준으로 작은 전시를 꾸려 보세요. 지금은 나만 볼 수 있어요. 최대 {collections}개, 각 {artworks}점까지 저장할 수 있어요. | Curate a small collection your own way. For now, only you can see it. You can save up to {collections} collections with {artworks} artworks each. |
| `cCollectionName` | 전시 이름 | Collection name |
| `cCollectionNameHint` | 예: 비 오는 날의 풍경 | e.g. Landscapes for a rainy day |
| `cCollectionDescription` | 취향 한 줄 (선택) | Your taste in one line (optional) |
| `cCollectionSaving` | 저장 중… | Saving… |
| `cCollectionSave` | 전시 저장 | Save collection |
| `cCollectionThemeError` | AI 취향 모음을 불러오지 못했어요. {error} | Could not load your AI taste collections. {error} |
| `cCollectionDeleteTitle` | 전시를 삭제할까요? | Delete this collection? |
| `cCollectionDeleteBody` | ‘{name}’의 묶음이 삭제돼요. 좋아요와 다이어리 기록은 그대로 남아요. | The collection ‘{name}’ will be deleted. Your likes and diary entries will be kept. |
| `cCollectionHeading` | 아카이브 폴더 | Archive folders |
| `cCollectionRefresh` | 아카이브 새로고침 | Refresh archive |
| `cCollectionNew` | 새 전시 | New collection |
| `cCollectionIntro` | 그림을 둘러보고 마음에 드는 작품에 좋아요해 보세요. AI가 끌린 그림들의 분위기를 읽고 ‘잔잔한 저녁에 어울리는 그림’ 같은 감성 폴더를 만들어 드려요. | Browse paintings and like the ones you enjoy. AI reads their mood and creates folders such as ‘Paintings for a quiet evening’. |
| `cCollectionWhenTitle` | AI 취향 폴더는 언제 생기나요? | When do AI taste folders appear? |
| `cCollectionWhenBody` | 작품 3점 정도를 감상하거나 좋아요하면 분위기가 다른 2~4개의 폴더가 생기고, 아직 보지 않은 어울리는 그림도 함께 담겨요.<br>좋아요가 바뀌거나 새 작품을 3점 이상 더 보면 새로 꾸며져요.<br>마음에 드는 폴더는 상세에서 ‘내가 만든 전시로 저장’을 눌러 직접 편집할 수 있어요. | After you view or like about 3 artworks, 2 to 4 folders with different moods appear, including matching paintings you have not seen yet.<br>They are rebuilt when your likes change or you view 3 or more new artworks.<br>To edit a folder you like, open it and choose ‘Save as my collection’. |
| `cCollectionFinding` | 감상한 그림에서 어울리는 분위기를 찾고 있어요… | Finding moods in the paintings you have viewed… |
| `cCollectionLoadError` | 내가 만든 전시를 불러오지 못했어요. {error} | Could not load your collections. {error} |
| `cCollectionAiBadge` | AI 취향 | AI taste |
| `cCollectionThemeSubtitle` | {count}점 · {description} | {count, plural, one{1 artwork} other{{count} artworks}} · {description} |
| `cCollectionPrivateCount` | {count}점 · 나만 보기 | {count, plural, one{1 artwork} other{{count} artworks}} · Only you |
| `cCollectionEdit` | 편집 | Edit |
| `cCollectionDeleteTooltip` | {name} 전시 삭제 | Delete collection {name} |
| `cCollectionLikedTitle` | 좋아요한 작품 | Liked artworks |
| `cCollectionDefaultBadge` | 기본 | Default |
| `cCollectionLikedSubtitle` | {count}점 · 좋아요를 누르면 자동으로 담겨요 | {count, plural, one{1 artwork} other{{count} artworks}} · Likes are added automatically |
| `cCollectionAdded` | 내가 만든 전시에 담았어요. | Added to your collection. |
| `cCollectionPickTitle` | 이 그림을 어디에 담을까요? | Where should this painting go? |
| `cCollectionCount` | {count}점 | {count, plural, one{1 artwork} other{{count} artworks}} |
| `cCollectionCreateFirst` | 전시를 먼저 만들어 보세요. | Create a collection first. |

## 도슨트 채팅·컬렉션 상세·전시 (137)

| 키 | 한국어 | 영어 |
|---|---|---|
| `dCollectionRemoved` | 전시에서 꺼냈어요. | Removed from the collection. |
| `dCollectionAdded` | 전시에 담았어요. | Added to the collection. |
| `dCollectionLoginRequired` | 내가 만든 전시는 로그인 후 볼 수 있어요. | Log in to see your collections. |
| `dCommonLogin` | 로그인 | Log in |
| `dCollectionNotFound` | 전시를 찾을 수 없어요. | Collection not found. |
| `dCollectionNotFoundDetail` | 삭제되었거나 이 계정의 전시가 아닐 수 있어요. | It may have been deleted, or it may belong to another account. |
| `dCollectionToFolders` | 아카이브 폴더로 | Go to archive folders |
| `dCommonReload` | 다시 불러오기 | Reload |
| `dCollectionFolders` | 아카이브 폴더 | Archive folders |
| `dCollectionDefaultDescription` | 내가 고른 그림, 나만의 시선으로. | Paintings I chose, seen my way. |
| `dCollectionWorkCount` | {count}점의 작품 | {count, plural, =1{1 work} other{{count} works}} |
| `dCollectionPrivate` | 나만 보기 | Only you |
| `dCollectionWorksHeading` | 전시에 담긴 그림 | In this collection |
| `dCollectionEditIntro` | 소개 편집 | Edit details |
| `dCollectionManageDone` | 정리 완료 | Done |
| `dCollectionManage` | 작품 정리 | Manage works |
| `dCollectionAddWork` | 작품 담기 | Add works |
| `dCommonRetry` | 다시 시도 | Try again |
| `dCollectionEmpty` | 첫 그림을 기다리는 전시예요. | This collection is waiting for its first painting. |
| `dCollectionEmptyDetail` | 아래에서 작품을 찾아 전시에 담아 보세요. | Find a work below and add it to the collection. |
| `dCollectionChanging` | 변경 중… | Updating… |
| `dCollectionRemoveWork` | 전시에서 꺼내기 | Remove |
| `dCollectionMore` | 그림 더 보기 | Show more |
| `dCollectionSearchHeading` | 전시에 다음 그림을 더해보세요 | Add the next painting |
| `dCollectionSearchHelp` | 작품이나 작가를 검색해 전시에 담을 수 있어요. | Search by artwork or artist to add works to this collection. |
| `dCollectionSearchLabel` | 담고 싶은 작품 찾기 | Find a work to add |
| `dCollectionSearchHint` | 작품명 또는 작가 | Title or artist |
| `dCollectionNoMatch` | 일치하는 작품이 없어요. | No matching works. |
| `dCollectionAddTooltip` | {title} 담기 | Add {title} |
| `dCollectionSavedAs` | ‘{name}’ 전시로 저장했어요. | Saved as the collection ‘{name}’. |
| `dCollectionAutoLoginRequired` | 감상 기록 폴더는 로그인 후 볼 수 있어요. | Log in to see folders from your viewing history. |
| `dCollectionAutoCount` | {count}점 · 감상 기록에 따라 자동으로 바뀌어요 | {count, plural, =1{1 work} other{{count} works}} · updates with your viewing history |
| `dCollectionAutoEmpty` | 아직 이 폴더에 해당하는 감상 기록이 없어요. | Nothing in your viewing history fits this folder yet. |
| `dCollectionBrowse` | 작품 둘러보기 | Browse artworks |
| `dCollectionSaving` | 저장 중… | Saving… |
| `dCollectionSaveAsMine` | 내가 만든 전시로 저장 | Save as my collection |
| `dChatResetTitle` | 이 작품의 대화를 초기화할까요? | Reset the conversation about this artwork? |
| `dChatResetBody` | 저장된 질문과 답변이 삭제됩니다. 작품 감상 기록과 좋아요는 유지돼요. | Saved questions and answers will be deleted. Your viewing history and likes are kept. |
| `dCommonCancel` | 취소 | Cancel |
| `dChatReset` | 대화 초기화 | Reset conversation |
| `dChatTitle` | 도슨트와 대화 | Talk with the docent |
| `dChatSubtitle` | 설명 방식을 고르고 작품에 관해 물어보세요. | Choose an explanation style and ask about the artwork. |
| `dChatPreview` | 미리보기 | Preview |
| `dChatOfferNotice` | 같은 작품에 3번 이상 질문하고 답변을 받으면 내가 만든 전시에 담기를 제안해요. 이미 담은 작품은 제외해요. 제안은 대화마다 한 번이며, 제안만으로 저장되지는 않아요. | After three or more answered questions about the same artwork, the docent suggests adding it to one of your collections, unless you already have. It asks once per conversation, and nothing is saved until you choose. |
| `dChatEmptyTitle` | 무엇이 궁금한가요? | What would you like to know? |
| `dChatEmptyBody` | 작품의 작은 디테일부터 작가의 이야기까지. | From small details in the work to the artist's story. |
| `dChatLoadingHistory` | 이 작품과 나눈 대화를 불러오고 있어요. | Loading your conversation about this artwork… |
| `dChatHistoryError` | 이전 대화를 불러오지 못했어요. {error} | We couldn't load your earlier conversation. {error} |
| `dChatReloadHistory` | 대화 다시 불러오기 | Reload conversation |
| `dChatDocent` | 도슨트 | Docent |
| `dChatResetting` | 대화를 정리하고 있어요… | Clearing the conversation… |
| `dChatAnswering` | 도슨트가 답변하고 있어요… | The docent is answering… |
| `dChatRetryAnswer` | 답변 다시 요청하기 | Ask for the answer again |
| `dChatQuestionWhere` | 어디부터 보면 좋을까요? | Where should I look first? |
| `dChatQuestionWhen` | 언제 그린 작품인가요? | When was this painted? |
| `dChatQuestionArtist` | 작가에 대해 알려주세요 | Tell me about the artist |
| `dChatInputHint` | 이 그림에 대해 궁금한 점을 물어보세요. | Ask about this painting. |
| `dChatSend` | 질문 보내기 | Send question |
| `dChatDemoNote` | 미리보기 답변입니다. 실제 AI 답변과 구분해 주세요. | These are preview answers, not real AI responses. |
| `dChatSourcesTitle` | 답변의 근거 자료 | Sources for this answer |
| `dChatSourcePending` | 출처 정보 확인 중 | Source details pending |
| `dChatSourceLicense` | 이용 조건: {license} | Terms of use: {license} |
| `dChatSourceOpen` | 원문 확인하기 | View original |
| `dChatBasisHeading` | 편집 보강 근거 | References for editorial additions |
| `dChatBasisFallback` | 근거 자료 | Reference |
| `dCommonClose` | 닫기 | Close |
| `dChatStyleEasy` | 쉬운 말로 핵심을 설명 | The essentials in plain language |
| `dChatStyleStandard` | 미술 용어와 표현 효과를 함께 설명 | Art terms and visual effects explained |
| `dChatStyleDeep` | 기법과 관련 맥락까지 폭넓고 깊이 있게 설명 | In depth, with technique and context |
| `dChatStyleSemantics` | {name} 설명, {detail} | {name} explanation: {detail} |
| `dChatOfferCreate` | ‘{name}’ 만들기 | Create ‘{name}’ |
| `dChatOfferCreated` | ‘{name}’ 전시를 만들었어요. | Created the collection ‘{name}’. |
| `dChatOfferAddTo` | {name}에 담기 | Add to {name} |
| `dChatOfferAdded` | ‘{name}’에 담았어요. | Added to ‘{name}’. |
| `dChatOfferNew` | 새 전시 | New collection |
| `dChatOfferDecline` | 괜찮아요 | No, thanks |
| `dExhibitionRecheck` | 전시장 위치를 다시 확인해 주세요. | Please confirm your location at the venue again. |
| `dExhibitionLocationUnavailable` | 지금은 위치 확인을 할 수 없어요. 잠시 후 다시 시도해 주세요. | Location check is unavailable right now. Please try again shortly. |
| `dExhibitionLocationDenied` | 위치 권한이 꺼져 있어요. 브라우저 설정에서 위치를 허용한 뒤 다시 눌러 주세요. | Location access is off. Allow it in your browser settings, then try again. |
| `dExhibitionLocationUnsupported` | 이 브라우저에서는 위치를 확인할 수 없어요. | This browser can't check your location. |
| `dExhibitionLocationFailed` | 위치를 확인하지 못했어요. 잠시 후 다시 시도해 주세요. | We couldn't confirm your location. Please try again shortly. |
| `dExhibitionVenueOnly` | 전시장 안에서만 전체 가이드를 열 수 있어요. | The full guide opens only inside the venue. |
| `dExhibitionClosed` | 지금은 전시 기간이 아니에요. | This exhibition is not open right now. |
| `dExhibitionLoadFailed` | 전시 안내를 불러오지 못했어요. | We couldn't load the exhibition guide. |
| `dExhibitionClosedDetail` | 이 안내는 전시가 열리는 동안에만 볼 수 있어요. | This guide is available only while the exhibition is open. |
| `dExhibitionExplore` | 도슨톡 둘러보기 | Explore Docentalk |
| `dExhibitionSampleEyebrow` | EXHIBITION GUIDE · 예시 | EXHIBITION GUIDE · SAMPLE |
| `dExhibitionOfficial` | 공식 전시 안내 보기 | Official exhibition page |
| `dExhibitionWorksInOrder` | 작품 {count}점 · 관람 순서 | {count, plural, =1{1 work} other{{count} works}} · viewing order |
| `dExhibitionPreviewWorks` | 미리 보는 작품 {count}점 | Preview: {count, plural, =1{1 work} other{{count} works}} |
| `dExhibitionEndedEyebrow` | 종료된 전시 | PAST EXHIBITION |
| `dExhibitionEndedBody` | 전시가 끝나 작품과 해설은 볼 수 없어요. | The exhibition has ended, so its works and commentary are no longer available. |
| `dExhibitionGateTitle` | 전체 작품과 해설, 도슨트 대화는 전시장에서 열려요. | All works, commentary and the docent open at the venue. |
| `dExhibitionGatePrivacy` | 위치는 전시장 안에 계신지 확인하는 데만 쓰고 저장하지 않아요. | Your location is used only to confirm you are inside the venue, and is not stored. |
| `dExhibitionChecking` | 위치를 확인하고 있어요 | Checking your location |
| `dExhibitionUnlock` | 전시장에 계신가요? 위치를 확인하고 전체 가이드 열기 | At the venue? Check location and open the full guide |
| `dExhibitionShownUntil` | 지금은 걸려 있지 않아요 ({until}까지 전시) | Not on view now (shown until {until}) |
| `dExhibitionShownFrom` | 지금은 걸려 있지 않아요 ({from}부터 전시) | Not on view now (shown from {from}) |
| `dExhibitionShownBetween` | 지금은 걸려 있지 않아요 ({from} ~ {until} 전시) | Not on view now (shown {from} – {until}) |
| `dExhibitionWorkSemantics` | {number}번 {title} | No. {number}, {title} |
| `dExhibitionPeriod` | {start} ~ {end} | {start} – {end} |
| `dMuseumCount` | 소장품 전체가 아니라, Docentalk에 해설이 준비된 {count}점이에요. | Not the full collection: {count, plural, =1{1 work} other{{count} works}} with commentary on Docentalk. |
| `dArtworkLoadFailed` | 작품을 불러오지 못했어요. | We couldn't load the artwork. |
| `dMuseumEmpty` | 이 미술관의 작품이 아직 없어요. | No works from this museum yet. |
| `dArtworkVenueOnly` | 전시장에서 열리는 작품이에요. | This work opens at the venue. |
| `dArtworkNotFound` | 이 전시의 작품을 찾을 수 없어요. | We couldn't find that work in this exhibition. |
| `dArtworkVenueOnlyDetail` | 전시장 위치를 확인하면 해설과 도슨트 대화가 열려요. | Confirm your location at the venue to open the commentary and docent. |
| `dArtworkToGuide` | 전시 안내로 가기 | Go to exhibition guide |
| `dArtworkMedium` | 재료 | Medium |
| `dArtworkSize` | 크기 | Size |
| `dArtworkHeldBy` | 소장처 | Collection |
| `dArtworkImageSource` | 이미지 출처 | Image source |
| `dArtworkImageLicense` | 이미지 이용 | Image terms |
| `dArtworkOriginal` | 원본 작품 정보와 이용 조건 | Original record and terms of use |
| `dArtworkLockedBody` | 해설 전문과 도슨트 대화는 전시장에서 열려요. | The full commentary and the docent open at the venue. |
| `dArtworkBackToGuide` | ‹ 전시 안내 | ‹ Exhibition guide |
| `dReviewConnectPrompt` | 관람평을 남기려면 계정을 연결해 주세요 | Connect an account to leave a review |
| `dReviewDeleteTitle` | 관람평을 지울까요? | Delete your review? |
| `dReviewDeleteBody` | 지운 관람평은 되돌릴 수 없어요. | A deleted review can't be restored. |
| `dReviewDelete` | 지우기 | Delete |
| `dReviewConnect` | 계정 연결하기 | Connect account |
| `dReviewLogin` | 로그인하기 | Log in |
| `dReviewMine` | 내 관람평 | Your review |
| `dReviewEdit` | 고치기 | Edit |
| `dReviewEditExpired` | 관람 후 30일이 지나 고칠 수 없어요 | Reviews can't be edited more than 30 days after your visit |
| `dReviewWriteExpired` | 관람 후 30일이 지나 남길 수 없어요 | Reviews can't be written more than 30 days after your visit |
| `dReviewVisitorsOnly` | 전시장에서 위치를 확인한 분만 남길 수 있어요 | Only visitors who confirmed their location at the venue can write a review |
| `dReviewHint` | 전시를 보고 느낀 점을 남겨 주세요 | Share your thoughts on the exhibition |
| `dReviewSaving` | 저장하고 있어요 | Saving |
| `dReviewSaveEdit` | 고친 내용 저장 | Save changes |
| `dReviewSubmit` | 관람평 남기기 | Post review |
| `dReviewTitle` | 관람평 | Visitor reviews |
| `dReviewNoneEnded` | 남겨진 관람평이 없어요. | No reviews were left. |
| `dReviewNone` | 아직 관람평이 없어요. | No reviews yet. |
| `dReviewLoading` | 불러오고 있어요 | Loading |
| `dReviewMore` | 관람평 더 보기 | Show more reviews |
| `dReviewEdited` | 수정됨 | Edited |

## 언어 전환 (3)

| 키 | 한국어 | 영어 |
|---|---|---|
| `settings` | 설정 | Settings |
| `languageSwitch` | 언어 바꾸기 | Change language |
| `textInKorean` | 한국어 원문입니다. | This text is in Korean. |
