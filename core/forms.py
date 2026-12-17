from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.models import User

from .models import Case, Donation, Message, Profile, Sighting, Sponsorship, VolunteerApplication

ALLOWED_UPLOAD_EXT = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".pdf")
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


class LoginForm(forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={"placeholder": "you@example.com"}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={"placeholder": "••••••••"}))

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user = None
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        email = (cleaned.get("email") or "").lower()
        password = cleaned.get("password")
        if email and password:
            self.user = authenticate(self.request, username=email, password=password)
            if self.user is None:
                raise forms.ValidationError("Incorrect email or password.")
        return cleaned


class RegisterForm(forms.Form):
    name = forms.CharField(label="Full Name", max_length=120, widget=forms.TextInput(attrs={"placeholder": "Your full name"}))
    email = forms.EmailField(label="Email Address", widget=forms.EmailInput(attrs={"placeholder": "you@example.com"}))
    phone = forms.CharField(label="Phone Number", max_length=30, required=False, widget=forms.TextInput(attrs={"placeholder": "+250 7XX XXX XXX"}))
    role = forms.ChoiceField(label="Your Role", choices=[("", "Select your role…")] + Profile.ROLES)
    password = forms.CharField(min_length=6, widget=forms.PasswordInput(attrs={"placeholder": "••••••"}))
    confirm = forms.CharField(label="Confirm", widget=forms.PasswordInput(attrs={"placeholder": "••••••"}))

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(username=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean_role(self):
        role = self.cleaned_data["role"]
        # Staff-level roles are granted by an administrator, not self-selected
        if role == "Administrator":
            raise forms.ValidationError("Administrator accounts are created by the platform team.")
        return role

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("password") and cleaned.get("password") != cleaned.get("confirm"):
            self.add_error("confirm", "Passwords do not match")
        return cleaned

    def save(self):
        d = self.cleaned_data
        parts = d["name"].strip().split(" ", 1)
        user = User.objects.create_user(
            username=d["email"], email=d["email"], password=d["password"],
            first_name=parts[0], last_name=parts[1] if len(parts) > 1 else "",
        )
        Profile.objects.create(user=user, role=d["role"], phone=d.get("phone", ""))
        return user


class CaseReportForm(forms.ModelForm):
    """All five steps of the 'Report a Case' wizard post as one form."""

    class Meta:
        model = Case
        fields = [
            "case_type", "child_name", "child_age", "child_gender", "child_description",
            "parent_name", "parent_phone", "parent_relation",
            "anonymous", "reporter_name", "reporter_phone", "reporter_email",
            "incident_date", "urgency", "location", "province", "description",
        ]
        widgets = {
            "incident_date": forms.DateInput(attrs={"type": "date"}),
        }

    def clean_child_age(self):
        age = self.cleaned_data["child_age"]
        if age > 17:
            raise forms.ValidationError("A child must be under 18.")
        return age

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("anonymous"):
            if not (cleaned.get("reporter_name") or "").strip():
                self.add_error("reporter_name", "Your name is required (or tick 'Report anonymously').")
            if not (cleaned.get("reporter_phone") or "").strip():
                self.add_error("reporter_phone", "Phone is required (or tick 'Report anonymously').")
        else:
            cleaned["reporter_name"] = ""
            cleaned["reporter_phone"] = ""
            cleaned["reporter_email"] = ""
        return cleaned


def validate_uploads(files):
    errors = []
    for f in files:
        if not f.name.lower().endswith(ALLOWED_UPLOAD_EXT):
            errors.append(f"{f.name}: only JPEG, PNG, GIF, WEBP and PDF files are allowed.")
        elif f.size > MAX_UPLOAD_BYTES:
            errors.append(f"{f.name}: file is larger than 10 MB.")
    return errors


class SightingForm(forms.ModelForm):
    class Meta:
        model = Sighting
        fields = ["location", "details", "reporter_name", "reporter_phone"]


class DonationForm(forms.ModelForm):
    class Meta:
        model = Donation
        fields = ["amount", "message"]

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount < 500:
            raise forms.ValidationError("Minimum donation is RWF 500.")
        return amount


class VolunteerForm(forms.ModelForm):
    class Meta:
        model = VolunteerApplication
        fields = ["name", "phone", "skill", "available_days"]


class SponsorshipForm(forms.ModelForm):
    class Meta:
        model = Sponsorship
        fields = ["amount", "frequency", "message"]

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount < 1000:
            raise forms.ValidationError("Minimum sponsorship is RWF 1,000.")
        return amount


class MessageForm(forms.ModelForm):
    recipient = forms.ModelChoiceField(queryset=User.objects.none(), empty_label="Choose a recipient…")

    class Meta:
        model = Message
        fields = ["recipient", "body"]
        widgets = {"body": forms.Textarea(attrs={"rows": 3, "placeholder": "Write your message…"})}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        qs = User.objects.filter(is_active=True).order_by("first_name")
        if user is not None:
            qs = qs.exclude(pk=user.pk)
        self.fields["recipient"].queryset = qs
        self.fields["recipient"].label_from_instance = lambda u: f"{u.get_full_name() or u.username} – {getattr(getattr(u, 'profile', None), 'role_label', 'User')}"


class ProfileForm(forms.Form):
    name = forms.CharField(label="Full Name", max_length=120)
    phone = forms.CharField(label="Phone", max_length=30, required=False)
    email_alerts = forms.BooleanField(label="Email alerts", required=False)
    sms_alerts = forms.BooleanField(label="SMS alerts for critical cases", required=False)
