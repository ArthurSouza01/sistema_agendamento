from django.contrib import admin

from appointments.models import Appointment, Notification, NotificationRead


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = (
        "customer",
        "professional",
        "procedure",
        "room",
        "start_time",
        "end_time",
        "status",
    )
    list_filter = ("status",)
    search_fields = ("customer__name", "professional__name")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("message", "group", "created_at", "link")
    list_filter = ("group", "created_at")
    search_fields = ("message",)


@admin.register(NotificationRead)
class NotificationReadAdmin(admin.ModelAdmin):
    list_display = ("notification", "user", "read_at")
    list_filter = ("read_at",)
