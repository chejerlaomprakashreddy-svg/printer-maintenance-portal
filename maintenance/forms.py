from django import forms

from .models import MaintenanceRequest


class MaintenanceRequestForm(forms.ModelForm):
    class Meta:
        model = MaintenanceRequest
        fields = ["printer_id", "description"]

class MaintenanceRequestEditForm(forms.ModelForm):
    class Meta:
        model = MaintenanceRequest
        fields = ["description"]