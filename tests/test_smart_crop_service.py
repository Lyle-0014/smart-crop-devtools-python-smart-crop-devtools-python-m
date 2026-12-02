from src.smart_crop_service import build_variants, run_from_environment


class StubClient:
    def __init__(self):
        self.calls = []

    def ensure_bucket(self, name):
        self.calls.append(("bucket", name))

    def smart_crop(self, image, aspect):
        self.calls.append(("crop", image, aspect))
        return {"ok": True, "data": {"image": f"cropped:{aspect}"}}

    def presign_get(self, bucket, key):
        self.calls.append(("presign", bucket, key))
        return {"ok": True, "data": {"url": f"https://signed.test/{key}"}}


def test_variants_keep_aspect_decision_and_shared_object_key_family():
    client = StubClient()

    variants = build_variants(client, "encoded-image", "release-notes.png", ("16:9", "1:1"))

    assert [(item.aspect, item.object_key) for item in variants] == [
        ("16:9", "release-notes/16-9.png"),
        ("1:1", "release-notes/1-1.png"),
    ]
    assert client.calls[0] == ("bucket", "devtools-images")
    assert client.calls[1] == ("crop", "encoded-image", "16:9")
    assert client.calls[2] == ("presign", "devtools-images", "release-notes/16-9.png")


def test_local_image_is_passed_as_a_data_uri(monkeypatch, tmp_path):
    image_path = tmp_path / "source.png"
    image_path.write_bytes(b"image-bytes")
    captured = {}

    def fake_build_variants(client, image, source_name):
        captured["image"] = image
        captured["source_name"] = source_name
        return []

    monkeypatch.setenv("INFRAI_API_KEY", "test-key")
    monkeypatch.setattr("src.smart_crop_service.build_variants", fake_build_variants)

    assert run_from_environment(str(image_path), "source.png") == []
    assert captured == {
        "image": {"base64": "aW1hZ2UtYnl0ZXM="},
        "source_name": "source.png",
    }
