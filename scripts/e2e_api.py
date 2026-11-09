"""Exercise the live API with one locked original per class plus an OOD image."""

from __future__ import annotations

import argparse
import csv
import json
import os
import struct
import time
import urllib.error
import urllib.request
import uuid
import zlib
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def synthetic_ood_png(width: int = 96, height: int = 96) -> bytes:
    """Create a checkerboard PNG using only the standard library."""

    rows = []
    for y in range(height):
        row = bytearray([0])
        for x in range(width):
            block = ((x // 12) + (y // 12)) % 2
            row.extend((245, 190, 35) if block else (25, 55, 160))
        rows.append(bytes(row))
    raw = b"".join(rows)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, level=9))
        + chunk(b"IEND", b"")
    )


def choose_samples(manifest_path: Path) -> list[dict[str, str]]:
    with manifest_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    by_index: dict[int, dict[str, str]] = {}
    for row in rows:
        if row.get("source") == "original":
            by_index.setdefault(int(row["class_index"]), row)
    ordered = [by_index[index] for index in sorted(by_index)]
    if len(ordered) != 4:
        raise RuntimeError(f"Expected four classes in locked test manifest, found {len(ordered)}")
    return ordered


def request_json(request: urllib.request.Request, timeout: float) -> tuple[dict, float]:
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8")
            elapsed = (time.perf_counter() - started) * 1000
            return json.loads(body), elapsed
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {body}") from exc


def predict(api_url: str, filename: str, media_type: str, payload: bytes, timeout: float):
    boundary = f"----shrimp-e2e-{uuid.uuid4().hex}"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        f"Content-Type: {media_type}\r\n\r\n"
    ).encode("utf-8") + payload + f"\r\n--{boundary}--\r\n".encode("utf-8")
    request = urllib.request.Request(
        f"{api_url.rstrip('/')}/predict",
        data=body,
        method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    return request_json(request, timeout)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--api-url", default=os.getenv("VITE_API_URL"))
    parser.add_argument("--timeout", type=float, default=60.0)
    parser.add_argument("--external-image", type=Path)
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "artifacts" / "e2e" / "e2e_results.json",
    )
    args = parser.parse_args()
    report = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "api_url_configured": bool(args.api_url),
        "status": "failed",
        "health": None,
        "samples": [],
        "errors": [],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)

    try:
        if not args.api_url:
            raise RuntimeError("Set VITE_API_URL or pass --api-url")
        samples = []
        for row in choose_samples(PROJECT_ROOT / "artifacts" / "data" / "manifest_test.csv"):
            image_path = PROJECT_ROOT / row["path"]
            media_type = "image/png" if image_path.suffix.casefold() == ".png" else "image/jpeg"
            samples.append((row["label"], image_path.name, media_type, image_path.read_bytes(), row["path"]))

        if args.external_image:
            external_path = args.external_image.resolve()
            media_type = "image/png" if external_path.suffix.casefold() == ".png" else "image/jpeg"
            samples.append((None, external_path.name, media_type, external_path.read_bytes(), str(external_path)))
        else:
            samples.append((None, "synthetic_ood_checkerboard.png", "image/png", synthetic_ood_png(), "generated:checkerboard"))

        health_started = time.perf_counter()
        try:
            health_request = urllib.request.Request(f"{args.api_url.rstrip('/')}/health")
            health, health_latency = request_json(health_request, args.timeout)
            report["health"] = {"response": health, "latency_ms": round(health_latency, 3), "error": None}
        except Exception as exc:
            report["health"] = {
                "response": None,
                "latency_ms": round((time.perf_counter() - health_started) * 1000, 3),
                "error": str(exc),
            }
            report["errors"].append({"stage": "health", "error": str(exc)})

        for expected_class, filename, media_type, payload, source in samples:
            sample_result = {"source": source, "expected_class": expected_class}
            sample_started = time.perf_counter()
            try:
                response, latency = predict(args.api_url, filename, media_type, payload, args.timeout)
                sample_result.update(
                    response=response,
                    latency_ms=round(latency, 3),
                    correct=(response.get("predicted_class") == expected_class) if expected_class else None,
                    error=None,
                )
            except Exception as exc:
                sample_result.update(
                    response=None,
                    latency_ms=round((time.perf_counter() - sample_started) * 1000, 3),
                    correct=None,
                    error=str(exc),
                )
                report["errors"].append({"source": source, "error": str(exc)})
            report["samples"].append(sample_result)

        report["status"] = "passed" if not report["errors"] and len(report["samples"]) == 5 else "failed"
    except Exception as exc:
        report["errors"].append({"stage": "setup_or_health", "error": str(exc)})
    finally:
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report, ensure_ascii=False, indent=2))
        print(f"Report: {args.output}")
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
