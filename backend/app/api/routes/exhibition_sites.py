"""협업 전시 화면의 경로 (/api/x/<slug>/...). 전시마다 전용 DB를 읽는다.

통행증(X-Exhibition-Pass)이 없으면 홍보용 작품의 기본 정보와 이미지만 내준다. 전체 작품·해설 전문·
도슨트 대화는 전시장 위치 확인(enter)을 통과해야 열린다. 전시 작품은 기록(대화·좋아요 등)을 남기지 않는다.
"""

import hmac
import logging
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session

from app.api.routes.chat import _frame
from app.core.auth import Visitor
from app.core.config import get_settings
from app.core.exceptions import NotFoundError
from app.core.timeutil import local_date, utcnow
from app.db.session import DbSession
from app.docent import stream as docent_stream
from app.exhibitions import gate, registry
from app.exhibitions.registry import Site
from app.i18n import LangParam, translate
from app.schemas.chat import ChatRequest, ChatResponse, SpokenSentence
from app.schemas.exhibition import (
    EnterRequest,
    EnterResponse,
    ExhibitionArtworkDetail,
    ExhibitionDetail,
    ReviewEnterRequest,
    SiteArtwork,
)
from app.services import (
    exhibition_record_service,
    exhibition_review_service,
    exhibition_service,
)
from app.services.exhibition_service import View, site_image_url, to_card, visible

router = APIRouter(prefix="/x/{slug}", tags=["exhibitions"])
logger = logging.getLogger(__name__)

ON_SITE_ONLY = "전시장 안에서만 전체 가이드를 열 수 있어요."


def get_site(slug: str) -> Site:
    site = registry.sites().get(slug)
    if site is None:
        raise NotFoundError("진행 중인 전시가 아닙니다.")
    return site


def site_db(site: Annotated[Site, Depends(get_site)]) -> Iterator[Session]:
    with registry.session_factory(site)() as session:
        yield session


def get_view(
    site: Annotated[Site, Depends(get_site)], db: Annotated[Session, Depends(site_db)]
) -> View:
    return exhibition_service.load_view(db, site)


SiteView = Annotated[View, Depends(get_view)]
PassHeader = Annotated[str | None, Header(alias="X-Exhibition-Pass")]


def _secret() -> str | None:
    secret = get_settings().exhibition_pass_secret
    return secret.get_secret_value() if secret else None


def _unlocked(view: View, token: str | None) -> bool:
    secret = _secret()
    return bool(secret) and gate.is_valid(token, view.site.slug, secret, datetime.now(UTC))


def _find(view: View, artwork_id: int) -> SiteArtwork:
    for artwork in view.artworks:
        if artwork.id == artwork_id:
            return artwork
    raise NotFoundError("이 전시의 작품이 아닙니다.")


@router.get("")
def get_exhibition(view: SiteView, token: PassHeader = None) -> ExhibitionDetail:
    """전시 정보. 잠겨 있으면 홍보용 작품만, 열려 있으면 관람 순서의 전체 작품."""
    unlocked = _unlocked(view, token)
    cards = [to_card(view.site.slug, a) for a in visible(view.artworks, unlocked)]
    return ExhibitionDetail(
        **view.card.model_dump(exclude={"promo_artworks"}),
        promo_artworks=[c for c in cards if c.is_promo],
        unlocked=unlocked,
        artworks=cards,
    )


@router.post("/enter", response_model=EnterResponse)
def enter(body: EnterRequest, view: SiteView, user: Visitor, main_db: DbSession) -> EnterResponse:
    """현재 위치가 전시장 반경 안이면 2시간짜리 통행증을 준다.

    로그인(손님 포함)이 필요하다. 통과하면 본 DB에 관람 기록(사용자·전시·날짜)만 남긴다. 좌표는 저장하지 않는다.
    """
    secret = _secret()
    if not secret:
        raise HTTPException(503, "전시 가이드를 지금은 열 수 없어요. 잠시 후 다시 시도해 주세요.")
    if not body.is_plausible:
        raise HTTPException(422, "위치 값이 올바르지 않아요.")
    if view.venue_lat is None or view.venue_lng is None or not gate.is_inside(
        venue_lat=view.venue_lat,
        venue_lng=view.venue_lng,
        radius_m=view.venue_radius_m,
        lat=body.lat,
        lng=body.lng,
        accuracy=body.accuracy,
    ):
        raise HTTPException(403, ON_SITE_ONLY)
    exhibition_record_service.ensure(main_db, view.card)  # 관람평이 이어질 전시 기록을 먼저 둔다
    exhibition_review_service.record_visit(main_db, user.id, view.site.slug, local_date(utcnow()))
    token, expires_at = gate.issue(view.site.slug, secret, datetime.now(UTC))
    return EnterResponse(token=token, expires_at=expires_at)


