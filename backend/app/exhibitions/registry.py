"""등록된 전시 폴더(EXHIBITION_DIRS)와 요청마다 바뀌는 "현재 전시".

전시 요청(/api/x/<slug>/...)은 `use(site)` 안에서 처리한다. 그 안에서는 Chroma 컬렉션과
작가 별칭이 전시 폴더의 것으로 바뀐다(app.clients.chroma_client, app.rag.classifier).
"""

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import PROJECT_ROOT, get_settings
from app.db.keepalive import track_age

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Site:
    slug: str
    dir: Path
    database: str

    @property
    def data_dir(self) -> Path:
        return self.dir / "data"

    @property
    def images_dir(self) -> Path:
        return self.dir / "images" / "files"

    @property
    def chroma_path(self) -> Path:
        return self.dir / "chroma"


def parse_dirs(value: str, root: Path) -> list[Site]:
    """쉼표로 나열한 전시 폴더를 읽는다. 폴더 이름이 slug, data/DATABASE 내용이 DB 이름이다."""
    found = []
    for item in (v.strip() for v in value.split(",")):
        if not item:
            continue
        folder = Path(item) if Path(item).is_absolute() else root / item
        marker = folder / "data" / "DATABASE"
        database = marker.read_text(encoding="utf-8").strip() if marker.is_file() else ""
        if not database:
            log.warning("전시 폴더 %s 에 data/DATABASE 가 없어 건너뜁니다.", folder)
            continue
        found.append(Site(folder.name, folder, database))
    return found


@lru_cache
def sites() -> dict[str, Site]:
    return {s.slug: s for s in parse_dirs(get_settings().exhibition_dirs, PROJECT_ROOT)}


@lru_cache
def session_factory(site: Site) -> sessionmaker[Session]:
    """본 DB와 같은 접속 정보에 DB 이름만 바꾼다. 연결은 처음 쓸 때 맺는다."""
    settings = get_settings()
    engine = create_engine(
        settings.sqlalchemy_url.set(database=site.database),
        pool_pre_ping=True,
        pool_recycle=300,
        connect_args=settings.tidb_connect_args,
    )
    track_age(engine)
    return sessionmaker(bind=engine, class_=Session, autoflush=False, expire_on_commit=False)


current: ContextVar[Site | None] = ContextVar("current_exhibition_site", default=None)


@contextmanager
def use(site: Site) -> Iterator[Site]:
    token = current.set(site)
    try:
        yield site
    finally:
        current.reset(token)
