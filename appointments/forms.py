from django import forms

from appointments.models import Appointment
from appointments.validators import (
    validate_professional_available,
    validate_professional_performs_procedure,
    validate_room_available,
    validate_room_supports_procedure,
    validate_within_working_hours,
)
from procedures.models import Procedure
from professionals.models import Professional
from rooms.models import Room


class AppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = [
            "customer",
            "professional",
            "procedure",
            "room",
            "start_time",
            "end_time",
        ]
        widgets = {
            "customer": forms.Select(attrs={"class": "form-select"}),
            "professional": forms.Select(attrs={"class": "form-select"}),
            "procedure": forms.Select(attrs={"class": "form-select"}),
            "room": forms.Select(attrs={"class": "form-select"}),
            "start_time": forms.DateTimeInput(
                attrs={"type": "datetime-local", "class": "form-input"}
            ),
            "end_time": forms.DateTimeInput(
                attrs={"type": "datetime-local", "class": "form-input"}
            ),
        }

    def clean(self) -> dict:
        cleaned_data = super().clean()
        customer = cleaned_data.get("customer")
        professional = cleaned_data.get("professional")
        procedure = cleaned_data.get("procedure")
        room = cleaned_data.get("room")
        start_time = cleaned_data.get("start_time")
        end_time = cleaned_data.get("end_time")

        if not all([customer, professional, procedure, room, start_time, end_time]):
            return cleaned_data

        if start_time >= end_time:
            raise forms.ValidationError("O horário de início deve ser anterior ao horário de término.")

        validate_professional_performs_procedure(professional, procedure)
        validate_within_working_hours(professional, start_time, end_time)
        validate_room_supports_procedure(room, procedure.pk)
        validate_professional_available(professional, start_time, end_time)
        validate_room_available(room, start_time, end_time)

        return cleaned_data


class ProcedureWithDurationSelect(forms.Select):
    def __init__(self, attrs=None):
        super().__init__(attrs)
        self._duration_map = None

    def _get_duration_map(self):
        if self._duration_map is None:
            self._duration_map = dict(
                Procedure.objects.values_list("id", "duration")
            )
        return self._duration_map

    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(name, value, label, selected, index, subindex, attrs)
        if value:
            pk = getattr(value, "value", value)
            duration = self._get_duration_map().get(pk)
            if duration:
                option["attrs"]["data-duration"] = duration
        return option


class AppointmentItemForm(forms.Form):
    professional = forms.ModelChoiceField(
        queryset=Professional.objects.all(),
        widget=forms.Select(attrs={"class": "form-select item-professional"}),
        label="Profissional",
    )
    procedure = forms.ModelChoiceField(
        queryset=Procedure.objects.all(),
        widget=ProcedureWithDurationSelect(attrs={"class": "form-select item-procedure"}),
        label="Procedimento",
    )
    room = forms.ModelChoiceField(
        queryset=Room.objects.all(),
        widget=forms.Select(attrs={"class": "form-select item-room"}),
        label="Sala",
    )
    start_time = forms.DateTimeField(
        widget=forms.HiddenInput(attrs={"class": "item-start-time"}),
        required=False,
    )

    def clean(self):
        cleaned_data = super().clean()
        professional = cleaned_data.get("professional")
        procedure = cleaned_data.get("procedure")
        room = cleaned_data.get("room")

        if professional and procedure:
            validate_professional_performs_procedure(professional, procedure)

        if professional and procedure and room:
            validate_room_supports_procedure(room, procedure.pk)

        return cleaned_data


class AppointmentItemFormSetBase(forms.BaseFormSet):
    def add_fields(self, form, index):
        super().add_fields(form, index)
        if self.can_delete and "DELETE" in form.fields:
            form.fields["DELETE"].widget = forms.HiddenInput()


AppointmentItemFormSet = forms.formset_factory(
    AppointmentItemForm,
    formset=AppointmentItemFormSetBase,
    extra=0,
    can_delete=True,
    can_order=True,
)
