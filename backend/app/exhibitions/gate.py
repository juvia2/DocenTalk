"""전시장 위치 판정과 통행증. 판정은 전부 서버에서 한다.

알려진 한계: 브라우저 위치는 개발자 도구로 속일 수 있다. 우연한 외부 접근과 주소 공유를 막는 용도다.
"""

import hashlib
import hmac
import math
from datetime import datetime, timedelta

PASS_LIFETIME = timedelta(hours=2)
REVIEW_PASS_LIFETIME = timedelta(hours=12)
MAX_ACCURACY_M = 500
EARTH_RADIUS_M = 6_371_000


def distance_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """두 좌표 사이의 지표면 거리(하버사인)."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (
        math.sin((p2 - p1) / 2) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lng2 - lng1) / 2) ** 2
    )
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def is_inside(*, venue_lat: float, venue_lng: float, radius_m: int, lat: float, lng: float, accuracy: float) -> bool:
    """보고된 오차(accuracy)만큼은 봐준다. 실내에서 위치가 튀어 현장 관람객이 막히는 것을 줄인다."""
    if not all(math.isfinite(v) for v in (lat, lng, accuracy)):
        return False
    if not (-90 <= lat <= 90 and -180 <= lng <= 180 and 0 <= accuracy <= MAX_ACCURACY_M):
        return False
    return distance_m(venue_lat, venue_lng, lat, lng) - accuracy <= radius_m


def _sign(slug: str, expires: int, secret: str) -> str:
    return hmac.new(secret.encode(), f"{slug}.{expires}".encode(), hashlib.sha256).hexdigest()


def issue(slug: str, secret: str, now: datetime, lifetime: timedelta = PASS_LIFETIME) -> tuple[str, datetime]:
    expires_at = now + lifetime
    expires = int(expires_at.timestamp())
    return f"{slug}.{expires}.{_sign(slug, expires, secret)}", expires_at


def is_valid(token: str | None, slug: str, secret: str, now: datetime) -> bool:
    # slug 에는 점이 없다(SLUG 형식). 뒤에서부터 나눠 형식이 다르면 거절한다.
    parts = (token or "").rsplit(".", 2)
    # 길이 제한: 아주 긴 숫자는 int() 가 ValueError 를 내 500 이 된다.
    if (
        len(parts) != 3
        or parts[0] != slug
        or len(parts[1]) > 12
        or not parts[1].isascii()
        or not parts[1].isdigit()
    ):
        return False
    expires = int(parts[1])
    if not hmac.compare_digest(parts[2].encode(), _sign(slug, expires, secret).encode()):
        return False
    return now.timestamp() < expires
