from django.conf import settings
from django.contrib.auth.models import Group
from django.db import models

from customers.models import Customer
from professionals.models import Professional
from procedures.models import Procedure
from rooms.models import Room


class Appointment(models.Model):
    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Agendado"
        CANCELED = "canceled", "Cancelado"
        COMPLETED = "completed", "Finalizado"

    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name="appointments",
    )
    professional = models.ForeignKey(
        Professional,
        on_delete=models.PROTECT,
        related_name="appointments",
    )
    procedure = models.ForeignKey(
        Procedure,
        on_delete=models.PROTECT,
        related_name="appointments",
    )
    room = models.ForeignKey(
        Room,
        on_delete=models.PROTECT,
        related_name="appointments",
    )
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    status = models.CharField(
        max_length=20,
        choices=Status,
        default=Status.SCHEDULED,
    )
    google_event_id = models.CharField(
        max_length=255,
        blank=True,
        default="",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Agendamento"
        verbose_name_plural = "Agendamentos"

    def __str__(self) -> str:
        return f"{self.customer} - {self.procedure} ({self.start_time})"


class AppointmentHistory(models.Model):
    class Action(models.TextChoices):
        CREATED = "created", "Criado"
        CANCELED = "canceled", "Cancelado"
        COMPLETED = "completed", "Finalizado"
        NOTES_ONLY = "notes_only", "Observação"

    appointment = models.ForeignKey(
        Appointment,
        on_delete=models.CASCADE,
        related_name="history",
    )
    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name="appointment_history",
    )
    action = models.CharField(
        max_length=20,
        choices=Action,
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Histórico de Agendamento"
        verbose_name_plural = "Históricos de Agendamentos"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.get_action_display()} - {self.appointment}"


class Notification(models.Model):
    group = models.ForeignKey(
        Group,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name="Grupo alvo",
    )
    message = models.CharField(max_length=255, verbose_name="Mensagem")
    link = models.CharField(max_length=255, blank=True, default="", verbose_name="Link")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")

    class Meta:
        verbose_name = "Notificação"
        verbose_name_plural = "Notificações"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.message[:60]


class NotificationRead(models.Model):
    notification = models.ForeignKey(
        Notification,
        on_delete=models.CASCADE,
        related_name="reads",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
    )
    read_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Leitura de Notificação"
        verbose_name_plural = "Leituras de Notificações"
        unique_together = ("notification", "user")

    def __str__(self) -> str:
        return f"{self.user} leu {self.notification_id}"
