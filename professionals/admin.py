from django.contrib import admin

from professionals.models import Professional, WorkingHour


class WorkingHourInline(admin.TabularInline):
    model = WorkingHour
    extra = 1


@admin.register(Professional)
class ProfessionalAdmin(admin.ModelAdmin):
    list_display = ("name", "role", "email", "user", "google_calendar_id")
    search_fields = ("name", "email")
    inlines = (WorkingHourInline,)
    filter_horizontal = ("procedures",)
    fields = ("name", "role", "procedures", "email", "user", "google_calendar_id")


@admin.register(WorkingHour)
class WorkingHourAdmin(admin.ModelAdmin):
    list_display = ("professional", "day_of_week", "start_time", "end_time")
    list_filter = ("day_of_week",)
