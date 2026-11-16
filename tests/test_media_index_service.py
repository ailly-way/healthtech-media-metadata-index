import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from media_index_service import AppointmentRequest, notification_for


def test_cancelled_appointment_uses_safe_rescheduling_message():
    request = AppointmentRequest("p-1", "a-9", "img-2", "cancelled")
    assert notification_for(request) == "Appointment a-9 needs rescheduling."
