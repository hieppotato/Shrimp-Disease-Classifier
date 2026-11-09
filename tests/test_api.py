import io
import json
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("PIL")
from fastapi.testclient import TestClient
from PIL import Image, UnidentifiedImageError

from app import create_app
from shrimp_inference import ModelBundle, default_metadata_path


class FakeBundle:
    """Dependency-injected API double; the locked-model integration test stays below."""

    def __init__(self, metadata):
        self.metadata = metadata

    def predict_bytes(self, payload, *, expected_media_type=None):
        try:
            with Image.open(io.BytesIO(payload)) as image:
                image.verify()
        except (UnidentifiedImageError, OSError) as exc:
            raise ValueError("Invalid or corrupt image file") from exc
        names = self.metadata["classes"]["names"]
        values = [0.1, 0.2, 0.6, 0.1]
        return {
            "predicted_class": names[2],
            "confidence": values[2],
            "probabilities": dict(zip(names, values)),
            "low_confidence": False,
            "model_version": self.metadata["model_version"],
            "image": {"format": "JPEG", "original_width": 32, "original_height": 24},
        }


@pytest.fixture()
def jpeg_bytes():
    buffer = io.BytesIO()
    Image.new("RGB", (32, 24), color=(70, 120, 180)).save(buffer, format="JPEG")
    return buffer.getvalue()


@pytest.fixture()
def fake_bundle(tmp_path):
    names = ["class_zero", "class_one", "class_two", "class_three"]
    metadata = {
        "model_version": "test-1.0.0",
        "input": {"height": 16, "width": 16, "channels": 3},
        "classes": {"names": names, "index_by_name": {name: i for i, name in enumerate(names)}},
        "decision_policy": {"abstain_below": 0.60},
    }
    return FakeBundle(metadata)


def test_health(fake_bundle):
    client = TestClient(create_app(bundle=fake_bundle, max_upload_bytes=1024 * 1024))
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["classes"] == fake_bundle.metadata["classes"]["names"]


def test_api_matches_shared_notebook_inference(fake_bundle, jpeg_bytes):
    """The notebook smoke path and API call use the exact same fixture and bundle."""
    expected = fake_bundle.predict_bytes(jpeg_bytes, expected_media_type="image/jpeg")
    client = TestClient(create_app(bundle=fake_bundle, max_upload_bytes=1024 * 1024))
    response = client.post(
        "/predict", files={"file": ("fixture.jpg", jpeg_bytes, "image/jpeg")}
    )
    assert response.status_code == 200
    actual = response.json()
    assert actual["predicted_class"] == expected["predicted_class"]
    assert actual["confidence"] == pytest.approx(expected["confidence"], abs=1e-7)
    assert actual["probabilities"] == pytest.approx(expected["probabilities"], abs=1e-7)
    assert actual["low_confidence"] == expected["low_confidence"]


def test_corrupt_file_is_rejected(fake_bundle):
    client = TestClient(create_app(bundle=fake_bundle, max_upload_bytes=1024))
    response = client.post(
        "/predict", files={"file": ("broken.jpg", b"not-an-image", "image/jpeg")}
    )
    assert response.status_code == 400


def test_oversized_file_is_rejected_before_decode(fake_bundle):
    client = TestClient(create_app(bundle=fake_bundle, max_upload_bytes=16))
    response = client.post(
        "/predict", files={"file": ("large.png", b"x" * 17, "image/png")}
    )
    assert response.status_code == 413


def test_locked_model_api_matches_direct_inference():
    """Integration proof; available after the stage-2/3 notebook has exported artifacts."""
    metadata_path = default_metadata_path()
    if not metadata_path.is_file():
        pytest.skip("Run shrimp_disease_classifier.ipynb to export the locked model")
    manifest_path = Path(__file__).resolve().parents[1] / "artifacts" / "data" / "manifest_test.csv"
    rows = manifest_path.read_text(encoding="utf-8").splitlines()
    if len(rows) < 2:
        pytest.skip("No locked test fixture is available")
    import csv
    record = next(csv.DictReader(rows))
    image_path = Path(__file__).resolve().parents[1] / record["path"]
    payload = image_path.read_bytes()
    media_type = "image/png" if image_path.suffix.casefold() == ".png" else "image/jpeg"
    bundle = ModelBundle.load(metadata_path)
    expected = bundle.predict_bytes(payload, expected_media_type=media_type)
    client = TestClient(create_app(bundle=bundle))
    response = client.post(
        "/predict", files={"file": (image_path.name, payload, media_type)}
    )
    assert response.status_code == 200
    actual = response.json()
    assert actual["predicted_class"] == expected["predicted_class"]
    assert actual["probabilities"] == pytest.approx(expected["probabilities"], abs=1e-6)

