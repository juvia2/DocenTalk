"""TiDB 연결을 요청이 없을 때도 살려 둔다.

TiDB Cloud Starter의 AWS 공개 주소는 340초 동안 오가는 게 없으면 연결을 끊고, TCP keep-alive로는
막을 수 없다. 연결 수명은 5분(`pool_recycle=300`)을 권장한다(docs.pingcap.com/tidbcloud/serverless-limitations).
그대로 두면 쉬었다 온 첫 요청이 도쿄까지 연결을 새로 맺느라 2~3초를 기다린다. 그래서 뒤에서 주기적으로
놀고 있는 연결에 핑을 보내고, 수명이 다 돼 가는 연결은 요청보다 먼저 새로 맺는다.
"""

import asyncio
import logging
import time
from collections.abc import Callable, Iterable

from fastapi.concurrency import run_in_threadpool
from sqlalchemy import Engine, event

log = logging.getLogger(__name__)

BORN = "docentalk_born"
EVERY_SECONDS = 60  # 340초 무응답 끊김보다 충분히 짧게
MAX_AGE_SECONDS = 240  # pool_recycle(300)에 닿기 전에 뒤에서 바꾼다


def track_age(engine: Engine) -> None:
    """새 DBAPI 연결마다 만든 시각을 남긴다."""

    @event.listens_for(engine, "connect")
    def _stamp(dbapi_connection, record):
        record.info[BORN] = time.monotonic()


def _hold(engine: Engine, n: int):
    return [engine.raw_connection() for _ in range(n)]


def _release(conns) -> None:
    for c in conns:
        c.close()


def refresh_idle(engine: Engine, max_age: float, now: Callable[[], float] = time.monotonic) -> int:
    """풀에 놀고 있는 연결을 모두 꺼내 오래된 것은 바꾸고, 전부 핑을 보낸 뒤 돌려놓는다."""
    n = engine.pool.checkedin()
    if not n:
        return 0
    conns = _hold(engine, n)
    try:
        for c in conns:
            if now() - c.info.get(BORN, 0.0) > max_age:
                c.invalidate()  # 다음에 꺼낼 때 새로 맺는다: 아래 핑 단계에서 뒤에서 맺어진다
    finally:
        _release(conns)
    conns = _hold(engine, n)
    try:
        for c in conns:
            cur = c.cursor()
            cur.execute("SELECT 1")
            cur.fetchall()
            cur.close()
    finally:
        _release(conns)
    return n


async def run(engines: Callable[[], Iterable[Engine]], every: float = EVERY_SECONDS) -> None:
    """앱이 떠 있는 동안 돈다. 한 번 실패해도 다음 주기에 다시 한다."""
    while True:
        await asyncio.sleep(every)
        for engine in engines():
            try:
                await run_in_threadpool(refresh_idle, engine, MAX_AGE_SECONDS)
            except Exception as exc:  # noqa: BLE001 -- 연결 유지 실패가 앱을 멈추면 안 된다.
                log.warning("DB 연결 유지 실패(%s): %s", engine.url.database, type(exc).__name__)
