from django import forms
from .models import Entry

class EntryForm(forms.ModelForm):
    class Meta:
        model = Entry
        fields = ["date", "consignment_no", "customer_name", "location", "weight", "amount"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "consignment_no": forms.TextInput(attrs={"autocomplete": "off"}),
            "customer_name": forms.TextInput(attrs={"autocomplete": "off"}),
            "location": forms.TextInput(attrs={"autocomplete": "off"}),
        }

    def clean_consignment_no(self):
        return self.cleaned_data["consignment_no"].strip().upper()

    def clean_customer_name(self):
        return " ".join(self.cleaned_data["customer_name"].split())

    def clean_location(self):
        # one spelling per place so the "By location" chart groups correctly
        return " ".join(self.cleaned_data["location"].split()).title()
