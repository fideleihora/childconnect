from django.db.models import Q

from .models import Notification

NAV_ITEMS = [
    # (label, url name, icon)
    ("Home", "home", "home"),
    ("Missing Children", "missing_children", "search"),
    ("Vulnerable Families", "families", "users"),
    ("Talented Children", "talents", "award"),
    ("Organizations", "organizations", "building"),
    ("Report a Case", "report_case", "file-text"),
    ("Dashboard", "dashboard", "grid"),
]
# Only shown to administrators and verified organizations
RESTRICTED_PAGES = {"families", "talents"}

PAGE_TITLES = {name: label for label, name, icon in NAV_ITEMS}
PAGE_TITLES["home"] = "ChildSafeConnect"

EMERGENCY_CONTACTS = [
    ("Child Helpline", "116"),
    ("Police Emergency", "112"),
    ("Child Protection", "+250 788 311 101"),
    ("Social Services", "+250 252 586 000"),
]


def visible_notifications(user):
    """Public alerts plus the user's own notifications, minus dismissed ones."""
    if user.is_authenticated:
        return Notification.objects.filter(Q(user__isnull=True) | Q(user=user)).exclude(dismissed_by=user)
    return Notification.objects.filter(user__isnull=True)


def site_context(request):
    match = getattr(request, "resolver_match", None)
    url_name = match.url_name if match else ""
    user = request.user
    unread = 0
    if user.is_authenticated:
        unread = visible_notifications(user).exclude(read_by=user).count()
    profile = getattr(user, "profile", None) if user.is_authenticated else None
    can_view_records = profile.can_view_records if profile else user.is_staff
    return {
        "nav_items": [item for item in NAV_ITEMS if can_view_records or item[1] not in RESTRICTED_PAGES],
        "can_view_records": can_view_records,
        "current_page": url_name,
        "page_title": PAGE_TITLES.get(url_name, "ChildSafeConnect"),
        "emergency_contacts": EMERGENCY_CONTACTS,
        "notif_unread": unread,
        "user_role": profile.role_label if profile else ("Administrator" if user.is_authenticated and user.is_superuser else "Member"),
    }
