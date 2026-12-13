"""목소리 후보를 같은 예문으로 합성해 mp3 로 저장한다 (듣고 서비스 목소리를 고르는 용도).

``backend/`` 에서 실행::

    uv run python -m scripts.tts_samples --out /tmp/voices ko-KR-Chirp3-HD-Aoede en-US-Chirp3-HD-Aoede

/api/tts 의 사용량 상한을 거치지 않으므로 합성한 총 글자 수를 출력한다(무료 한도 확인용).
"""

from __future__ import annotations

import argparse
from pathlib import Path

SAMPLES = {
    "ko": "빈센트 반 고흐의 《꽃 피는 아몬드나무》입니다. 1890년 생레미에서, 조카의 탄생을 축하하며 그린 작품입니다.",
    "en": "This is Vincent van Gogh's Almond Blossom. He painted it in 1890 in Saint-Rémy to celebrate the birth of his nephew.",
}


def sample_for(voice: str) -> str:
    return SAMPLES["ko" if voice.startswith("ko-") else "en"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="목소리 샘플 합성")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("voices", nargs="+")
    args = parser.parse_args(argv)

    from app.clients.tts_client import synthesize

    args.out.mkdir(parents=True, exist_ok=True)
    total = 0
    for voice in args.voices:
        text = sample_for(voice)
        (args.out / f"{voice}.mp3").write_bytes(synthesize(text, voice))
        total += len(text)
        print(f"{voice}: {len(text)}자")
    print(f"합성한 총 글자 수: {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
