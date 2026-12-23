from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.utils import timezone
from .models import Booking, EventType, Profile, Service

phone_field = lambda: forms.RegexField(r"^[6-9]\d{9}$", label="Mobile number",
                                       error_messages={"invalid": "Enter a 10-digit mobile number."})

class RegisterForm(UserCreationForm):
    first_name = forms.CharField(max_length=50)
    email = forms.EmailField()
    phone = phone_field()

    class Meta:
        model = User
        fields = ["username", "first_name", "email"]

    def save(self, commit=True):
        user = super().save(commit)
        Profile.objects.create(user=user, phone=self.cleaned_data["phone"])
        return user

class UserForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]

class ProfileForm(forms.ModelForm):
    phone = phone_field()

    class Meta:
        model = Profile
        fields = ["phone", "address"]

class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ["event_type", "event_date", "slot", "guests", "services", "notes"]
        widgets = {"event_date": forms.DateInput(attrs={"type": "date"}),
                   "services": forms.CheckboxSelectMultiple}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["event_type"].queryset = EventType.objects.filter(is_active=True)
        self.fields["services"].queryset = Service.objects.filter(is_active=True)

    def clean_event_date(self):
        day = self.cleaned_data["event_date"]
        if day <= timezone.localdate():
            raise forms.ValidationError("Choose a future date.")
        return day

    def clean_guests(self):
        guests = self.cleaned_data["guests"]
        if not 10 <= guests <= 1000:
            raise forms.ValidationError("Guests must be between 10 and 1000.")
        return guests

    def clean(self):
        data = super().clean()
        if Booking.objects.filter(event_date=data.get("event_date"), slot=data.get("slot"),
                                  status="approved").exists():
            raise forms.ValidationError("The hall is already booked for that date and slot.")
        return data
