"""미술사 노트는 일반 자리를 차지하지 않고, 질문과 가까울 때만 따로 붙는다."""

from app.rag import retriever
from app.repositories.document_repository import DocumentSource

# (청크 id, 문서 id, doc_type, 작품 id, 질문 벡터 [1, 0] 과의 거리를 정하는 벡터)
ROWS = [
    ("1", 10, "artwork_commentary", 7, [1.0, 0.1]),
    ("2", 20, "artist_bio", None, [1.0, 0.3]),
    ("3", 21, "artist_bio", None, [1.0, 0.4]),
    ("4", 22, "artist_bio", None, [1.0, 0.5]),
    ("5", 23, "artist_bio", None, [1.0, 0.6]),
    ("6", 24, "artist_bio", None, [1.0, 0.7]),  # 일반 자리 다섯 번째
    ("7", 30, "art_history", None, [1.0, 0.2]),  # 가까운 노트
    ("8", 31, "art_history", None, [0.0, 1.0]),  # 먼 노트 (거리 1.0)
    ("9", 30, "art_history", None, [1.0, 0.25]),  # 가장 가까운 노트의 둘째 청크
    ("10", 30, "art_history", None, [1.0, 0.26]),  # 같은 노트의 셋째 청크 (자리 없음)
    ("11", 32, "art_history", None, [1.0, 0.3]),  # 둘째로 가까운 노트
    ("12", 32, "art_history", None, [1.0, 0.31]),  # 둘째 노트의 둘째 청크 (자리 없음)
]


def _match(meta: dict, where: dict) -> bool:
    if "$and" in where:
        return all(_match(meta, w) for w in where["$and"])
    (key, cond), = where.items()
    if isinstance(cond, dict):
        (op, value), = cond.items()
        return meta.get(key) in value if op == "$in" else meta.get(key) != value
    return meta.get(key) == cond


class FakeCollection:
    def _rows(self, where):
        for i, doc_id, doc_type, artwork_id, vec in ROWS:
            meta = {"document_id": doc_id, "doc_type": doc_type, "doc_key": f"d/{doc_id}", "chunk_index": 0}
            if artwork_id:
                meta["artwork_id"] = artwork_id
            if where is None or _match(meta, where):
                yield i, meta, vec

    def get(self, ids=None, where=None, include=None):
        rows = [r for r in self._rows(where) if ids is None or r[0] in ids]
        return {"ids": [r[0] for r in rows], "documents": ["본문"] * len(rows),
                "metadatas": [r[1] for r in rows], "embeddings": [r[2] for r in rows]}

    def query(self, query_embeddings, n_results, where, include):
        hits = sorted(retriever._fetch_with_distance(self, query_embeddings[0], where=where),
                      key=lambda h: h["distance"])[:n_results]
        return {"ids": [[h["id"] for h in hits]], "documents": [[h["content"] for h in hits]],
                "metadatas": [[h["metadata"] for h in hits]], "distances": [[h["distance"] for h in hits]]}


def test_notes_get_their_own_seat_and_far_notes_are_left_out(monkeypatch):
    doc_types = {doc_id: doc_type for _, doc_id, doc_type, _, _ in ROWS}
    monkeypatch.setattr(retriever.repo, "scope_document_ids", lambda s, a: list(doc_types))
    monkeypatch.setattr(retriever.repo, "pinned_chunk_ids", lambda s, a, scope: [])
    monkeypatch.setattr(retriever.repo, "document_sources", lambda s, ids: {
        i: DocumentSource(i, f"d/{i}", doc_types[i], "제목", None, None, None) for i in ids})

    docs = retriever.retrieve(None, 7, "질문", collection=FakeCollection(), embed=lambda q: [1.0, 0.0])
    got = [d.metadata["document_id"] for d in docs]

    assert set(got) == {10, 20, 21, 22, 23, 30, 32}  # 일반 5자리는 그대로, 가까운 노트들이 더해짐
    assert 31 not in got  # 먼 노트는 넣지 않는다
    # 가장 가까운 노트는 청크 2개(개관형 노트는 한 대목만으로 답이 안 됨), 다음 노트는 1개
    assert sorted(d.metadata["chunk_id"] for d in docs if d.metadata["doc_type"] == "art_history") == [7, 9, 11]
