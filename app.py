"""FastAPI application for the locked shrimp disease classifier."""

from __future__ import annotations

import os
from pathlib import Path
from threading import Lock

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from shrimp_inference import MIME_TO_FORMAT, ModelBundle, default_metadata_path


DEFAULT_MAX_UPLOAD_BYTES = 10 * 1024 * 1024
ALLOWED_SUFFIXES = {".jpg", ".jpeg", ".png"}


def create_app(
    *,
    bundle: ModelBundle | None = None,
    metadata_path: str | Path | None = None,
    max_upload_bytes: int | None = None,
) -> FastAPI:
    application = FastAPI(title="Shrimp Disease Classifier", version="1.0.0")
    cors_origins = [
        origin.strip()
        for origin in os.getenv("SHRIMP_CORS_ORIGINS", "").split(",")
        if origin.strip()
    ]
    if cors_origins:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=cors_origins,
            allow_methods=["GET", "POST"],
            allow_headers=["*"],
        )
    configured_path = Path(metadata_path) if metadata_path else default_metadata_path()
    upload_limit = (
        int(os.getenv("SHRIMP_MAX_UPLOAD_BYTES", str(DEFAULT_MAX_UPLOAD_BYTES)))
        if max_upload_bytes is None
        else max_upload_bytes
    )
    if upload_limit <= 0:
        raise ValueError("max_upload_bytes must be positive")
    state = {"bundle": bundle}
    load_lock = Lock()

    def get_bundle() -> ModelBundle:
        if state["bundle"] is None:
            with load_lock:
                if state["bundle"] is None:
                    state["bundle"] = ModelBundle.load(configured_path)
        return state["bundle"]

    @application.get("/health")
    def health():
        try:
            loaded = get_bundle()
        except Exception as exc:
            raise HTTPException(status_code=503, detail="Model is not ready") from exc
        return {
            "status": "ok",
            "model_version": loaded.metadata["model_version"],
            "classes": loaded.metadata["classes"]["names"],
        }

    @application.post("/predict")
    async def predict(file: UploadFile = File(...)):
        media_type = (file.content_type or "").casefold()
        if media_type not in MIME_TO_FORMAT:
            raise HTTPException(status_code=415, detail="Only JPG, JPEG and PNG are supported")
        suffix = Path(file.filename or "").suffix.casefold()
        if suffix and suffix not in ALLOWED_SUFFIXES:
            raise HTTPException(status_code=415, detail="Unsupported filename extension")

        chunks = []
        total = 0
        while True:
            chunk = await file.read(min(64 * 1024, upload_limit + 1 - total))
            if not chunk:
                break
            total += len(chunk)
            if total > upload_limit:
                raise HTTPException(status_code=413, detail="Image exceeds upload size limit")
            chunks.append(chunk)
        payload = b"".join(chunks)
        try:
            loaded = get_bundle()
        except Exception as exc:
            raise HTTPException(status_code=503, detail="Model is not ready") from exc
        try:
            return loaded.predict_bytes(payload, expected_media_type=media_type)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail="Prediction failed") from exc

    return application


app = create_app()

