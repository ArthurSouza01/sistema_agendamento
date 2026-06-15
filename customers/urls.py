from django.urls import path

from customers import views

app_name = "customers"

urlpatterns = [
    path("", views.customer_list, name="list"),
    path("create/", views.customer_create, name="create"),
    path("create/modal/", views.customer_create_modal, name="create_modal"),
    path("<int:pk>/edit/", views.customer_edit, name="edit"),
    path("<int:pk>/edit/modal/", views.customer_edit_modal, name="edit_modal"),
    path("<int:pk>/delete/", views.customer_delete, name="delete"),
    path("<int:pk>/delete/modal/", views.customer_delete_modal, name="delete_modal"),
    path("<int:pk>/detail/modal/", views.customer_detail_modal, name="detail_modal"),
    path("<int:pk>/history/", views.customer_history, name="history"),
    path("<int:pk>/history/<int:history_pk>/", views.customer_history_detail, name="history_detail"),
]
