from django import forms

from procedures.models import Procedure


class ProcedureForm(forms.ModelForm):
    class Meta:
        model = Procedure
        fields = ["name", "description", "price", "duration"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-input", "placeholder": "Nome do procedimento"}),
            "description": forms.Textarea(attrs={"class": "form-textarea", "rows": 3, "placeholder": "Descrição (opcional)"}),
            "price": forms.NumberInput(attrs={"class": "form-input", "step": "0.01", "placeholder": "0,00"}),
            "duration": forms.NumberInput(attrs={"class": "form-input", "placeholder": "Duração em minutos"}),
        }
        labels = {
            "name": "Nome",
            "description": "Descrição",
            "price": "Preço (R$)",
            "duration": "Duração (minutos)",
        }
