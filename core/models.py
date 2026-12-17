"""Database models for ChildSafeConnect (stored in SQLite)."""
import random

from django.conf import settings
from django.db import models
from django.utils import timezone

PROVINCES = [
    ("Kigali City", "Kigali City"),
    ("Northern", "Northern"),
    ("Southern", "Southern"),
    ("Eastern", "Eastern"),
    ("Western", "Western"),
]

GENDERS = [("Male", "Male"), ("Female", "Female")]

PRIORITIES = [
    ("Critical", "Critical"),
    ("High", "High"),
    ("Medium", "Medium"),
    ("Low", "Low"),
]


class Profile(models.Model):
    ROLES = [
        ("Parent / Guardian", "Parent / Guardian"),
        ("Community Member", "Community Member"),
        ("Social Worker", "Social Worker"),
        ("Police Officer", "Police Officer"),
        ("NGO Staff", "NGO Staff"),
        ("Adoption Agency", "Adoption Agency"),
        ("Talent Sponsor", "Talent Sponsor"),
        ("Administrator", "Administrator"),
    ]
    # These roles may see and manage every case, but only after an administrator approves the account
    APPROVAL_ROLES = {"Social Worker", "Police Officer"}

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=40, choices=ROLES, default="Community Member")
    phone = models.CharField(max_length=30, blank=True)
    # Set by an administrator only, after checking the person's identity
    approved = models.BooleanField(default=False, help_text="Lets a social worker or police officer see and manage every case.")
    # Set by an administrator only. Linking an account to a verified organization
    # is what gives it access to vulnerable families and talented children.
    organization = models.ForeignKey("Organization", null=True, blank=True, on_delete=models.SET_NULL, related_name="members",
                                     help_text="Gives this person access to vulnerable families and talented children.")
    email_alerts = models.BooleanField(default=True)
    sms_alerts = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.role})"

    @property
    def can_manage_cases(self):
        if self.user.is_staff or self.role == "Administrator":
            return True
        return self.role in self.APPROVAL_ROLES and self.approved

    @property
    def awaiting_approval(self):
        return self.role in self.APPROVAL_ROLES and not self.can_manage_cases

    @property
    def role_label(self):
        """Role shown to other people, so nobody can pass as a verified officer."""
        return f"{self.role} (not verified)" if self.awaiting_approval else self.role

    @property
    def can_view_records(self):
        """Vulnerable families and talented children: administrators and verified organizations only."""
        if self.user.is_staff or self.role == "Administrator":
            return True
        return self.organization is not None and self.organization.verified


class MissingChild(models.Model):
    STATUSES = [
        ("Missing", "Missing"),
        ("Under Investigation", "Under Investigation"),
        ("Found Safe", "Found Safe"),
    ]
    name = models.CharField(max_length=120)
    age = models.PositiveSmallIntegerField()
    gender = models.CharField(max_length=10, choices=GENDERS)
    date_missing = models.DateField()
    location = models.CharField(max_length=150)
    province = models.CharField(max_length=20, choices=PROVINCES, blank=True)
    status = models.CharField(max_length=30, choices=STATUSES, default="Missing")
    description = models.TextField(blank=True)
    photo_url = models.URLField(blank=True)
    photo = models.FileField(upload_to="children/", blank=True)
    # Reports from the public are hidden until staff verify them in the admin
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date_missing"]
        verbose_name_plural = "missing children"

    def __str__(self):
        return f"{self.name} ({self.status})"

    @property
    def image(self):
        return self.photo.url if self.photo else self.photo_url


class Sighting(models.Model):
    child = models.ForeignKey(MissingChild, on_delete=models.CASCADE, related_name="sightings")
    reporter_name = models.CharField(max_length=120, blank=True)
    reporter_phone = models.CharField(max_length=30, blank=True)
    location = models.CharField(max_length=200)
    details = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Sighting of {self.child.name} at {self.location}"


class Family(models.Model):
    NEEDS = ["Food", "Education", "Shelter", "Medical", "Counseling"]

    name = models.CharField(max_length=120)
    location = models.CharField(max_length=150)
    province = models.CharField(max_length=20, choices=PROVINCES, blank=True)
    children = models.PositiveSmallIntegerField(default=1)
    needs = models.CharField(max_length=200, help_text="Comma-separated: Food, Education, Shelter, Medical, Counseling")
    priority = models.CharField(max_length=10, choices=PRIORITIES, default="Medium")
    description = models.TextField()
    photo_url = models.URLField(blank=True)
    assigned_to = models.CharField(max_length=120, blank=True, default="Unassigned")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
        verbose_name_plural = "families"

    def __str__(self):
        return self.name

    @property
    def needs_list(self):
        return [n.strip() for n in self.needs.split(",") if n.strip()]

    @property
    def total_donated(self):
        return self.donations.aggregate(s=models.Sum("amount"))["s"] or 0


class Donation(models.Model):
    family = models.ForeignKey(Family, on_delete=models.CASCADE, related_name="donations")
    donor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    amount = models.PositiveIntegerField(help_text="Amount in RWF")
    message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"RWF {self.amount:,} to {self.family.name}"


class VolunteerApplication(models.Model):
    family = models.ForeignKey(Family, on_delete=models.CASCADE, related_name="volunteers")
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=30)
    skill = models.CharField(max_length=120, blank=True)
    available_days = models.CharField(max_length=120, blank=True)
    approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} for {self.family.name}"


