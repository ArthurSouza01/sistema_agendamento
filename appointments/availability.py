from datetime import date, datetime, timedelta

from django.utils import timezone

from appointments.models import Appointment
from appointments.validators import validate_overlap
from professionals.models import Professional


def get_available_slots(
    professional: Professional,
    target_date: date,
    duration_minutes: int = 0,
    exclude_ranges: list[tuple[datetime, datetime]] | None = None,
) -> list[tuple[datetime, datetime]]:
    tz = timezone.get_current_timezone()
    day_of_week = target_date.weekday()
    working_hours = professional.working_hours.filter(day_of_week=day_of_week)

    if not working_hours.exists():
        return []

    existing = Appointment.objects.filter(
        professional=professional,
        status=Appointment.Status.SCHEDULED,
        start_time__date=target_date,
    ).order_by("start_time")

    results: list[tuple[datetime, datetime]] = []

    for wh in working_hours:
        slot_start = datetime.combine(target_date, wh.start_time, tzinfo=tz)
        slot_end = datetime.combine(target_date, wh.end_time, tzinfo=tz)

        cursor = slot_start
        while cursor + timedelta(minutes=15) <= slot_end:
            cand_start = cursor
            cand_end = cursor + timedelta(minutes=15)

            # If a minimum duration is required, extend the candidate end
            required_end = cand_start + timedelta(minutes=duration_minutes) if duration_minutes > 0 else cand_end

            if required_end > slot_end:
                break

            # Check overlap with existing appointments
            overlaps = False
            for appt in existing:
                if validate_overlap(cand_start, required_end, appt.start_time, appt.end_time):
                    overlaps = True
                    break

            if not overlaps:
                for ex_start, ex_end in (exclude_ranges or []):
                    if validate_overlap(cand_start, required_end, ex_start, ex_end):
                        overlaps = True
                        break

            if not overlaps:
                results.append((cand_start, required_end))

            cursor += timedelta(minutes=15)

    return results
