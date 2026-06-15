from django.db import models

from procedures.models import Procedure


class Room(models.Model):
    name = models.CharField(max_length=255, unique=True)
    procedures = models.ManyToManyField(
        Procedure,
        related_name="rooms",
        blank=True,
    )

    class Meta:
        verbose_name = "Sala"
        verbose_name_plural = "Salas"

    def __str__(self) -> str:
        return self.name
