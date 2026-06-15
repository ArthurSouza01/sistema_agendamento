from django import forms

from rooms.models import Room


class RoomForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = ["name", "procedures"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-input", "placeholder": "Ex: Sala 1, Sala Azul"}),
            "procedures": forms.SelectMultiple(attrs={"class": "form-select", "size": 6}),
        }
        labels = {
            "name": "Nome",
            "procedures": "Procedimentos Compatíveis",
        }