class TalentedChild(models.Model):
    CATEGORIES = ["Music", "Sports", "Coding", "Art", "Dance", "Science", "Innovation", "Leadership"]

    name = models.CharField(max_length=120)
    age = models.PositiveSmallIntegerField()
    category = models.CharField(max_length=20, choices=[(c, c) for c in CATEGORIES])
    talent = models.CharField(max_length=150)
    achievements = models.TextField()
    needs = models.CharField(max_length=200)
    organization = models.CharField(max_length=150)
    photo_url = models.URLField(blank=True)

    class Meta:
        ordering = ["id"]
        verbose_name_plural = "talented children"

    def __str__(self):
        return self.name


class Sponsorship(models.Model):
    FREQUENCIES = [("once", "One-time"), ("monthly", "Monthly")]

    child = models.ForeignKey(TalentedChild, on_delete=models.CASCADE, related_name="sponsorships")
    sponsor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    amount = models.PositiveIntegerField(help_text="Amount in RWF")
    frequency = models.CharField(max_length=10, choices=FREQUENCIES, default="once")
    message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"RWF {self.amount:,} ({self.frequency}) for {self.child.name}"


class Organization(models.Model):
    CATEGORIES = ["NGOs", "Government", "Police", "Health", "Education", "International"]
    ICONS = {"NGOs": "heart", "Government": "landmark", "Police": "shield", "Health": "medical",
             "Education": "book", "International": "globe"}

    name = models.CharField(max_length=150)
    category = models.CharField(max_length=20, choices=[(c, c) for c in CATEGORIES])
    location = models.CharField(max_length=150)
    services = models.CharField(max_length=250, help_text="Comma-separated list")
    rating = models.DecimalField(max_digits=2, decimal_places=1, default=4.5)
    verified = models.BooleanField(default=True)
    description = models.TextField()
    phone = models.CharField(max_length=30)
    email = models.EmailField()
    website = models.URLField(blank=True)
    staff_count = models.PositiveIntegerField(default=10)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name

    @property
    def icon(self):
        return self.ICONS.get(self.category, "building")

    @property
    def services_list(self):
        return [s.strip() for s in self.services.split(",") if s.strip()]


def generate_case_ref():
    year = timezone.now().year
    return f"CSC-{year}-{random.randint(1000, 9999)}"


class Case(models.Model):
    """A report submitted through the 'Report a Case' form (or the dashboard)."""

    TYPES = [
        ("missing", "Missing Child"),
        ("abuse", "Abuse"),
        ("neglect", "Neglect"),
        ("vulnerable", "Vulnerable Family"),
        ("medical", "Medical Emergency"),
        ("trafficking", "Trafficking"),
        ("labor", "Child Labor"),
        ("street", "Street Child"),
        ("adoption", "Adoption"),
        ("talent", "Talent Support"),
    ]
    STATUSES = [
        ("Active", "Active"),
        ("In Progress", "In Progress"),
        ("Under Review", "Under Review"),
        ("Resolved", "Resolved"),
    ]
    RELATIONS = [("Father", "Father"), ("Mother", "Mother"), ("Guardian", "Guardian"), ("Relative", "Relative")]

    reference = models.CharField(max_length=20, unique=True, default=generate_case_ref)
    case_type = models.CharField(max_length=20, choices=TYPES)
    status = models.CharField(max_length=20, choices=STATUSES, default="Under Review")
    urgency = models.CharField(max_length=10, choices=PRIORITIES, default="High")

    # Child information
    child_name = models.CharField(max_length=120)
    child_age = models.PositiveSmallIntegerField()
    child_gender = models.CharField(max_length=10, choices=GENDERS)
    child_description = models.TextField(blank=True)
    parent_name = models.CharField(max_length=120, blank=True)
    parent_phone = models.CharField(max_length=30, blank=True)
    parent_relation = models.CharField(max_length=20, choices=RELATIONS, blank=True)

    # Reporter information
    anonymous = models.BooleanField(default=False)
    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="cases")
    reporter_name = models.CharField(max_length=120, blank=True)
    reporter_phone = models.CharField(max_length=30, blank=True)
    reporter_email = models.EmailField(blank=True)

    # Incident
    incident_date = models.DateField(null=True, blank=True)
    location = models.CharField(max_length=200)
    province = models.CharField(max_length=20, choices=PROVINCES, blank=True)
    description = models.TextField()

    assigned_to = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.reference} – {self.get_case_type_display()}"

    @property
    def display_name(self):
        return "Anonymous" if self.anonymous and not self.child_name else self.child_name


class CaseAttachment(models.Model):
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name="attachments")
    file = models.FileField(upload_to="case_files/%Y/%m/")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.file.name


class Notification(models.Model):
    """If user is empty the notification is shown to everyone (a public alert)."""

    TYPES = [("alert", "Alert"), ("info", "Info"), ("success", "Resolved")]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=150)
    body = models.TextField()
    kind = models.CharField(max_length=10, choices=TYPES, default="info")
    read_by = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="read_notifications")
    dismissed_by = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="dismissed_notifications")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class Message(models.Model):
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_messages")
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="received_messages")
    body = models.TextField()
    read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.sender} → {self.recipient}"


class Subscriber(models.Model):
    email = models.EmailField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.email


class Testimonial(models.Model):
    name = models.CharField(max_length=120)
    role = models.CharField(max_length=120)
    text = models.TextField()
    avatar_url = models.URLField(blank=True)

    def __str__(self):
        return self.name
