"""Load an exported model in a fresh process and predict one image."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from shrimp_inference import ModelBundle


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--metadata", required=True, type=Path)
    parser.add_argument("--image", required=True, type=Path)
    parser.add_argument("--media-type", required=True, choices=("image/jpeg", "image/png"))
    args = parser.parse_args()
    bundle = ModelBundle.load(args.metadata)
    result = bundle.predict_bytes(
        args.image.read_bytes(), expected_media_type=args.media_type
    )
    assert len(result["probabilities"]) == len(bundle.metadata["classes"]["names"])
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
