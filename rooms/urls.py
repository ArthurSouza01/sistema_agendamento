from django.urls import path

from rooms import views

app_name = "rooms"

urlpatterns = [
    path("", views.room_list, name="list"),
    path("create/", views.room_create, name="create"),
    path("create/modal/", views.room_create_modal, name="create_modal"),
    path("<int:pk>/edit/", views.room_edit, name="edit"),
    path("<int:pk>/edit/modal/", views.room_edit_modal, name="edit_modal"),
    path("<int:pk>/delete/", views.room_delete, name="delete"),
    path("<int:pk>/delete/modal/", views.room_delete_modal, name="delete_modal"),
]
