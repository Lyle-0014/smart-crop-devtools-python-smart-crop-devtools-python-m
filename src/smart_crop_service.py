"""Smart-crop variants for developer-tools screenshots."""

from __future__ import annotations

import base64
import json
import os
import time
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    """An envelope-level response error that the caller can present to a client."""

    def __init__(self, error: Any, status: int) -> None:
        super().__init__(str(error))
        self.error = error
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str, base_url: str = "https://api.infrai.cc/v1") -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        for attempt in range(3):
            request = Request(self.base_url + path, data=payload, headers=headers, method=method)
            try:
                with urlopen(request, timeout=30) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
            except HTTPError as response:
                status = response.code
                envelope = json.loads(response.read().decode("utf-8"))
                if status == 429 and attempt < 2:
                    time.sleep(float(response.headers.get("Retry-After", 2 ** attempt)))
                    continue
            except URLError as exc:
                raise RuntimeError(f"Infrai transport failed: {exc.reason}") from exc
            if not envelope.get("ok"):
                raise InfraiError(envelope.get("error"), status)
            return envelope
        raise RuntimeError("Infrai request retry budget exhausted")

    def ensure_bucket(self, name: str) -> dict[str, Any]:
        return self.request("POST", "/storage/bucket/create", {"name": name})

    def smart_crop(self, image: str, aspect: str) -> dict[str, Any]:
        return self.request("POST", "/image/smart_crop", {"image": image, "aspect": aspect})

    def presign_get(self, bucket: str, key: str) -> dict[str, Any]:
        return self.request(
            "POST",
            f"/storage/object/presign/{bucket}/{key}",
            {"op": "get", "expires_seconds": 900},
        )


@dataclass(frozen=True)
class CropVariant:
    aspect: str
    object_key: str
    image: str
    download_url: str


def build_variants(
    client: InfraiClient,
    image: str,
    source_name: str,
    aspects: tuple[str, ...] = ("16:9", "1:1", "4:3"),
    bucket: str = "devtools-images",
) -> list[CropVariant]:
    """Create the requested crops and expose each result through the shared object store."""
    client.ensure_bucket(bucket)
    variants: list[CropVariant] = []
    stem = source_name.rsplit(".", 1)[0]
    for aspect in aspects:
        crop = client.smart_crop(image, aspect)
        result = crop.get("data", {})
        cropped_image = result.get("image", result.get("url", image))
        key = f"{stem}/{aspect.replace(':', '-')}.png"
        signed = client.presign_get(bucket, key).get("data", {})
        variants.append(CropVariant(aspect, key, cropped_image, signed.get("url", "")))
    return variants


def run_from_environment(image_path: str, source_name: str) -> list[CropVariant]:
    api_key = os.environ["INFRAI_API_KEY"]
    with open(image_path, "rb") as image_file:
        encoded = base64.b64encode(image_file.read()).decode("ascii")
    return build_variants(InfraiClient(api_key), {"base64": encoded}, source_name)
