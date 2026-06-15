from datetime import date, datetime, timedelta

import json

from django.contrib import messages
from django.contrib.auth.decorators import permission_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from appointments.availability import get_available_slots
from appointments.forms import AppointmentForm, AppointmentItemForm, AppointmentItemFormSet
from appointments.models import Appointment
from appointments.services import SchedulingService
from appointments.notification_utils import (
    get_notifications_for_user,
    get_unread_count,
    mark_as_read,
)
from appointments.validators import (
    validate_chain,
    validate_professional_available,
)
from customers.models import Customer
from procedures.models import Procedure
from professionals.models import Professional
from rooms.models import Room
from sgce.utils import get_professional_for_user


def _parse_dt(s: str) -> datetime:
    dt = datetime.fromisoformat(s)
    return dt if timezone.is_aware(dt) else timezone.make_aware(dt)


@permission_required("appointments.view_appointment", raise_exception=True)
def appointment_list(request):
    today = timezone.localdate()
    date_param = request.GET.get("date", today.isoformat())
    q = request.GET.get("q", "")
    status_filter = request.GET.get("status", "scheduled")

    try:
        target_date = date.fromisoformat(date_param)
    except ValueError:
        target_date = today

    qs = Appointment.objects.select_related(
        "customer", "professional", "procedure", "room"
    )

    if status_filter == "all":
        pass
    else:
        qs = qs.filter(status=Appointment.Status.SCHEDULED)

    qs = qs.filter(start_time__date=target_date)

    if q:
        qs = qs.filter(
            Q(customer__name__icontains=q) |
            Q(professional__name__icontains=q) |
            Q(procedure__name__icontains=q)
        )

    qs = qs.order_by("start_time")

    prof = get_professional_for_user(request.user)
    if prof is not None:
        qs = qs.filter(professional=prof)

    return render(
        request,
        "appointments/list.html",
        {
            "appointments": qs,
            "section": "appointments",
            "filter_date": date_param,
            "filter_q": q,
            "filter_status": status_filter,
        },
    )


@permission_required("appointments.view_appointment", raise_exception=True)
def appointment_detail(request, pk):
    appointment = get_object_or_404(
        Appointment.objects.select_related("customer", "professional", "procedure", "room"),
        pk=pk,
    )
    prof = get_professional_for_user(request.user)
    if prof is not None and appointment.professional != prof:
        raise Http404("Agendamento não encontrado.")

    history = appointment.history.all()
    return render(
        request,
        "appointments/detail.html",
        {
            "appointment": appointment,
            "history": history,
            "section": "appointments",
        },
    )


@permission_required("appointments.add_appointment", raise_exception=True)
def appointment_create(request):
    if request.method == "POST":
        # Detect if this is a multi-item formset submission
        if request.POST.get("items-TOTAL_FORMS"):
            return _handle_multi_create(request)
        # Fallback: old single appointment form (modal backward compat)
        form = AppointmentForm(request.POST)
        if form.is_valid():
            SchedulingService.create_appointment(**form.cleaned_data)
            messages.success(request, "Agendamento criado com sucesso.")
            if request.headers.get("HX-Request"):
                response = HttpResponse()
                response["HX-Redirect"] = request.build_absolute_uri(
                    reverse("appointments:list")
                )
                return response
            return redirect("appointments:list")
        if request.headers.get("HX-Request"):
            return render(request, "appointments/_create_modal.html", {"form": form})
    else:
        formset = AppointmentItemFormSet(prefix="items")
    customers = Customer.objects.all().order_by("name")
    professional_procedures = {
        str(p.id): list(p.procedures.values_list("id", flat=True))
        for p in Professional.objects.prefetch_related("procedures")
    }
    return render(
        request,
        "appointments/create.html",
        {
            "formset": formset,
            "section": "appointments",
            "customers": customers,
            "professional_procedures": json.dumps(professional_procedures),
        },
    )


