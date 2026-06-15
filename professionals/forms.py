from django import forms
from django.core.exceptions import ValidationError

from professionals.models import Professional, WorkingHour


class ProfessionalForm(forms.ModelForm):
    class Meta:
        model = Professional
        fields = ["name", "role", "procedures"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-input", "placeholder": "Nome completo"}),
            "role": forms.TextInput(attrs={"class": "form-input", "placeholder": "Ex: Médica, Enfermeira, Esteticista"}),
            "procedures": forms.SelectMultiple(attrs={"class": "form-select", "size": 6}),
        }
        labels = {
            "name": "Nome",
            "role": "Função",
            "procedures": "Procedimentos",
        }


class WorkingHourForm(forms.ModelForm):
    class Meta:
        model = WorkingHour
        fields = ["day_of_week", "start_time", "end_time"]
        widgets = {
            "day_of_week": forms.Select(attrs={"class": "form-select"}),
            "start_time": forms.TimeInput(attrs={"class": "form-input", "type": "time"}),
            "end_time": forms.TimeInput(attrs={"class": "form-input", "type": "time"}),
        }
        labels = {
            "day_of_week": "Dia da Semana",
            "start_time": "Início",
            "end_time": "Término",
        }

    def __init__(self, *args, **kwargs):
        self.professional = kwargs.pop("professional", None)
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get("start_time")
        end = cleaned_data.get("end_time")
        day = cleaned_data.get("day_of_week")

        if start and end and start >= end:
            raise ValidationError("O horário de início deve ser anterior ao término.")

        prof_id = None
        if self.professional:
            prof_id = self.professional.pk
        elif self.instance and self.instance.professional_id:
            prof_id = self.instance.professional_id

        if start and end and day and prof_id:
            qs = WorkingHour.objects.filter(
                professional_id=prof_id,
                day_of_week=day,
            )
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            for wh in qs:
                if not (start >= wh.end_time or end <= wh.start_time):
                    raise ValidationError(
                        f"Já existe um horário {wh.start_time}-{wh.end_time} "
                        f"neste dia que conflita com {start}-{end}."
                    )

        return cleaned_data
