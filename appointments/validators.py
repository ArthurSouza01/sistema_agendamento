from datetime import datetime

from django.core.exceptions import ValidationError
from django.db.models import QuerySet
from django.utils import timezone

from appointments.models import Appointment
from procedures.models import Procedure
from professionals.models import Professional, WorkingHour
from rooms.models import Room


def validate_overlap(
    start_a: datetime,
    end_a: datetime,
    start_b: datetime,
    end_b: datetime,
) -> bool:
    """Check if two time intervals overlap.

    Two intervals overlap when:
        start_A < end_B AND end_A > start_B
    """
    return start_a < end_b and end_a > start_b


def validate_professional_available(
    professional: Professional,
    start_time: datetime,
    end_time: datetime,
    exclude_id: int | None = None,
) -> None:
    qs = Appointment.objects.filter(
        professional=professional,
        status=Appointment.Status.SCHEDULED,
        start_time__lt=end_time,
        end_time__gt=start_time,
    )
    if exclude_id:
        qs = qs.exclude(id=exclude_id)

    if qs.exists():
        appt = qs.first()
        raise ValidationError(
            f"Profissional '{professional.name}' já está ocupado "
            f"de {appt.start_time} até {appt.end_time}."
        )


def validate_room_available(
    room: Room,
    start_time: datetime,
    end_time: datetime,
    exclude_id: int | None = None,
) -> None:
    qs = Appointment.objects.filter(
        room=room,
        status=Appointment.Status.SCHEDULED,
        start_time__lt=end_time,
        end_time__gt=start_time,
    )
    if exclude_id:
        qs = qs.exclude(id=exclude_id)

    if qs.exists():
        appt = qs.first()
        raise ValidationError(
            f"Sala '{room.name}' já está ocupada "
            f"de {appt.start_time} até {appt.end_time}."
        )


def validate_room_supports_procedure(
    room: Room,
    procedure_id: int,
) -> None:
    if not room.procedures.filter(id=procedure_id).exists():
        raise ValidationError(
            f"A sala '{room.name}' não suporta o procedimento selecionado."
        )


def validate_professional_performs_procedure(
    professional: Professional,
    procedure: Procedure,
) -> None:
    if not professional.procedures.filter(id=procedure.pk).exists():
        raise ValidationError(
            f"O profissional '{professional.name}' não realiza o procedimento '{procedure.name}'."
        )


def validate_within_working_hours(
    professional: Professional,
    start_time: datetime,
    end_time: datetime,
) -> None:
    tz = timezone.get_current_timezone()
    start_local = start_time.astimezone(tz) if timezone.is_aware(start_time) else start_time
    end_local = end_time.astimezone(tz) if timezone.is_aware(end_time) else end_time

    day_of_week = start_local.weekday()

    working_hours: QuerySet[WorkingHour] = professional.working_hours.filter(
        day_of_week=day_of_week,
    )

    if not working_hours.exists():
        raise ValidationError(
            f"O profissional '{professional.name}' não trabalha neste dia "
            f"({start_local.strftime('%A')})."
        )

    for wh in working_hours:
        appt_start = start_local.time()
        appt_end = end_local.time()
        if wh.start_time <= appt_start and appt_end <= wh.end_time:
            return

    raise ValidationError(
        f"O horário {start_local.time()}-{end_local.time()} está fora do "
        f"expediente do profissional '{professional.name}'."
    )


def validate_chain(
    items: list[dict],
) -> None:
    today = timezone.localdate()
    for i, item in enumerate(items):
        professional = item["professional"]
        procedure = item["procedure"]
        room = item["room"]
        start_time = item["start_time"]
        end_time = item["end_time"]

        if start_time < timezone.make_aware(datetime.combine(today, datetime.min.time())):
            raise ValidationError(
                f"Item {i + 1}: horário de início não pode ser no passado."
            )

        validate_professional_performs_procedure(professional, procedure)

        validate_within_working_hours(professional, start_time, end_time)

        validate_room_supports_procedure(room, procedure.pk)

        validate_professional_available(professional, start_time, end_time)

        validate_room_available(room, start_time, end_time)

        # Check no conflict with other items in the same chain
        for j, other in enumerate(items):
            if i == j:
                continue
            if other["professional"].pk == professional.pk:
                if validate_overlap(start_time, end_time, other["start_time"], other["end_time"]):
                    raise ValidationError(
                        f"Item {i + 1} e item {j + 1}: conflito de horário "
                        f"para o profissional '{professional.name}'."
                    )
            if other["room"].pk == room.pk:
                if validate_overlap(start_time, end_time, other["start_time"], other["end_time"]):
                    raise ValidationError(
                        f"Item {i + 1} e item {j + 1}: conflito de horário "
                        f"para a sala '{room.name}'."
                    )