def _handle_multi_create(request):
    formset = AppointmentItemFormSet(request.POST, request.FILES, prefix="items")
    customer_id = request.POST.get("customer")

    if not customer_id:
        messages.error(request, "Selecione um cliente.")
        return redirect("appointments:create")

    customer = get_object_or_404(Customer, pk=customer_id)

    if not formset.is_valid():
        customers = Customer.objects.all().order_by("name")
        professional_procedures = {
            str(p.id): list(p.procedures.values_list("id", flat=True))
            for p in Professional.objects.prefetch_related("procedures")
        }
        return render(
            request,
            "appointments/create.html",
            {
                "formset": formset,
                "section": "appointments",
                "customers": customers,
                "professional_procedures": json.dumps(professional_procedures),
            },
        )

    ordered_forms = formset.ordered_forms
    if not ordered_forms:
        messages.error(request, "Adicione pelo menos um procedimento.")
        return redirect("appointments:create")

    # Build computed chain
    computed = []
    for i, form in enumerate(ordered_forms):
        cd = form.cleaned_data
        procedure = cd["procedure"]
        duration = timedelta(minutes=procedure.duration)

        if i == 0:
            start = cd.get("start_time")
            if not start:
                messages.error(request, "Selecione o horário de início para o primeiro procedimento.")
                return redirect("appointments:create")
        else:
            prev = computed[i - 1]
            start = prev["end_time"]

        end = start + duration
        computed.append({**cd, "start_time": start, "end_time": end})

    # Validate the whole chain
    try:
        validate_chain(computed)
    except ValidationError as e:
        messages.error(request, e.message if hasattr(e, "message") else str(e))
        return redirect("appointments:create")

    # Create all appointments inside one transaction
    try:
        with transaction.atomic():
            for item in computed:
                SchedulingService.create_appointment(
                    customer=customer,
                    professional=item["professional"],
                    procedure=item["procedure"],
                    room=item["room"],
                    start_time=item["start_time"],
                    end_time=item["end_time"],
                )
    except ValidationError as e:
        messages.error(request, e.message if hasattr(e, "message") else str(e))
        return redirect("appointments:create")

    messages.success(request, f"{len(computed)} agendamento(s) criado(s) com sucesso.")
    if request.headers.get("HX-Request"):
        response = HttpResponse()
        response["HX-Redirect"] = request.build_absolute_uri(reverse("appointments:list"))
        return response
    return redirect("appointments:list")


@permission_required("appointments.add_appointment", raise_exception=True)
def appointment_create_modal(request):
    form = AppointmentForm()
    return render(request, "appointments/_create_modal.html", {"form": form})


@permission_required("appointments.change_appointment", raise_exception=True)
def appointment_cancel_modal(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk)
    prof = get_professional_for_user(request.user)
    if prof is not None and appointment.professional != prof:
        raise Http404("Agendamento não encontrado.")
    return render(request, "appointments/_cancel_modal.html", {"appointment": appointment})


@permission_required("appointments.change_appointment", raise_exception=True)
def appointment_complete_modal(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk)
    prof = get_professional_for_user(request.user)
    if prof is not None and appointment.professional != prof:
        raise Http404("Agendamento não encontrado.")
    return render(request, "appointments/_complete_modal.html", {"appointment": appointment})


@require_http_methods(["POST"])
@permission_required("appointments.change_appointment", raise_exception=True)
def appointment_cancel(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk)
    prof = get_professional_for_user(request.user)
    if prof is not None and appointment.professional != prof:
        raise Http404("Agendamento não encontrado.")
    notes = request.POST.get("notes", "")
    SchedulingService.cancel_appointment(pk, notes=notes)
    messages.success(request, "Agendamento cancelado.")
    if request.headers.get("HX-Request"):
        response = HttpResponse()
        response["HX-Redirect"] = request.build_absolute_uri(reverse("appointments:list"))
        return response
    return redirect("appointments:list")


@require_http_methods(["POST"])
@permission_required("appointments.change_appointment", raise_exception=True)
def appointment_complete(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk)
    prof = get_professional_for_user(request.user)
    if prof is not None and appointment.professional != prof:
        raise Http404("Agendamento não encontrado.")
    notes = request.POST.get("notes", "")
    SchedulingService.complete_appointment(pk, notes=notes)
    messages.success(request, "Agendamento finalizado.")
    if request.headers.get("HX-Request"):
        response = HttpResponse()
        response["HX-Redirect"] = request.build_absolute_uri(reverse("appointments:list"))
        return response
    return redirect("appointments:list")


