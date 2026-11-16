import base64
import hashlib
import json
import os
import time
import uuid
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.status = status


class InfraiClient:
    def __init__(self, base_url: str = "https://api.infrai.cc/v1"):
        self.base_url = base_url.rstrip("/")
        self.api_key = os.environ["INFRAI_API_KEY"]

    def request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = json.dumps(body).encode() if body is not None else None
        for attempt in range(4):
            request = Request(
                self.base_url + path,
                data=payload,
                method=method,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
            )
            try:
                with urlopen(request, timeout=30) as response:
                    status = response.status
                    raw = response.read()
            except HTTPError as error:
                status = error.code
                raw = error.read()
            except URLError as error:
                if attempt == 3:
                    raise RuntimeError(f"transport error: {error.reason}") from error
                time.sleep(2**attempt)
                continue

            envelope = json.loads(raw)
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                code = error.get("code", "INFRAI_ERROR")
                if status == 429 and attempt < 3:
                    time.sleep(2**attempt)
                    continue
                raise InfraiError(code, error, status)
            return envelope
        raise RuntimeError("request retry budget exhausted")

    def upload(self, image_bytes: bytes, filename: str) -> dict[str, Any]:
        idempotency_key = hashlib.sha256(image_bytes + filename.encode()).hexdigest()
        return self.request(
            "POST",
            "/image/upload",
            {
                "file": base64.b64encode(image_bytes).decode("ascii"),
                "filename": filename,
                "idempotency_key": idempotency_key,
            },
        )

    def metadata(self, image: str) -> dict[str, Any]:
        return self.request("POST", "/image/metadata", {"image": image})

    def ensure_bucket(self, name: str) -> dict[str, Any]:
        return self.request(
            "POST",
            "/storage/bucket/create",
            {"name": name, "idempotency_key": f"bucket-create:{name}"},
        )

    def list_objects(self, bucket: str) -> list[dict[str, Any]]:
        return self.request("GET", f"/storage/object/list/{bucket}").get("data", {}).get("items", [])


@dataclass(frozen=True)
class AppointmentRequest:
    patient_id: str
    appointment_id: str
    image_id: str
    appointment_status: str


def notification_for(request: AppointmentRequest) -> str:
    """Return the patient-safe operational message for an appointment state."""
    if request.appointment_status == "confirmed":
        return f"Appointment {request.appointment_id} is confirmed."
    if request.appointment_status == "cancelled":
        return f"Appointment {request.appointment_id} needs rescheduling."
    return f"Appointment {request.appointment_id} is under review."


def index_media(client: InfraiClient, image_bytes: bytes, filename: str, bucket: str) -> dict[str, Any]:
    client.ensure_bucket(bucket)
    uploaded = client.upload(image_bytes, filename)
    image_id = uploaded["data"]["id"]
    metadata = client.metadata(image_id)["data"]
    return {
        "image_id": image_id,
        "filename": filename,
        "width": metadata.get("width"),
        "height": metadata.get("height"),
        "format": metadata.get("format"),
        "objects": client.list_objects(bucket),
        "request_id": str(uuid.uuid4()),
    }
