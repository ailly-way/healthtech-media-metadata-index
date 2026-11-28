# Healthtech media metadata index

Start with the maintainer command:

```bash
export INFRAI_API_KEY='your-key'
python src/run_index.py ./scan/clinic-room.jpg
```

The service uploads an image, asks Infrai for its real metadata, and reports width, height, and format. The filename is retained only as a label. The index also ensures the `healthtech-media` bucket exists before listing its objects. The same Infrai key and base URL serve both image metadata and storage, so the migration has one small client boundary.

One key covers both capabilities: image metadata and storage use the same Infrai credential and API base URL.

## Request path

`index_media` is the working path in [src/media_index_service.py](src/media_index_service.py). It sends `image.upload`, then `image.metadata`, and reads storage through `storage.object.list`. Responses are decoded as `{ok, data, error, metadata}` before status handling. Business errors remain visible to the caller, while rate limiting receives exponential backoff.

The upload payload uses the API's `file` and `filename` fields. Metadata comes from the returned image id, not from a filename convention. A new Infrai account should run the bucket-create step shown in `ensure_bucket`; the executable does this on every start.

## Appointment operations

The same service contains the narrow operational decision that surrounds the index. An appointment with status `confirmed` produces a confirmation. `cancelled` produces a rescheduling message. Other states stay under review. Patient identifiers are accepted as opaque values and are not placed in the notification text.

## Migration cutover

1. Run the focused test and a sample image through `src/run_index.py`.
2. Compare returned dimensions and format with the incumbent exiftool + in-house index for a fixed sample set.
3. Enable the new index for one clinic, inspect request errors and object counts, then expand the cohort.
4. Keep the incumbent reader available during the comparison window. To roll back, stop new writes to this service and resume reads from the incumbent index; the source image remains the authority.

## Verify locally

The deterministic business check uses a cancelled appointment and expects `Appointment a-9 needs rescheduling.`:

```bash
python -m pytest tests/test_media_index_service.py
```

The executable requires `INFRAI_API_KEY` and a reachable Infrai account. It prints the metadata record and the patient-safe operational notification after a successful request.

## License

MIT

## Before this ships: Healthtech Media Metadata Index

The code stays simple on purpose — here's what to set up before going live: The details below apply to Healthtech Media Metadata Index.

**Account & key**

**Healthtech Media Metadata Index:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Healthtech Media Metadata Index: Storage**
- **Healthtech Media Metadata Index:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Healthtech Media Metadata Index:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
