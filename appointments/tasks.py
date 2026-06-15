from celery import shared_task
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.db.models import Q
from django.template.loader import render_to_string
from django.utils import timezone

from appointments.integrations.google_calendar import (
    GoogleCalendarClient,
    GoogleCalendarEvent,
)
from appointments.notification_utils import create_notification


@shared_task(autoretry_for=(ConnectionError, TimeoutError), max_retries=3)
def sync_appointment_to_google_calendar(appointment_id: int) -> str | None:
    from appointments.models import Appointment
    from googleapiclient.errors import HttpError

    try:
        appointment = Appointment.objects.select_related(
            "customer", "professional", "procedure", "room"
        ).get(pk=appointment_id)
    except Appointment.DoesNotExist:
        return None

    if appointment.google_event_id:
        return appointment.google_event_id

    calendar_id = appointment.professional.google_calendar_id
    if not calendar_id:
        return None

    client = GoogleCalendarClient()
    event = GoogleCalendarEvent(
        summary=f"{appointment.procedure} - {appointment.customer}",
        description=(
            f"Professional: {appointment.professional}\n"
            f"Room: {appointment.room}\n"
            f"Procedure: {appointment.procedure}"
        ),
        start_time=appointment.start_time,
        end_time=appointment.end_time,
    )

    try:
        event_id = client.create_event(calendar_id, event)
    except HttpError:
        create_notification(
            f"Falha ao sincronizar agendamento #{appointment_id} com Google Calendar.",
            link=f"/appointments/{appointment_id}/",
        )
        return None

    Appointment.objects.filter(pk=appointment_id).update(google_event_id=event_id)
    create_notification(
        f"Agendamento #{appointment_id} sincronizado com Google Calendar.",
        link=f"/appointments/{appointment_id}/",
    )
    return event_id


@shared_task(autoretry_for=(ConnectionError, TimeoutError), max_retries=3)
def update_google_calendar_event(appointment_id: int) -> None:
    from appointments.models import Appointment
    from googleapiclient.errors import HttpError

    try:
        appointment = Appointment.objects.select_related("professional").get(pk=appointment_id)
    except Appointment.DoesNotExist:
        return

    if not appointment.google_event_id:
        return

    calendar_id = appointment.professional.google_calendar_id
    if not calendar_id:
        return

    client = GoogleCalendarClient()
    event = GoogleCalendarEvent(
        summary=f"{appointment.procedure} - {appointment.customer}",
        description=(
            f"Professional: {appointment.professional}\n"
            f"Room: {appointment.room}\n"
            f"Procedure: {appointment.procedure}"
        ),
        start_time=appointment.start_time,
        end_time=appointment.end_time,
    )
    try:
        client.update_event(calendar_id, appointment.google_event_id, event)
    except HttpError:
        create_notification(
            f"Falha ao atualizar evento no Google Calendar do agendamento #{appointment_id}.",
            link=f"/appointments/{appointment_id}/",
        )
        pass


@shared_task(autoretry_for=(ConnectionError, TimeoutError), max_retries=3)
def delete_google_calendar_event(appointment_id: int) -> None:
    from appointments.models import Appointment
    from googleapiclient.errors import HttpError

    try:
        appointment = Appointment.objects.select_related("professional").get(pk=appointment_id)
    except Appointment.DoesNotExist:
        return

    if not appointment.google_event_id:
        return

    calendar_id = appointment.professional.google_calendar_id
    if not calendar_id:
        return

    client = GoogleCalendarClient()
    try:
        client.delete_event(calendar_id, appointment.google_event_id)
    except HttpError:
        create_notification(
            f"Falha ao remover evento do Google Calendar do agendamento #{appointment_id}.",
            link=f"/appointments/{appointment_id}/",
        )
        pass


@shared_task
def send_daily_appointment_reminders():
    from appointments.models import Appointment
    from professionals.models import Professional

    today = timezone.localdate()

    professionals = Professional.objects.filter(
        Q(email__gt="") | Q(user__email__gt="", user__isnull=False),
    )

    for prof in professionals:
        appointments = (
            Appointment.objects.filter(
                professional=prof,
                start_time__date=today,
                status=Appointment.Status.SCHEDULED,
            )
            .select_related("customer", "procedure", "room")
            .order_by("start_time")
        )

        if not appointments:
            continue

        recipient = prof.email or prof.user.email

        html = render_to_string("emails/daily_reminder.html", {
            "professional": prof,
            "appointments": appointments,
            "date": today,
        })

        msg = EmailMultiAlternatives(
            subject=f"Agenda de hoje — {today.strftime('%d/%m/%Y')}",
            body="",
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[recipient],
        )
        msg.attach_alternative(html, "text/html")
        msg.send(fail_silently=True)
