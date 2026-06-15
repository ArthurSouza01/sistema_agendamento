from django.urls import path

from professionals import views

app_name = "professionals"

urlpatterns = [
    path("", views.professional_list, name="list"),
    path("create/", views.professional_create, name="create"),
    path("create/modal/", views.professional_create_modal, name="create_modal"),
    path("<int:pk>/edit/", views.professional_edit, name="edit"),
    path("<int:pk>/edit/modal/", views.professional_edit_modal, name="edit_modal"),
    path("<int:pk>/delete/", views.professional_delete, name="delete"),
    path("<int:pk>/delete/modal/", views.professional_delete_modal, name="delete_modal"),
    path("<int:pk>/working-hours/", views.working_hours_list, name="working_hours_list"),
    path("<int:pk>/working-hours/create/", views.working_hour_create, name="working_hour_create"),
    path("<int:pk>/working-hours/create/modal/", views.working_hour_create_modal, name="working_hour_create_modal"),
    path("<int:pk>/working-hours/<int:wh_pk>/delete/", views.working_hour_delete, name="working_hour_delete"),
    path("<int:pk>/working-hours/<int:wh_pk>/delete/modal/", views.working_hour_delete_modal, name="working_hour_delete_modal"),
]
