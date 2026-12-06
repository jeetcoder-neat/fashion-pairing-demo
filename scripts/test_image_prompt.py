"""Generate one outfit preview from the repo prompt for local inspection."""

import argparse
import base64
import logging
import os
import sys
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
load_dotenv(ROOT / ".env")

from google import genai  # noqa: E402

from fashion_pairing_api.domain.wardrobe.models import Garment  # noqa: E402
from fashion_pairing_api.domain.wardrobe.types import GarmentType  # noqa: E402
from fashion_pairing_api.image_generation import OutfitImageGenerator  # noqa: E402
from fashion_pairing_api.settings import GEMINI_TIMEOUT_SECONDS  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shirt-color", default="bright orange")
    parser.add_argument("--shirt-pattern", default="solid")
    parser.add_argument("--shirt-formality", default="casual")
    parser.add_argument("--pants-color", default="cream")
    parser.add_argument("--pants-pattern", default="solid")
    parser.add_argument("--pants-formality", default="casual")
    parser.add_argument("--mannequin", choices=("female", "male"), default="female")
    parser.add_argument(
        "--output", type=Path, default=ROOT / "generated" / "outfit-preview.jpg"
    )
    return parser.parse_args()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    args = parse_args()
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise SystemExit("GEMINI_API_KEY is missing. Add it to the repo-root .env file.")

    shirt = Garment(
        "prompt-test-shirt", GarmentType.SHIRT, args.shirt_color,
        args.shirt_pattern, args.shirt_formality,
    )
    pants = Garment(
        "prompt-test-pants", GarmentType.PANTS, args.pants_color,
        args.pants_pattern, args.pants_formality,
    )
    client = genai.Client(api_key=api_key)
    try:
        image_data = OutfitImageGenerator(client).generate(
            shirt,
            pants,
            args.mannequin,
            timeout_seconds=GEMINI_TIMEOUT_SECONDS,
            request_id=str(uuid4()),
        )
    finally:
        client.close()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(base64.b64decode(image_data))
    print(f"Saved generated outfit image to {args.output}")


if __name__ == "__main__":
    main()
