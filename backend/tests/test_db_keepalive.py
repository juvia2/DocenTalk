"""DB 연결 유지: 놀고 있는 연결에 핑을 보내고, 오래된 연결은 요청이 오기 전에 바꾼다."""

from sqlalchemy import create_engine, event

from app.db.keepalive import refresh_idle, track_age


def make_engine(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'k.db'}", pool_size=3)
    track_age(engine)
    return engine


def open_connections(engine, n):
    conns = [engine.raw_connection() for _ in range(n)]
    for c in conns:
        c.close()  # 풀에 돌려놓는다


def count_new_connections(engine):
    created = []
    event.listen(engine, "connect", lambda dbapi, rec: created.append(dbapi))
    return created


def test_pings_every_idle_connection_without_growing_the_pool(tmp_path):
    engine = make_engine(tmp_path)
    open_connections(engine, 2)
    created = count_new_connections(engine)

    assert refresh_idle(engine, max_age=240) == 2
    assert created == []
    assert engine.pool.checkedin() == 2


def test_replaces_a_connection_older_than_max_age(tmp_path):
    engine = make_engine(tmp_path)
    open_connections(engine, 1)
    created = count_new_connections(engine)

    refresh_idle(engine, max_age=240, now=lambda: 1e12)

    assert len(created) == 1
    assert engine.pool.checkedin() == 1


def test_empty_pool_opens_nothing(tmp_path):
    engine = make_engine(tmp_path)
    created = count_new_connections(engine)

    assert refresh_idle(engine, max_age=240) == 0
    assert created == []


def test_run_keeps_going_after_a_failure(tmp_path, monkeypatch):
    import asyncio

    from app.db import keepalive

    engine = make_engine(tmp_path)
    calls = []

    def flaky(e, max_age):
        calls.append(e)
        if len(calls) == 1:
            raise OSError("network")
        return 0

    monkeypatch.setattr(keepalive, "refresh_idle", flaky)

    async def main():
        task = asyncio.create_task(keepalive.run(lambda: [engine], every=0.01))
        await asyncio.sleep(0.1)
        task.cancel()

    asyncio.run(main())
    assert len(calls) >= 2