@router.post("/review-enter", response_model=EnterResponse)
def review_enter(body: ReviewEnterRequest, view: SiteView) -> EnterResponse:
    """주최 측 검토자용: 전용 코드를 맞게 보내면 전시장 밖에서도 12시간짜리 통행증을 준다.

    코드를 정하지 않은 서버에서는 경로가 없는 것처럼 404다. 로그인·관람 기록 없이 통행증만 준다.
    shortcut: 시도 횟수 제한이 없다, 코드는 24자 이상 무작위로 정하고 검토가 끝나면 지운다.
    """
    secret = _secret()
    configured = get_settings().exhibition_review_code
    if not secret or configured is None:
        raise HTTPException(404, "Not Found")
    if not hmac.compare_digest(body.code.encode(), configured.get_secret_value().encode()):
        raise HTTPException(403, "검토용 코드가 올바르지 않아요.")
    token, expires_at = gate.issue(view.site.slug, secret, datetime.now(UTC), gate.REVIEW_PASS_LIFETIME)
    return EnterResponse(token=token, expires_at=expires_at)


@router.get("/artworks/{artwork_id}")
def get_artwork(artwork_id: int, view: SiteView, token: PassHeader = None) -> ExhibitionArtworkDetail:
    """전시 작품 한 점. 잠겨 있으면 홍보용 작품의 짧은 소개까지만."""
    artwork = _find(view, artwork_id)
    unlocked = _unlocked(view, token)
    if not unlocked and not artwork.is_promo:
        raise HTTPException(403, ON_SITE_ONLY)
    values = artwork.model_dump()
    values["image_url"] = site_image_url(view.site.slug, artwork.image_url)
    if not unlocked and artwork.description:
        from scripts.preprocess import first_sentences

        values["description"] = first_sentences(artwork.description, 2)
    return ExhibitionArtworkDetail(**values, unlocked=unlocked)


@router.get("/images/{filename}")
def get_image(
    filename: str, view: SiteView, token: Annotated[str | None, Query(alias="pass")] = None
) -> FileResponse:
    """전시 작품 이미지. <img> 는 헤더를 못 보내므로 통행증을 쿼리로 받는다."""
    # 전시 작품의 이미지 이름과 정확히 같을 때만 연다 (폴더 밖 경로·다른 파일 차단).
    artwork = next(
        (a for a in view.artworks if a.image_url and a.image_url.rsplit("/", 1)[-1] == filename), None
    )
    is_poster = view.poster is not None and view.poster == filename  # 포스터는 배너에 쓰므로 공개
    path = view.site.images_dir / filename
    if (artwork is None and not is_poster) or not path.is_file():
        raise NotFoundError("이미지를 찾을 수 없습니다.")
    if artwork is not None and not artwork.is_promo and not is_poster and not _unlocked(view, token):
        raise HTTPException(403, ON_SITE_ONLY)
    # 통행증이 주소에 들어가므로 공유 캐시에 남기지 않는다.
    return FileResponse(path, headers={"Cache-Control": "private, max-age=3600"})


@router.post("/artworks/{artwork_id}/chat/stream")
async def ask_stream(
    artwork_id: int,
    body: ChatRequest,
    view: SiteView,
    db: Annotated[Session, Depends(site_db)],
    lang: LangParam,
    token: PassHeader = None,
) -> StreamingResponse:
    """전시 작품 도슨트. 홍보용 작품도 대화는 현장에서만 열린다. 대화는 저장하지 않는다. `lang=en`이면 영어로 답한다."""
    _find(view, artwork_id)
    if not _unlocked(view, token):
        raise HTTPException(403, ON_SITE_ONLY)

    async def events():
        # 이 요청의 검색·작가 별칭을 전시 폴더의 것으로 바꾼다. 요청마다 컨텍스트가 따로라 되돌릴 필요가 없다.
        registry.current.set(view.site)
        try:
            async for item in docent_stream.keepalive(docent_stream.answer_events(
                db, artwork_id=artwork_id, body=body, user_id=None, lang=lang
            )):
                if item is None:
                    yield ": keepalive\n\n"
                    continue
                event, payload = item
                if event == "done":
                    assert isinstance(payload, ChatResponse)
                    frame = payload.model_dump(mode="json")
                    if frame["suggestion"] is None:
                        del frame["suggestion"]
                    yield _frame(event, frame)
                else:
                    assert isinstance(payload, SpokenSentence)
                    yield _frame(event, payload.model_dump())
        except HTTPException as exc:
            yield _frame("error", {"message": translate(str(exc.detail), lang)})
        except NotFoundError as exc:
            yield _frame("error", {"message": translate(exc.detail, lang)})
        except Exception as exc:  # noqa: BLE001 -- SSE boundary must end with a safe error frame.
            logger.error("Exhibition docent stream failed for %s/%s: %s", view.site.slug, artwork_id, type(exc).__name__)
            yield _frame("error", {"message": translate("AI 응답을 완료하지 못했어요. 다시 시도해 주세요.", lang)})

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"},
    )
