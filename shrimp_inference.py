"""Shared, metadata-driven inference for the notebook and FastAPI service."""

from __future__ import annotations

import io
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError


ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG"}
MIME_TO_FORMAT = {"image/jpeg": "JPEG", "image/jpg": "JPEG", "image/png": "PNG"}


def _validate_metadata(metadata: dict[str, Any]) -> None:
    names = metadata.get("classes", {}).get("names")
    index_by_name = metadata.get("classes", {}).get("index_by_name")
    if not isinstance(names, list) or not names:
        raise ValueError("Metadata classes.names must be a non-empty list")
    if index_by_name != {name: index for index, name in enumerate(names)}:
        raise ValueError("Metadata class names and indices are inconsistent")
    input_config = metadata.get("input", {})
    if not all(int(input_config.get(key, 0)) > 0 for key in ("height", "width", "channels")):
        raise ValueError("Metadata input shape is invalid")
    if input_config["channels"] != 3:
        raise ValueError("Only three-channel RGB model inputs are supported")
    threshold = metadata.get("decision_policy", {}).get("abstain_below")
    if threshold is None or not 0.0 <= float(threshold) <= 1.0:
        raise ValueError("Metadata decision threshold must be within [0, 1]")


def _resolve_model_path(metadata_path: Path, artifact_path: str) -> Path:
    candidate = Path(artifact_path)
    if candidate.is_absolute():
        raise ValueError("Model artifact path must be relative to model_metadata.json")
    resolved = (metadata_path.parent / candidate).resolve()
    model_dir = metadata_path.parent.resolve()
    if resolved.parent != model_dir:
        raise ValueError("Model artifact must stay inside the metadata directory")
    return resolved


def load_metadata(metadata_path: str | Path) -> dict[str, Any]:
    path = Path(metadata_path).resolve()
    with path.open(encoding="utf-8") as handle:
        metadata = json.load(handle)
    _validate_metadata(metadata)
    return metadata


def preprocess_image_bytes(
    payload: bytes,
    metadata: dict[str, Any],
    *,
    expected_media_type: str | None = None,
) -> tuple[np.ndarray, dict[str, Any]]:
    """Decode, validate, EXIF-transpose, convert to RGB, then TF-resize.

    TensorFlow performs the resize so notebook and API use the same bilinear
    antialias implementation. EfficientNet's rescaling is embedded in the model,
    therefore this function deliberately returns float32 pixels in [0, 255].
    """

    if not payload:
        raise ValueError("Image file is empty")
    try:
        with Image.open(io.BytesIO(payload)) as probe:
            image_format = (probe.format or "").upper()
            original_size = probe.size
            probe.verify()
        if image_format not in ALLOWED_IMAGE_FORMATS:
            raise ValueError("Only JPG, JPEG and PNG image content is accepted")
        if expected_media_type:
            claimed_format = MIME_TO_FORMAT.get(expected_media_type.casefold())
            if claimed_format is None or claimed_format != image_format:
                raise ValueError("Declared media type does not match image content")
        with Image.open(io.BytesIO(payload)) as decoded:
            decoded = ImageOps.exif_transpose(decoded).convert("RGB")
            image = np.asarray(decoded, dtype=np.float32)
    except (UnidentifiedImageError, OSError, SyntaxError) as exc:
        raise ValueError("Invalid or corrupt image file") from exc

    import tensorflow as tf

    input_config = metadata["input"]
    target_size = (int(input_config["height"]), int(input_config["width"]))
    resized = tf.image.resize(image, target_size, method="bilinear", antialias=True).numpy()
    resized = np.clip(np.asarray(resized, dtype=np.float32), 0.0, 255.0)
    if resized.shape != (*target_size, 3) or not np.isfinite(resized).all():
        raise ValueError("Image preprocessing produced an invalid tensor")
    return resized[None, ...], {
        "format": image_format,
        "original_width": int(original_size[0]),
        "original_height": int(original_size[1]),
    }


def _keras_custom_objects():
    import tensorflow as tf

    @tf.keras.utils.register_keras_serializable(package="Shrimp")
    class GrayscaleToRGB(tf.keras.layers.Layer):
        def call(self, inputs):
            return tf.image.grayscale_to_rgb(tf.image.rgb_to_grayscale(inputs))

    return {
        "GrayscaleToRGB": GrayscaleToRGB,
        "Shrimp>GrayscaleToRGB": GrayscaleToRGB,
    }


@dataclass
class ModelBundle:
    model: Any
    metadata: dict[str, Any]
    metadata_path: Path

    @classmethod
    def load(cls, metadata_path: str | Path) -> "ModelBundle":
        import tensorflow as tf

        path = Path(metadata_path).resolve()
        metadata = load_metadata(path)
        model_path = _resolve_model_path(path, metadata["artifact"]["path"])
        if not model_path.is_file():
            raise FileNotFoundError(f"Model artifact not found: {model_path}")
        model = tf.keras.models.load_model(
            model_path, compile=False, custom_objects=_keras_custom_objects()
        )
        return cls(model=model, metadata=metadata, metadata_path=path)

    def predict_bytes(
        self, payload: bytes, *, expected_media_type: str | None = None
    ) -> dict[str, Any]:
        batch, image_info = preprocess_image_bytes(
            payload, self.metadata, expected_media_type=expected_media_type
        )
        raw = self.model(batch, training=False)
        probabilities = np.asarray(raw.numpy() if hasattr(raw, "numpy") else raw, dtype=np.float64)[0]
        names = self.metadata["classes"]["names"]
        if probabilities.shape != (len(names),) or not np.isfinite(probabilities).all():
            raise RuntimeError("Model returned an invalid probability vector")
        predicted_index = int(np.argmax(probabilities))
        confidence = float(probabilities[predicted_index])
        threshold = float(self.metadata["decision_policy"]["abstain_below"])
        return {
            "predicted_class": names[predicted_index],
            "confidence": confidence,
            "probabilities": {
                name: float(probabilities[index]) for index, name in enumerate(names)
            },
            "low_confidence": confidence < threshold,
            "model_version": self.metadata["model_version"],
            "image": image_info,
        }


def default_metadata_path() -> Path:
    return Path(__file__).resolve().parent / "artifacts" / "model" / "model_metadata.json"

