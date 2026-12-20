from django import forms

from .models import Task


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ["subject", "title", "due"]
        widgets = {
            "due": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
        }
