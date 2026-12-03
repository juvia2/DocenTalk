"""계정에 연결하지 않은 오래된 손님(is_guest=1)을 지운다. 관람 기록 등은 CASCADE 로 함께 지워진다.

``backend/`` 에서 실행::

    uv run python -m scripts.cleanup_guests --dry-run  # 지울 수만 출력
    uv run python -m scripts.cleanup_guests            # 삭제 (기본 90일)

가입일이 기준일 이전이고, 기준일 이후의 관람 기록도 없는 손님만 지운다.
"""

from __future__ import annotations

import argparse
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import delete, exists, func, select


def guest_cutoff(today: date, days: int = 90) -> date:
    return today - timedelta(days=days)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="오래된 손님 계정 정리")
    parser.add_argument("--days", type=int, default=90)
    parser.add_argument("--dry-run", action="store_true", help="지우지 않고 수만 출력")
    args = parser.parse_args(argv)
    if args.days < 1:
        parser.error("--days 는 1 이상이어야 합니다")

    from app.core.timeutil import local_date, utcnow
    from app.db.session import SessionLocal
    from app.models.exhibition_community import ExhibitionVisit
    from app.models.user import User

    cutoff = guest_cutoff(local_date(utcnow()), args.days)
    # created_at 은 naive UTC 라서 기준일 00:00 UTC 와 비교한다(하루 안쪽 오차는 무시).
    cutoff_at = datetime.combine(cutoff, datetime.min.time(), tzinfo=UTC).replace(tzinfo=None)
    recent_visit = exists().where(ExhibitionVisit.user_id == User.id, ExhibitionVisit.visited_on >= cutoff)
    stale = (User.is_guest.is_(True), User.created_at < cutoff_at, ~recent_visit)

    with SessionLocal() as session:
        count = session.scalar(select(func.count()).select_from(User).where(*stale))
        print(f"기준일 {cutoff} 이전 손님 {count}명을 지웁니다." + (" [dry-run]" if args.dry_run else ""))
        if count and not args.dry_run:
            # 조건을 DELETE 에 다시 걸어, 그 사이 가입하거나 관람한 사용자는 지우지 않는다.
            result = session.execute(delete(User).where(*stale))
            session.commit()
            print(f"실제로 지운 수: {result.rowcount}명")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
