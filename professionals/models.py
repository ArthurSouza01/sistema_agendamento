from django.conf import settings
from django.db import models

from procedures.models import Procedure


class Professional(models.Model):
    name = models.CharField(max_length=255)
    role = models.CharField(max_length=255, blank=True)
    procedures = models.ManyToManyField(
        Procedure,
        related_name="professionals",
        blank=True,
    )
    google_calendar_id = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name="ID do Google Calendar",
        help_text="Email do calendário compartilhado (ex: xxx@group.calendar.google.com)",
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Usuário",
        related_name="professional",
    )
    email = models.EmailField(
        max_length=255,
        blank=True,
        default="",
        verbose_name="E-mail",
    )

    class Meta:
        verbose_name = "Profissional"
        verbose_name_plural = "Profissionais"

    def __str__(self) -> str:
        return self.name


class WorkingHour(models.Model):
    professional = models.ForeignKey(
        Professional,
        on_delete=models.CASCADE,
        related_name="working_hours",
    )
    day_of_week = models.IntegerField(
        choices=[
            (0, "Segunda-feira"),
            (1, "Terça-feira"),
            (2, "Quarta-feira"),
            (3, "Quinta-feira"),
            (4, "Sexta-feira"),
            (5, "Sábado"),
            (6, "Domingo"),
        ]
    )
    start_time = models.TimeField()
    end_time = models.TimeField()

    class Meta:
        verbose_name = "Horário de Trabalho"
        verbose_name_plural = "Horários de Trabalho"

    def __str__(self) -> str:
        return f"{self.professional} - {self.get_day_of_week_display()} ({self.start_time}-{self.end_time})"
