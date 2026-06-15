from django.contrib import messages
from django.contrib.auth.decorators import permission_required
from django.db.models import ProtectedError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from procedures.forms import ProcedureForm
from procedures.models import Procedure


@permission_required("procedures.view_procedure", raise_exception=True)
def procedure_list(request):
    procedures = Procedure.objects.all().order_by("name")
    return render(
        request,
        "procedures/list.html",
        {"procedures": procedures, "section": "procedures"},
    )


@permission_required("procedures.add_procedure", raise_exception=True)
def procedure_create(request):
    if request.method == "POST":
        form = ProcedureForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Procedimento cadastrado com sucesso.")
            if request.headers.get("HX-Request"):
                response = HttpResponse()
                response["HX-Redirect"] = request.build_absolute_uri(reverse("procedures:list"))
                return response
            return redirect("procedures:list")
    else:
        form = ProcedureForm()
    return render(request, "procedures/list.html", {"form": form, "section": "procedures"})


@permission_required("procedures.add_procedure", raise_exception=True)
def procedure_create_modal(request):
    form = ProcedureForm()
    return render(request, "procedures/_form_modal.html", {"form": form, "action": "create"})


@permission_required("procedures.change_procedure", raise_exception=True)
def procedure_edit(request, pk):
    procedure = get_object_or_404(Procedure, pk=pk)
    if request.method == "POST":
        form = ProcedureForm(request.POST, instance=procedure)
        if form.is_valid():
            form.save()
            messages.success(request, "Procedimento atualizado com sucesso.")
            if request.headers.get("HX-Request"):
                response = HttpResponse()
                response["HX-Redirect"] = request.build_absolute_uri(reverse("procedures:list"))
                return response
            return redirect("procedures:list")
        if request.headers.get("HX-Request"):
            return render(request, "procedures/_form_modal.html", {"form": form, "action": "edit", "obj": procedure})
    else:
        form = ProcedureForm(instance=procedure)
    return render(request, "procedures/list.html", {"form": form, "section": "procedures"})


@permission_required("procedures.change_procedure", raise_exception=True)
def procedure_edit_modal(request, pk):
    procedure = get_object_or_404(Procedure, pk=pk)
    form = ProcedureForm(instance=procedure)
    return render(request, "procedures/_form_modal.html", {"form": form, "action": "edit", "obj": procedure})


@permission_required("procedures.delete_procedure", raise_exception=True)
def procedure_delete_modal(request, pk):
    procedure = get_object_or_404(Procedure, pk=pk)
    return render(request, "procedures/_delete_modal.html", {"obj": procedure})


@permission_required("procedures.delete_procedure", raise_exception=True)
def procedure_delete(request, pk):
    procedure = get_object_or_404(Procedure, pk=pk)
    try:
        procedure.delete()
        messages.success(request, "Procedimento excluído com sucesso.")
    except ProtectedError:
        messages.error(request, "Não é possível excluir porque existem agendamentos vinculados a este procedimento.")
    if request.headers.get("HX-Request"):
        response = HttpResponse()
        response["HX-Redirect"] = request.build_absolute_uri(reverse("procedures:list"))
        return response
    return redirect("procedures:list")
