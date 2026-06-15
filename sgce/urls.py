from django.contrib import admin
from django.urls import include, path

from . import views

handler403 = 'sgce.views.custom_403'
handler404 = 'sgce.views.custom_404'
handler500 = 'sgce.views.custom_500'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('django.contrib.auth.urls')),
    path('', views.dashboard, name='dashboard'),
    path('health/', views.health_check, name='health_check'),
    path('appointments/', include('appointments.urls')),
    path('customers/', include('customers.urls')),
    path('professionals/', include('professionals.urls')),
    path('procedures/', include('procedures.urls')),
    path('rooms/', include('rooms.urls')),
]
