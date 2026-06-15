from datetime import datetime

from django.db import transaction

from appointments.models import Appointment, AppointmentHistory
from appointments.notification_utils import create_notification
from appointments.validators import (
    validate_professional_available,
    validate_professional_performs_procedure,
    validate_room_available,
    validate_room_supports_procedure,
    validate_within_working_hours,
)
from customers.models import Customer
from professionals.models import Professional
from procedures.models import Procedure
from rooms.models import Room

from appointments.tasks import (
    delete_google_calendar_event,
    sync_appointment_to_google_calendar,
    update_google_calendar_event,
)


class SchedulingService:
    @staticmethod
    @transaction.atomic
    def create_appointment(
        customer: Customer,
        professional: Professional,
        procedure: Procedure,
        room: Room,
        start_time: datetime,
        end_time: datetime,
    ) -> Appointment:
        # Lock rows to prevent race conditions
        professional_locked = Professional.objects.select_for_update().get(pk=professional.pk)
        room_locked = Room.objects.select_for_update().get(pk=room.pk)

        # Validate
        validate_professional_performs_procedure(professional_locked, procedure)
        validate_within_working_hours(professional_locked, start_time, end_time)
        validate_room_supports_procedure(room_locked, procedure.pk)
        validate_professional_available(professional_locked, start_time, end_time)
        validate_room_available(room_locked, start_time, end_time)

        # Create
        appointment = Appointment.objects.create(
            customer=customer,
            professional=professional_locked,
            procedure=procedure,
            room=room_locked,
            start_time=start_time,
            end_time=end_time,
            status=Appointment.Status.SCHEDULED,
        )

        AppointmentHistory.objects.create(
            appointment=appointment,
            customer=customer,
            action=AppointmentHistory.Action.CREATED,
        )

        transaction.on_commit(
            lambda: sync_appointment_to_google_calendar.delay(appointment.id)
        )

        transaction.on_commit(
            lambda: create_notification(
                f"Agendamento #{appointment.id} criado — {customer.name} com {professional.name}.",
                link=f"/appointments/{appointment.id}/",
            )
        )

        return appointment

    @staticmethod
    @transaction.atomic
    def cancel_appointment(appointment_id: int, notes: str = "") -> Appointment:
        appointment = Appointment.objects.select_for_update().get(pk=appointment_id)
        appointment.status = Appointment.Status.CANCELED
        appointment.save(update_fields=["status"])

        AppointmentHistory.objects.create(
            appointment=appointment,
            customer=appointment.customer,
            action=AppointmentHistory.Action.CANCELED,
            notes=notes,
        )

        if appointment.google_event_id:
            transaction.on_commit(
                lambda pid=appointment.pk: delete_google_calendar_event.delay(pid)
            )

        transaction.on_commit(
            lambda: create_notification(
                f"Agendamento #{appointment.id} cancelado — {appointment.customer.name}.",
                link=f"/appointments/{appointment.id}/",
            )
        )

        return appointment

    @staticmethod
    @transaction.atomic
    def complete_appointment(appointment_id: int, notes: str = "") -> Appointment:
        appointment = Appointment.objects.select_for_update().get(pk=appointment_id)
        appointment.status = Appointment.Status.COMPLETED
        appointment.save(update_fields=["status"])

        AppointmentHistory.objects.create(
            appointment=appointment,
            customer=appointment.customer,
            action=AppointmentHistory.Action.COMPLETED,
            notes=notes,
        )

        if appointment.google_event_id:
            transaction.on_commit(
                lambda pid=appointment.pk: update_google_calendar_event.delay(pid)
            )

        transaction.on_commit(
            lambda: create_notification(
                f"Agendamento #{appointment.id} concluído — {appointment.customer.name}.",
                link=f"/appointments/{appointment.id}/",
            )
        )

        return appointment
