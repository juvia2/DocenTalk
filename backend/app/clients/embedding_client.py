"""텍스트를 벡터로 바꾼다. 문서 청크 적재(scripts.build_chunks)와 챗봇 질문 임베딩이 함께 쓴다.

질문과 문서는 반드시 같은 모델로 임베딩해야 거리 값이 의미가 있다.
모델 이름은 설정(EMBEDDING_MODEL)에서, 차원 수는 DB 컬럼 정의에서 읽는다.
Voyage AI REST API 를 httpx 로 직접 부른다 (Claude 에는 임베딩 API 가 없다).
"""

import time

import httpx

from app.core.config import get_settings
from app.models.base import EMBEDDING_DIMENSION

VOYAGE_URL = "https://api.voyageai.com/v1/embeddings"
MAX_RETRIES = 5


def model_name() -> str:
    """`document_chunks.embedding_model` 에 기록할 이름."""
    return get_settings().embedding_model


def _embed(texts: list[str], input_type: str) -> list[list[float]]:
    settings = get_settings()
    if settings.voyage_api_key is None:
        raise RuntimeError(".env 에 VOYAGE_API_KEY 가 없습니다.")
    body = {
        "input": texts,
        "model": settings.embedding_model,
        "input_type": input_type,
        "output_dimension": EMBEDDING_DIMENSION,
    }
    headers = {"Authorization": f"Bearer {settings.voyage_api_key.get_secret_value()}"}
    for attempt in range(MAX_RETRIES):
        response = httpx.post(VOYAGE_URL, json=body, headers=headers, timeout=60)
        # 429(요청 한도)·5xx 는 잠시 뒤 다시 보낸다. 결제수단 없는 계정은 분당 요청 수가 매우 적다.
        retryable = response.status_code == 429 or response.status_code >= 500
        if retryable and attempt < MAX_RETRIES - 1:
            time.sleep(min(5 * 2**attempt, 60))
            continue
        response.raise_for_status()
        data = sorted(response.json()["data"], key=lambda d: d["index"])
        return [d["embedding"] for d in data]
    raise AssertionError("unreachable")


def embed_texts(texts: list[str]) -> list[list[float]]:
    """여러 건을 배치로 임베딩한다. 결과 순서는 입력 순서와 같다."""
    size = get_settings().embedding_batch_size  # 한 번의 API 호출에 보내는 건수
    vectors = [v for i in range(0, len(texts), size) for v in _embed(texts[i : i + size], "document")]
    _check(vectors)
    return vectors


def embed_query(text: str) -> list[float]:
    [vector] = _embed([text], "query")
    _check([vector])
    return vector


def _check(vectors: list[list[float]]) -> None:
    """모델과 DB 컬럼의 차원이 다르면 적재 단계에서 알 수 없는 오류가 나므로 여기서 먼저 막는다."""
    bad = {len(v) for v in vectors} - {EMBEDDING_DIMENSION}
    if bad:
        raise ValueError(
            f"임베딩 차원 {sorted(bad)} 이 DB 컬럼 VECTOR({EMBEDDING_DIMENSION}) 과 다릅니다. "
            f"모델({model_name()})을 확인하세요."
        )
