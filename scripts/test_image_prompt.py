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

from fashion_pairing_api.domain.wardrobe.models import Garment  # noqa: E402
from fashion_pairing_api.domain.wardrobe.types import GarmentType  # noqa: E402
from fashion_pairing_api.image_generation import CloudflareOutfitImageGenerator  # noqa: E402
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
        "--output", type=Path, default=ROOT / "generated" / "outfit-preview.png"
    )
    return parser.parse_args()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    args = parse_args()
    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID")
    api_token = os.getenv("CLOUDFLARE_API_TOKEN")
    if not account_id or not api_token:
        raise SystemExit(
            "Set CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN in the repo-root .env file."
        )

    shirt = Garment(
        "prompt-test-shirt", GarmentType.SHIRT, args.shirt_color,
        args.shirt_pattern, args.shirt_formality,
    )
    pants = Garment(
        "prompt-test-pants", GarmentType.PANTS, args.pants_color,
        args.pants_pattern, args.pants_formality,
    )
    image = CloudflareOutfitImageGenerator(
        account_id,
        api_token,
        os.getenv("CLOUDFLARE_IMAGE_MODEL", "@cf/black-forest-labs/flux-2-klein-4b"),
    ).generate(
        shirt,
        pants,
        args.mannequin,
        timeout_seconds=GEMINI_TIMEOUT_SECONDS,
        request_id=str(uuid4()),
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(base64.b64decode(image.data))
    print(f"Saved {image.mime_type} outfit image to {args.output}")


if __name__ == "__main__":
    main()
