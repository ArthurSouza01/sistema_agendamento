from datetime import date

from django.conf import settings
from django.contrib.auth.decorators import permission_required
from django.http import HttpResponse
from django.shortcuts import redirect, render

from appointments.models import Appointment
from customers.models import Customer
from professionals.models import Professional
from procedures.models import Procedure
from rooms.models import Room
from sgce.utils import get_professional_for_user


def custom_403(request, exception=None):
    if not request.user.is_authenticated:
        if request.headers.get("HX-Request"):
            response = HttpResponse()
            response["HX-Redirect"] = settings.LOGIN_URL
            return response
        return redirect(f"{settings.LOGIN_URL}?next={request.path}")
    if request.headers.get("HX-Request"):
        return HttpResponse(
            '<div style="padding:2rem;text-align:center">'
            '<h2 style="color:var(--danger)">Acesso negado</h2>'
            '<p style="color:var(--text-muted)">Você não tem permissão para esta ação.</p>'
            '<p style="font-size:0.8rem;color:var(--text-muted)">Redirecionando...</p>'
            '<script>setTimeout(function(){window.location.href="/"},5000)</script>'
            "</div>",
            status=403,
        )
    return render(request, "403.html", status=403)


@permission_required("appointments.view_appointment", raise_exception=True)
def dashboard(request):
    today = date.today()

    qs = Appointment.objects.filter(
        start_time__date=today,
        status=Appointment.Status.SCHEDULED,
    ).select_related("customer", "professional", "procedure", "room").order_by("start_time")

    prof = get_professional_for_user(request.user)
    if prof is not None:
        qs = qs.filter(professional=prof)

    appointments_today = qs

    context = {
        "section": "dashboard",
        "appointments_today": appointments_today,
        "total_customers": Customer.objects.count(),
        "total_professionals": Professional.objects.count(),
        "total_procedures": Procedure.objects.count(),
        "total_rooms": Room.objects.count(),
        "total_appointments_today": appointments_today.count(),
    }
    return render(request, "dashboard.html", context)


def health_check(request):
    import redis as redis_lib
    from django.db import connection
    from django.http import JsonResponse

    data = {"status": "ok"}
    status = 200
    try:
        connection.ensure_connection()
    except Exception as e:
        data["database"] = str(e)
        data["status"] = "error"
        status = 503
    try:
        r = redis_lib.from_url(settings.CELERY_BROKER_URL)
        r.ping()
    except Exception as e:
        data["redis"] = str(e)
        data["status"] = "error"
        status = 503
    return JsonResponse(data, status=status)


def custom_404(request, exception=None):
    return render(request, "404.html", status=404)


def custom_500(request):
    return render(request, "500.html", status=500)
