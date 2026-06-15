from django.urls import path

from appointments import views

app_name = "appointments"

urlpatterns = [
    path("", views.appointment_list, name="list"),
    path("create/", views.appointment_create, name="create"),
    path("create/modal/", views.appointment_create_modal, name="create_modal"),
    path("<int:pk>/", views.appointment_detail, name="detail"),
    path("<int:pk>/cancel/", views.appointment_cancel, name="cancel"),
    path("<int:pk>/cancel/modal/", views.appointment_cancel_modal, name="cancel_modal"),
    path("<int:pk>/complete/", views.appointment_complete, name="complete"),
    path("<int:pk>/complete/modal/", views.appointment_complete_modal, name="complete_modal"),
    path("htmx/rooms-by-procedure/", views.htmx_rooms_by_procedure, name="htmx_rooms_by_procedure"),
    path("htmx/validate-professional/", views.htmx_validate_professional, name="htmx_validate_professional"),
    path("htmx/available-slots/", views.htmx_available_slots, name="htmx_available_slots"),
    path("htmx/procedure-info/", views.htmx_procedure_info, name="htmx_procedure_info"),
    path("htmx/item-form/", views.htmx_item_form, name="htmx_item_form"),
    path("notifications/", views.notification_list, name="notification_list"),
    path("notifications/<int:pk>/mark-read/", views.notification_mark_read, name="notification_mark_read"),
    path("notifications/unread-count/", views.notification_unread_count, name="notification_unread_count"),
]
