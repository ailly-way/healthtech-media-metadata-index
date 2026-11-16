import json
import sys

from media_index_service import AppointmentRequest, InfraiClient, index_media, notification_for


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: python src/run_index.py image-file")
        return 2
    filename = sys.argv[1]
    with open(filename, "rb") as source:
        result = index_media(InfraiClient(), source.read(), filename, "healthtech-media")
    appointment = AppointmentRequest("patient-opaque-id", "appointment-001", result["image_id"], "confirmed")
    print(json.dumps({"media": result, "notification": notification_for(appointment)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
