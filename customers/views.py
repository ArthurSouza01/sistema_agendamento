from django.contrib import messages
from django.contrib.auth.decorators import permission_required
from django.db.models import ProtectedError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from appointments.models import AppointmentHistory
from customers.forms import CustomerForm
from customers.models import Customer


@permission_required("customers.view_customer", raise_exception=True)
def customer_list(request):
    customers = Customer.objects.all().order_by("name")
    return render(request, "customers/list.html", {"customers": customers, "section": "customers"})


@permission_required("customers.add_customer", raise_exception=True)
def customer_create(request):
    if request.method == "POST":
        form = CustomerForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Cliente cadastrado com sucesso.")
            if request.headers.get("HX-Request"):
                response = HttpResponse()
                response["HX-Redirect"] = request.build_absolute_uri(reverse("customers:list"))
                return response
            return redirect("customers:list")
    else:
        form = CustomerForm()
    return render(request, "customers/list.html", {"form": form, "section": "customers"})


@permission_required("customers.add_customer", raise_exception=True)
def customer_create_modal(request):
    form = CustomerForm()
    return render(request, "customers/_form_modal.html", {"form": form, "action": "create"})


@permission_required("customers.change_customer", raise_exception=True)
def customer_edit(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == "POST":
        form = CustomerForm(request.POST, instance=customer)
        if form.is_valid():
            form.save()
            messages.success(request, "Cliente atualizado com sucesso.")
            if request.headers.get("HX-Request"):
                response = HttpResponse()
                response["HX-Redirect"] = request.build_absolute_uri(reverse("customers:list"))
                return response
            return redirect("customers:list")
        if request.headers.get("HX-Request"):
            return render(request, "customers/_form_modal.html", {"form": form, "action": "edit", "obj": customer})
    else:
        form = CustomerForm(instance=customer)
    return render(request, "customers/list.html", {"form": form, "section": "customers"})


@permission_required("customers.change_customer", raise_exception=True)
def customer_edit_modal(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    form = CustomerForm(instance=customer)
    return render(request, "customers/_form_modal.html", {"form": form, "action": "edit", "obj": customer})


@permission_required("customers.delete_customer", raise_exception=True)
def customer_delete_modal(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    return render(request, "customers/_delete_modal.html", {"obj": customer})


@permission_required("customers.view_customer", raise_exception=True)
def customer_detail_modal(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    history = customer.appointment_history.select_related(
        "appointment__professional", "appointment__procedure"
    ).order_by("-created_at")[:10]
    return render(
        request,
        "customers/_detail_modal.html",
        {"customer": customer, "history": history},
    )


@permission_required("customers.view_customer", raise_exception=True)
def customer_history_detail(request, pk, history_pk):
    customer = get_object_or_404(Customer, pk=pk)
    entry = get_object_or_404(AppointmentHistory, pk=history_pk, customer=customer)
    return render(
        request,
        "customers/history_detail.html",
        {"customer": customer, "entry": entry, "section": "customers"},
    )


@permission_required("customers.view_customer", raise_exception=True)
def customer_history(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    history = customer.appointment_history.select_related(
        "appointment__professional", "appointment__procedure"
    ).all()
    return render(
        request,
        "customers/history.html",
        {"customer": customer, "history": history, "section": "customers"},
    )


@permission_required("customers.delete_customer", raise_exception=True)
def customer_delete(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    try:
        customer.delete()
        messages.success(request, "Cliente excluído com sucesso.")
    except ProtectedError:
        messages.error(request, "Não é possível excluir porque existem agendamentos vinculados a este cliente.")
    if request.headers.get("HX-Request"):
        response = HttpResponse()
        response["HX-Redirect"] = request.build_absolute_uri(reverse("customers:list"))
        return response
    return redirect("customers:list")
