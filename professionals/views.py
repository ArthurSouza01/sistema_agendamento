from django.contrib import messages
from django.contrib.auth.decorators import permission_required
from django.db.models import Count
from django.db.models import ProtectedError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from professionals.forms import ProfessionalForm, WorkingHourForm
from professionals.models import Professional, WorkingHour


@permission_required("professionals.view_professional", raise_exception=True)
def professional_list(request):
    professionals = Professional.objects.annotate(
        proc_count=Count("procedures")
    ).order_by("name")
    return render(
        request,
        "professionals/list.html",
        {"professionals": professionals, "section": "professionals"},
    )


@permission_required("professionals.add_professional", raise_exception=True)
def professional_create(request):
    if request.method == "POST":
        form = ProfessionalForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Profissional cadastrado com sucesso.")
            if request.headers.get("HX-Request"):
                response = HttpResponse()
                response["HX-Redirect"] = request.build_absolute_uri(reverse("professionals:list"))
                return response
            return redirect("professionals:list")
    else:
        form = ProfessionalForm()
    return render(request, "professionals/list.html", {"form": form, "section": "professionals"})


@permission_required("professionals.add_professional", raise_exception=True)
def professional_create_modal(request):
    form = ProfessionalForm()
    return render(request, "professionals/_form_modal.html", {"form": form, "action": "create"})


@permission_required("professionals.change_professional", raise_exception=True)
def professional_edit(request, pk):
    professional = get_object_or_404(Professional, pk=pk)
    if request.method == "POST":
        form = ProfessionalForm(request.POST, instance=professional)
        if form.is_valid():
            form.save()
            messages.success(request, "Profissional atualizado com sucesso.")
            if request.headers.get("HX-Request"):
                response = HttpResponse()
                response["HX-Redirect"] = request.build_absolute_uri(reverse("professionals:list"))
                return response
            return redirect("professionals:list")
        if request.headers.get("HX-Request"):
            return render(request, "professionals/_form_modal.html", {"form": form, "action": "edit", "obj": professional})
    else:
        form = ProfessionalForm(instance=professional)
    return render(request, "professionals/list.html", {"form": form, "section": "professionals"})


@permission_required("professionals.change_professional", raise_exception=True)
def professional_edit_modal(request, pk):
    professional = get_object_or_404(Professional, pk=pk)
    form = ProfessionalForm(instance=professional)
    return render(request, "professionals/_form_modal.html", {"form": form, "action": "edit", "obj": professional})


@permission_required("professionals.delete_professional", raise_exception=True)
def professional_delete_modal(request, pk):
    professional = get_object_or_404(Professional, pk=pk)
    return render(request, "professionals/_delete_modal.html", {"obj": professional})


@permission_required("professionals.delete_professional", raise_exception=True)
def professional_delete(request, pk):
    professional = get_object_or_404(Professional, pk=pk)
    try:
        professional.delete()
        messages.success(request, "Profissional excluído com sucesso.")
    except ProtectedError:
        messages.error(request, "Não é possível excluir porque existem agendamentos vinculados a este profissional.")
    if request.headers.get("HX-Request"):
        response = HttpResponse()
        response["HX-Redirect"] = request.build_absolute_uri(reverse("professionals:list"))
        return response
    return redirect("professionals:list")


@permission_required("professionals.view_professional", raise_exception=True)
def working_hours_list(request, pk):
    professional = get_object_or_404(Professional, pk=pk)
    working_hours = professional.working_hours.all().order_by("day_of_week", "start_time")
    return render(
        request,
        "professionals/_working_hours_list.html",
        {"professional": professional, "working_hours": working_hours},
    )


@permission_required("professionals.change_professional", raise_exception=True)
def working_hour_create_modal(request, pk):
    professional = get_object_or_404(Professional, pk=pk)
    form = WorkingHourForm(professional=professional)
    return render(
        request,
        "professionals/_working_hour_form_modal.html",
        {"form": form, "professional": professional, "action": "create"},
    )


@permission_required("professionals.change_professional", raise_exception=True)
def working_hour_create(request, pk):
    professional = get_object_or_404(Professional, pk=pk)
    if request.method == "POST":
        form = WorkingHourForm(request.POST, professional=professional)
        if form.is_valid():
            wh = form.save(commit=False)
            wh.professional = professional
            wh.save()
            messages.success(request, "Horário cadastrado com sucesso.")
            if request.headers.get("HX-Request"):
                response = HttpResponse()
                response["HX-Redirect"] = request.build_absolute_uri(reverse("professionals:list"))
                return response
            return redirect("professionals:list")
    # Fallback: redirect to list if not a valid POST
    return redirect("professionals:list")


@permission_required("professionals.change_professional", raise_exception=True)
def working_hour_delete_modal(request, pk, wh_pk):
    wh = get_object_or_404(WorkingHour, pk=wh_pk, professional_id=pk)
    return render(request, "professionals/_working_hour_delete_modal.html", {"obj": wh})


@permission_required("professionals.change_professional", raise_exception=True)
def working_hour_delete(request, pk, wh_pk):
    wh = get_object_or_404(WorkingHour, pk=wh_pk, professional_id=pk)
    wh.delete()
    messages.success(request, "Horário excluído com sucesso.")
    if request.headers.get("HX-Request"):
        response = HttpResponse()
        response["HX-Redirect"] = request.build_absolute_uri(reverse("professionals:list"))
        return response
    return redirect("professionals:list")
