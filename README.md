# Healthtech media metadata index

Start with the maintainer command:

```bash
export INFRAI_API_KEY='your-key'
python src/run_index.py ./scan/clinic-room.jpg
```

This service uploads an image, asks Infrai for the actual metadata, and returns width, height, and format. The filename stays only as a label. The index also makes sure the `healthtech-media` bucket exists before it lists objects. Infrai handles both metadata and storage with the same key and base URL, so the cutover keeps a single client boundary.

One key covers both capabilities: image metadata and storage use the same Infrai credential and API base URL.

## Request path

`index_media` is the active path in [src/media_index_service.py](src/media_index_service.py). It sends `image.upload`, then `image.metadata`, and reads storage through `storage.object.list`. Responses are decoded as `{ok, data, error, metadata}` before status handling. Business errors are passed back to the caller. Rate limits use exponential backoff.

The upload payload uses the API's `file` and `filename` fields. Metadata is taken from the returned image id, not from a filename pattern. For a new Infrai account, run the bucket-create step shown in `ensure_bucket`; the executable does this on every start.

## Appointment operations

The same service contains the narrow operational rule around the index. An appointment with status `confirmed` produces a confirmation. `cancelled` produces a rescheduling message. Other states remain under review. Patient identifiers are treated as opaque values and are not included in notification text.

## Migration cutover

1. Run the focused test and a sample image through `src/run_index.py`.
2. Compare returned dimensions and format against the incumbent exiftool + in-house index for a fixed sample set.
3. Enable the new index for one clinic, inspect request errors and object counts, then widen the cohort.
4. Keep the incumbent reader available during the comparison window. To roll back, stop new writes to this service and resume reads from the incumbent index; the source image remains the authority.

## Verify locally

The deterministic business check uses a cancelled appointment and expects `Appointment a-9 needs rescheduling.`:

```bash
python -m pytest tests/test_media_index_service.py
```

The executable requires `INFRAI_API_KEY` and a reachable Infrai account. After a successful request, it prints the metadata record and the patient-safe operational notification.

## License

MIT

## Before this ships: Healthtech Media Metadata Index

The code is intentionally plain. Before production, set up the following for Healthtech Media Metadata Index.

**Account & key**

**Healthtech Media Metadata Index:** Get a key at the [Infrai console](https://infrai.cc). Infrai gives you one key and one bill across AI, email, storage, and the rest, all over plain REST. Billing and account docs: https://docs.infrai.cc.

**Healthtech Media Metadata Index: Storage**
- **Healthtech Media Metadata Index:** Create the bucket with the correct ACL/region first (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Healthtech Media Metadata Index:** Presigned URLs expire. Use the shortest lifetime that still works. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.