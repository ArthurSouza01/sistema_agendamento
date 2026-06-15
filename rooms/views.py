from django.contrib import messages
from django.contrib.auth.decorators import permission_required
from django.db.models import ProtectedError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from rooms.forms import RoomForm
from rooms.models import Room


@permission_required("rooms.view_room", raise_exception=True)
def room_list(request):
    rooms = Room.objects.prefetch_related("procedures").all().order_by("name")
    return render(request, "rooms/list.html", {"rooms": rooms, "section": "rooms"})


@permission_required("rooms.add_room", raise_exception=True)
def room_create(request):
    if request.method == "POST":
        form = RoomForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Sala cadastrada com sucesso.")
            if request.headers.get("HX-Request"):
                response = HttpResponse()
                response["HX-Redirect"] = request.build_absolute_uri(reverse("rooms:list"))
                return response
            return redirect("rooms:list")
    else:
        form = RoomForm()
    return render(request, "rooms/list.html", {"form": form, "section": "rooms"})


@permission_required("rooms.add_room", raise_exception=True)
def room_create_modal(request):
    form = RoomForm()
    return render(request, "rooms/_form_modal.html", {"form": form, "action": "create"})


@permission_required("rooms.change_room", raise_exception=True)
def room_edit(request, pk):
    room = get_object_or_404(Room, pk=pk)
    if request.method == "POST":
        form = RoomForm(request.POST, instance=room)
        if form.is_valid():
            form.save()
            messages.success(request, "Sala atualizada com sucesso.")
            if request.headers.get("HX-Request"):
                response = HttpResponse()
                response["HX-Redirect"] = request.build_absolute_uri(reverse("rooms:list"))
                return response
            return redirect("rooms:list")
        if request.headers.get("HX-Request"):
            return render(request, "rooms/_form_modal.html", {"form": form, "action": "edit", "obj": room})
    else:
        form = RoomForm(instance=room)
    return render(request, "rooms/list.html", {"form": form, "section": "rooms"})


@permission_required("rooms.change_room", raise_exception=True)
def room_edit_modal(request, pk):
    room = get_object_or_404(Room, pk=pk)
    form = RoomForm(instance=room)
    return render(request, "rooms/_form_modal.html", {"form": form, "action": "edit", "obj": room})


@permission_required("rooms.delete_room", raise_exception=True)
def room_delete_modal(request, pk):
    room = get_object_or_404(Room, pk=pk)
    return render(request, "rooms/_delete_modal.html", {"obj": room})


@permission_required("rooms.delete_room", raise_exception=True)
def room_delete(request, pk):
    room = get_object_or_404(Room, pk=pk)
    try:
        room.delete()
        messages.success(request, "Sala excluída com sucesso.")
    except ProtectedError:
        messages.error(request, "Não é possível excluir porque existem agendamentos vinculados a esta sala.")
    if request.headers.get("HX-Request"):
        response = HttpResponse()
        response["HX-Redirect"] = request.build_absolute_uri(reverse("rooms:list"))
        return response
    return redirect("rooms:list")
