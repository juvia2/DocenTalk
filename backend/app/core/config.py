"""Application settings loaded from the repository root ``.env`` file."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from dotenv import dotenv_values
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url

PROJECT_ROOT = Path(__file__).resolve().parents[3]
LEGACY_ENV = dotenv_values(PROJECT_ROOT / ".env")


class Settings(BaseSettings):
    """Runtime settings for TiDB.

    ``TIDB_*`` names are preferred, while the existing generic names in the
    team ``.env`` remain supported for backwards compatibility.
    """

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
        validate_default=True,
    )

    tidb_database_url: str | None = Field(
        default=None,
        validation_alias="TIDB_DATABASE_URL",
    )
    tidb_host: str | None = Field(
        default=LEGACY_ENV.get("HOST"),
        validation_alias="TIDB_HOST",
    )
    tidb_port: int = Field(
        default=int(LEGACY_ENV.get("PORT") or 4000),
        validation_alias="TIDB_PORT",
    )
    tidb_username: str | None = Field(
        default=LEGACY_ENV.get("USERNAME"),
        validation_alias="TIDB_USERNAME",
    )
    tidb_password: SecretStr | None = Field(
        default=LEGACY_ENV.get("PASSWORD"),
        validation_alias="TIDB_PASSWORD",
    )
    tidb_database: str | None = Field(
        default=LEGACY_ENV.get("DATABASE"),
        validation_alias="TIDB_DATABASE",
    )
    tidb_ssl_verify_cert: bool = True
    tidb_ssl_verify_identity: bool = True

    # Comma-separated web origins allowed to call the API (e.g. the Vercel domain).
    # Local Flutter dev servers on localhost/127.0.0.1 are always allowed.
    cors_origins: str = ""
    # "dev": every request acts as one fixed development user (no login yet).
    # "firebase": verify the Firebase ID token and resolve its UID in TiDB.
    auth_mode: str = "dev"
    dev_user_uid: str = "dev-user"
    # Required when AUTH_MODE=firebase (your own Firebase project ID, set via FIREBASE_PROJECT_ID).
    firebase_project_id: str = ""
    # Railway can inject the JSON directly. Otherwise the Admin SDK uses ADC
    # (for example GOOGLE_APPLICATION_CREDENTIALS pointing to a mounted file).
    firebase_service_account_json: SecretStr | None = None
    google_application_credentials: str | None = None
    app_timezone: str = "Asia/Seoul"

    # 협업 전시 폴더(쉼표 구분, 상대 경로는 저장소 루트 기준). 비어 있으면 전시 기능이 꺼진다.
    exhibition_dirs: str = Field(default="", validation_alias="EXHIBITION_DIRS")
    # 전시장 위치 확인을 통과한 사람에게 주는 통행증의 서명 키. 없으면 통행증을 발급하지 않는다.
    exhibition_pass_secret: SecretStr | None = Field(default=None, validation_alias="EXHIBITION_PASS_SECRET")
    # 주최 측 검토자용 접속 코드. 있으면 전시장 밖에서도 이 코드로 통행증(12시간)을 받는다. 없으면 이 경로는 없는 것과 같다.
    exhibition_review_code: SecretStr | None = Field(default=None, validation_alias="EXHIBITION_REVIEW_CODE")

    # 답변 읽어주기: 문장 서명 키(없으면 서명·음성 합성이 꺼진다), 언어·성별별 목소리, 월 무료 글자 수 상한.
    tts_secret: SecretStr | None = Field(default=None, validation_alias="TTS_SECRET")
    # 2026-12-12 사용자가 고른 목소리. 빈 값으로 덮으면 그 언어·성별은 503
    tts_voice_ko_female: str = Field(default="ko-KR-Chirp3-HD-Despina", validation_alias="TTS_VOICE_KO_FEMALE")
    tts_voice_ko_male: str = Field(default="ko-KR-Chirp3-HD-Alnilam", validation_alias="TTS_VOICE_KO_MALE")
    tts_voice_en_female: str = Field(default="en-US-Chirp3-HD-Despina", validation_alias="TTS_VOICE_EN_FEMALE")
    tts_voice_en_male: str = Field(default="en-US-Chirp3-HD-Algenib", validation_alias="TTS_VOICE_EN_MALE")
    tts_free_chars_per_month: int = Field(default=1_000_000, validation_alias="TTS_FREE_CHARS_PER_MONTH")

    # 임베딩: 차원 수는 DB 컬럼(app.models.base.EMBEDDING_DIMENSION)이 기준이다.
    # 모델을 바꾸면 차원도 맞춰 Alembic 으로 컬럼을 바꾸고 청크·Chroma 를 전부 다시 만들어야 한다.
    # 임베딩은 Voyage AI(VOYAGE_API_KEY), 답변 생성은 Claude(ANTHROPIC_API_KEY)를 쓴다.
    voyage_api_key: SecretStr | None = Field(default=None, validation_alias="VOYAGE_API_KEY")
    anthropic_api_key: SecretStr | None = Field(default=None, validation_alias="ANTHROPIC_API_KEY")
    # 2026-12-11 평가에서 작은 모델(claude-haiku-5-5)이 출처 기관·대상을 바꿔 말해 올렸다.
    assistant_model: str = Field(default="claude-sonnet-5-5", validation_alias="ASSISTANT_MODEL")
    # 문장 대조 검사 모델. 빈 값이면 검사를 끈다(기본). 켤 때는 claude-sonnet-5-5.
    # 평가 표를 보고 승인하기 전에는 켜지 않는다 (docs/superpowers/specs/2026-12-12-docent-sentence-verification-design.md).
    verifier_model: str = Field(default="", validation_alias="VERIFIER_MODEL")
    # 모델 비교 평가용: LLM_PROVIDER=nvidia 이면 구조화 생성(답변·범위 판단·컬렉션)을 NVIDIA 무료 API로 보낸다.
    # 무료 키는 프로토타이핑·시험용이라 운영 기본값은 claude 다.
    llm_provider: Literal["claude", "nvidia"] = Field(default="claude", validation_alias="LLM_PROVIDER")
    nvidia_api_key: SecretStr | None = Field(default=None, validation_alias="NVIDIA_API_KEY")
    nvidia_model: str = Field(default="", validation_alias="NVIDIA_MODEL")
    nvidia_timeout: float = Field(default=120, validation_alias="NVIDIA_TIMEOUT")
    # 호출마다 모델·소요 초·토큰·상태를 한 줄 JSON으로 덧붙이는 파일. 빈 값이면 서버 로그에만 남긴다.
    nvidia_call_log: str = Field(default="", validation_alias="NVIDIA_CALL_LOG")
    mcp_allowed_hosts: str = "localhost,localhost:*,127.0.0.1,127.0.0.1:*"
    embedding_model: str = Field(default="voyage-4", validation_alias="EMBEDDING_MODEL")
    embedding_batch_size: int = Field(default=100, validation_alias="EMBEDDING_BATCH_SIZE")

    # Chroma: 검색용 사본 (원본은 TiDB). CHROMA_HOST 가 있으면 서버(HttpClient), 없으면 CHROMA_PATH 폴더(PersistentClient).
    # Railway 공개 도메인은 CHROMA_PORT=443, CHROMA_SSL=true. 같은 프로젝트 내부망은 <서비스>.railway.internal:8000.
    # Chroma Cloud: 세 값이 모두 있으면 CloudClient 로 붙고 CHROMA_HOST·CHROMA_PATH 는 무시한다.
    chroma_api_key: SecretStr | None = Field(default=None, validation_alias="CHROMA_API_KEY")
    chroma_tenant: str | None = Field(default=None, validation_alias="CHROMA_TENANT")
    chroma_database: str | None = Field(default=None, validation_alias="CHROMA_DATABASE")
    chroma_host: str | None = Field(default=None, validation_alias="CHROMA_HOST")
    chroma_port: int = Field(default=8000, validation_alias="CHROMA_PORT")
    chroma_ssl: bool = Field(default=False, validation_alias="CHROMA_SSL")
    chroma_path: str | None = Field(default=None, validation_alias="CHROMA_PATH")
    # 개발용·시연용 컬렉션 이름을 나눈다 (예: chunks_dev / chunks)
    chroma_chunks_collection: str = Field(default="chunks", validation_alias="CHROMA_CHUNKS_COLLECTION")
    chroma_artworks_collection: str = Field(default="artworks", validation_alias="CHROMA_ARTWORKS_COLLECTION")

    @property
    def cors_origin_list(self) -> list[str]:
        return [
            origin.strip() for origin in self.cors_origins.split(",") if origin.strip()
        ]

    @property
    def sqlalchemy_url(self) -> URL:
        """Return a safely encoded SQLAlchemy URL without exposing secrets."""

        if self.tidb_database_url:
            return make_url(self.tidb_database_url)

        values = {
            "host": self.tidb_host,
            "username": self.tidb_username,
            "password": self.tidb_password,
            "database": self.tidb_database,
        }
        missing = [name for name, value in values.items() if value is None]
        if missing:
            raise ValueError(
                "Missing TiDB settings: "
                + ", ".join(f"TIDB_{name.upper()}" for name in missing)
            )

        return URL.create(
            drivername="mysql+pymysql",
            username=self.tidb_username,
            password=self.tidb_password.get_secret_value()
            if self.tidb_password
            else None,
            host=self.tidb_host,
            port=self.tidb_port,
            database=self.tidb_database,
        )

    @property
    def tidb_connect_args(self) -> dict[str, bool]:
        """PyMySQL TLS verification options required by TiDB Cloud."""

        return {
            "ssl_verify_cert": self.tidb_ssl_verify_cert,
            "ssl_verify_identity": self.tidb_ssl_verify_identity,
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()
