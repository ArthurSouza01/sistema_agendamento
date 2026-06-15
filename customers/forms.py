from django import forms

from customers.models import Customer


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ["name", "phone", "email", "tax_id", "clinical_notes"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-input", "placeholder": "Nome completo"}),
            "phone": forms.TextInput(attrs={"class": "form-input", "placeholder": "(11) 99999-9999"}),
            "email": forms.EmailInput(attrs={"class": "form-input", "placeholder": "email@exemplo.com.br"}),
            "tax_id": forms.TextInput(attrs={"class": "form-input", "placeholder": "000.000.000-00"}),
            "clinical_notes": forms.Textarea(attrs={"class": "form-textarea", "rows": 3, "placeholder": "Observações clínicas (opcional)"}),
        }
        labels = {
            "name": "Nome",
            "phone": "Telefone",
            "email": "E-mail",
            "tax_id": "CPF",
            "clinical_notes": "Anotações Clínicas",
        }
