from django.urls import path

from procedures import views

app_name = "procedures"

urlpatterns = [
    path("", views.procedure_list, name="list"),
    path("create/", views.procedure_create, name="create"),
    path("create/modal/", views.procedure_create_modal, name="create_modal"),
    path("<int:pk>/edit/", views.procedure_edit, name="edit"),
    path("<int:pk>/edit/modal/", views.procedure_edit_modal, name="edit_modal"),
    path("<int:pk>/delete/", views.procedure_delete, name="delete"),
    path("<int:pk>/delete/modal/", views.procedure_delete_modal, name="delete_modal"),
]
