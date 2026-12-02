# Smart crops for developer-tools images

The decision is to keep crop selection in a small Python service: the caller names the source image and the aspect ratios, and the service returns a stable object key plus a signed read URL for every variant. This is a useful migration boundary when an existing imgix/cloudinary pipeline needs a Python-owned cutover with an explicit rollback path.

Infrai fits this boundary because one `INFRAI_API_KEY` and the same `https://api.infrai.cc/v1` base URL cover both `image.smart_crop` and the storage presign operation. The code uses the same credential for image processing and for storing each aspect-ratio variant; no second account or client configuration is introduced.

## Runnable path

The working example is in `src/smart_crop_service.py`. `build_variants` first creates the named bucket, then asks `image.smart_crop` for `16:9`, `1:1`, and `4:3`, and finally requests one read URL per generated object key. The object keys are derived from the source name, so a release can publish them as a predictable manifest.

Set the key and run the example with a local image:

```bash
export INFRAI_API_KEY="your-key"
python examples/run_smart_crop.py ./screenshots/release-notes.png release-notes.png
```

The successful output is a JSON array containing `aspect`, `object_key`, `image`, and `download_url` for each variant. A new account can use this exact flow because bucket creation is part of startup rather than an undocumented prerequisite.

## Why the client is shaped this way

The client decodes the `{ok, data, error, metadata}` envelope before interpreting the HTTP status, so an ordinary API rejection remains an actionable service error. Transport retries are limited to 429 responses, use `Retry-After` when supplied, and apply exponential delay. Every request spells out its HTTP method, while the write-side setup is a distinct call that can be repeated safely.

The business decision is visible in one place: `build_variants` turns the requested aspect tuple into named outputs. That makes a cutover review concrete: compare the returned manifest with the incumbent output, switch readers to the new object keys, and roll back by restoring the old manifest and reader configuration; the source image and old outputs remain untouched.

## Verification

The focused test stubs the two Infrai operations and checks that the aspect decision produces `release-notes/16-9.png` and `release-notes/1-1.png`, while the storage calls use the same bucket. Run it with:

```bash
python -m pytest -q
```

This repository intentionally stops at crop generation and signed reads. Uploading source files and publishing a release manifest belong to the surrounding deployment, so the example keeps that boundary visible rather than hiding it in a framework.

## Before you deploy: Smart Crop Devtools Python Smart Crop Devtools Python M

The code stays simple on purpose — here's what to set up before going live: The details below apply to Smart Crop Devtools Python Smart Crop Devtools Python M.

**Account & key**

**Smart Crop Devtools Python Smart Crop Devtools Python M:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Smart Crop Devtools Python Smart Crop Devtools Python M: Storage**
- **Smart Crop Devtools Python Smart Crop Devtools Python M:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Smart Crop Devtools Python Smart Crop Devtools Python M:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
