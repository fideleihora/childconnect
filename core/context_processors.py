from django.db.models import Q

from .models import Notification

NAV_ITEMS = [
    ("Home", "home"),
    ("Missing Children", "missing_children"),
    ("Vulnerable Families", "families"),
    ("Talented Children", "talents"),
    ("Organizations", "organizations"),
    ("Report a Case", "report_case"),
    ("Dashboard", "dashboard"),
]

PAGE_TITLES = {name: label for label, name in NAV_ITEMS}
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
    return {
        "nav_items": NAV_ITEMS,
        "current_page": url_name,
        "page_title": PAGE_TITLES.get(url_name, "ChildSafeConnect"),
        "emergency_contacts": EMERGENCY_CONTACTS,
        "notif_unread": unread,
        "user_role": profile.role if profile else ("Administrator" if user.is_authenticated and user.is_superuser else "Member"),
    }