@permission_required("appointments.add_appointment", raise_exception=True)
def htmx_rooms_by_procedure(request):
    procedure_id = request.GET.get("procedure")
    item_index = request.GET.get("item_index")
    if not procedure_id:
        name_attr = f'items-{item_index}-room' if item_index is not None else 'room'
        html = f'<select name="{name_attr}" class="form-select item-room"><option value="">Selecione um procedimento primeiro</option></select>'
        return HttpResponse(html)
    rooms = Room.objects.filter(procedures__id=procedure_id).distinct()
    html = render_to_string(
        "appointments/_room_options.html",
        {"rooms": rooms, "item_index": item_index},
        request=request,
    )
    return HttpResponse(html)


@permission_required("appointments.add_appointment", raise_exception=True)
def htmx_validate_professional(request):
    professional_id = request.GET.get("professional")
    start_time = request.GET.get("start_time")
    end_time = request.GET.get("end_time")
    if not all([professional_id, start_time, end_time]):
        return HttpResponse("")
    try:
        professional = Professional.objects.get(pk=professional_id)
        start = timezone.make_aware(datetime.fromisoformat(start_time))
        end = timezone.make_aware(datetime.fromisoformat(end_time))
        validate_professional_available(professional, start, end)
        return HttpResponse("")
    except Exception as e:
        return HttpResponse(f'<div class="validation-error">{e}</div>')


@permission_required("appointments.add_appointment", raise_exception=True)
def htmx_available_slots(request):
    professional_id = request.GET.get("professional")
    date_str = request.GET.get("date")
    procedure_id = request.GET.get("procedure")
    item_index = request.GET.get("item_index", "0")
    exclude_starts = request.GET.get("exclude_start", "")
    exclude_ends = request.GET.get("exclude_end", "")

    if not all([professional_id, date_str]):
        return HttpResponse('<div class="text-sm text-muted">Selecione profissional e data.</div>')

    try:
        professional = Professional.objects.get(pk=professional_id)
        target_date = date.fromisoformat(date_str)
        duration = 0
        if procedure_id:
            duration = Procedure.objects.get(pk=procedure_id).duration
        exclude_ranges = []
        for es, ee in zip(exclude_starts.split(","), exclude_ends.split(",")):
            if es and ee:
                exclude_ranges.append(
                    (_parse_dt(es), _parse_dt(ee))
                )
        slots = get_available_slots(professional, target_date, duration, exclude_ranges)
    except (Professional.DoesNotExist, Procedure.DoesNotExist, ValueError):
        return HttpResponse('<div class="text-sm text-muted">Erro ao carregar horários.</div>')

    return render(
        request,
        "appointments/_slot_options.html",
        {"slots": slots, "item_index": item_index},
    )


@permission_required("appointments.add_appointment", raise_exception=True)
def htmx_procedure_info(request):
    procedure_id = request.GET.get("procedure")
    if not procedure_id:
        return JsonResponse({})
    try:
        procedure = Procedure.objects.get(pk=procedure_id)
        return JsonResponse({
            "id": procedure.id,
            "name": procedure.name,
            "duration": procedure.duration,
        })
    except Procedure.DoesNotExist:
        return JsonResponse({})


@require_http_methods(["GET"])
@permission_required("appointments.view_appointment", raise_exception=True)
def notification_list(request):

    notifications = get_notifications_for_user(request.user)[:20]
    unread_count = get_unread_count(request.user)
    return render(request, "appointments/_notification_list.html", {
        "notifications": notifications,
        "unread_count": unread_count,
    })


@require_http_methods(["POST"])
@permission_required("appointments.view_appointment", raise_exception=True)
def notification_mark_read(request, pk):

    mark_as_read(pk, request.user)
    return HttpResponse()


@require_http_methods(["GET"])
@permission_required("appointments.view_appointment", raise_exception=True)
def notification_unread_count(request):

    return HttpResponse(get_unread_count(request.user))


@permission_required("appointments.add_appointment", raise_exception=True)
def htmx_item_form(request):
    index = int(request.GET.get("index", 0))
    form = AppointmentItemForm(prefix=f"items-{index}")
    return render(
        request,
        "appointments/_item_form.html",
        {"form": form, "index": index},
    )
