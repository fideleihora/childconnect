import datetime
import json
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Count, Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.timesince import timesince
from django.views.decorators.http import require_POST

from .chatbot import get_bot_reply
from .context_processors import RESTRICTED_PAGES, visible_notifications
from .forms import (
    CaseReportForm, DonationForm, LoginForm, MessageForm, ProfileForm, RegisterForm,
    SightingForm, SponsorshipForm, VolunteerForm, validate_uploads,
)
from .models import (
    Case, CaseAttachment, Donation, Family, Message, MissingChild, Notification,
    Organization, Profile, Sighting, Sponsorship, Subscriber, TalentedChild,
    Testimonial, VolunteerApplication,
)

# ---------------------------------------------------------------- helpers

def _form_errors_to_messages(request, form):
    for field, errs in form.errors.items():
        for e in errs:
            label = form.fields[field].label if field in form.fields else ""
            messages.error(request, f"{label}: {e}" if label and field != "__all__" else e)


def _safe_next(request, default):
    nxt = request.POST.get("next") or request.GET.get("next")
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return nxt
    return default


def get_profile(user):
    profile, _ = Profile.objects.get_or_create(
        user=user, defaults={"role": "Administrator" if user.is_superuser else "Community Member"}
    )
    return profile


def records_access_required(view):
    """Only administrators and verified organizations may open the page."""
    @wraps(view)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not get_profile(request.user).can_view_records:
            return render(request, "core/restricted.html", status=403)
        return view(request, *args, **kwargs)
    return wrapper


# ---------------------------------------------------------------- public pages

def home(request):
    stats = [
        {"label": "Children Helped", "target": 15000, "suffix": "+"},
        {"label": "Partner Organizations", "target": 312, "suffix": ""},
        {"label": "Districts Covered", "target": 30, "suffix": "/30"},
        {"label": "Hotline", "target": 24, "suffix": "/7"},
    ]
    allowed = request.user.is_authenticated and get_profile(request.user).can_view_records
    report = reverse("report_case")
    # Visitors can still ask for help; only authorized accounts can open the records
    if allowed:
        family_link = ("View Families", reverse("families"))
        talent_link = ("View Children", reverse("talents"))
    else:
        family_link = ("Request Support", report + "?type=vulnerable")
        talent_link = ("Refer a Child", report + "?type=talent")
    services = [
        ("search", "Missing Children", "Report missing children with photos, location and physical description for rapid coordinated response.", "Search the Registry", reverse("missing_children")),
        ("users", "Vulnerable Families", "Connect struggling families with emergency food, shelter, medical and educational assistance.", *family_link),
        ("award", "Talented Children", "Identify gifted children and connect them with sponsors, mentors and educational opportunities.", *talent_link),
        ("file-text", "Report a Case", "Securely submit abuse, neglect, trafficking or emergency reports with optional anonymity.", "Submit Report", report),
        ("building", "Organizations", "Find and contact verified child protection organizations across all 30 Rwandan districts.", "Find Organizations", reverse("organizations")),
        ("grid", "Case Dashboard", "Track case progress, manage reports and view analytics for social workers and coordinators.", "Open Dashboard", reverse("dashboard")),
    ]
    steps = [
        ("01", "Create Account", "Register in 60 seconds. All roles supported — community member to social worker."),
        ("02", "Submit Report", "Fill the secure form. Anonymous reporting available for sensitive cases."),
        ("03", "Verification", "Our trained team confirms details and assesses priority within hours."),
        ("04", "Case Assignment", "Routed to the correct authority — police, NGO or social services."),
        ("05", "Active Response", "Assigned team investigates and coordinates with partner agencies in real time."),
        ("06", "Resolution", "Child is safe. Family is supported. Case is documented and closed officially."),
    ]
    roles = [
        ("user", "Parent / Guardian", ["Report missing child", "Request family support", "Track case status"]),
        ("users", "Community Member", ["Report incidents", "Share sighting info", "Volunteer locally"]),
        ("clipboard", "Social Worker", ["Verify & manage cases", "Coordinate with families", "Assign services"]),
        ("shield", "Police Officer", ["Receive live alerts", "Investigate cases", "Coordinate rescue"]),
        ("building", "NGO Partner", ["Offer programs", "Manage donations", "Publish opportunities"]),
        ("award", "Talent Sponsor", ["Work with partner organizations", "Support education", "Refer gifted children"]),
    ]
    return render(request, "core/home.html", {
        "stats": stats, "services": services, "steps": steps, "roles": roles,
        "testimonials": Testimonial.objects.all(),
    })


@require_POST
def subscribe(request):
    email = (request.POST.get("email") or "").strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        messages.error(request, "Please enter a valid email address.")
    else:
        _, created = Subscriber.objects.get_or_create(email=email)
        messages.success(request, "Subscribed! You'll receive missing child alerts." if created else "You're already subscribed.")
    return redirect(_safe_next(request, reverse("home")) + "#alerts")


def missing_children(request):
    q = request.GET.get("q", "").strip()
    gender = request.GET.get("gender", "All")
    status = request.GET.get("status", "All")
    base = MissingChild.objects.filter(is_published=True)
    children = base
    if q:
        children = children.filter(Q(name__icontains=q) | Q(location__icontains=q))
    if gender in ("Male", "Female"):
        children = children.filter(gender=gender)
    if status in dict(MissingChild.STATUSES):
        children = children.filter(status=status)
    return render(request, "core/missing_children.html", {
        "children": children, "total": base.count(), "q": q, "gender": gender, "status": status,
        "statuses": [s for s, _ in MissingChild.STATUSES],
    })


@require_POST
def report_sighting(request, pk):
    child = get_object_or_404(MissingChild, pk=pk, is_published=True)
    form = SightingForm(request.POST)
    if form.is_valid():
        sighting = form.save(commit=False)
        sighting.child = child
        sighting.save()
        Notification.objects.create(
            title=f"New sighting: {child.name}",
            body=f"A sighting was reported at {sighting.location}. Police and social workers have been alerted.",
            kind="alert",
        )
        messages.success(request, "Sighting reported to authorities. Thank you!")
    else:
        _form_errors_to_messages(request, form)
    return redirect(reverse("missing_children") + f"#child-{child.pk}")


@records_access_required
def families(request):
    active_needs = [n for n in request.GET.getlist("need") if n in Family.NEEDS]
    priority = request.GET.get("priority", "All")
    qs = Family.objects.all()
    if active_needs:
        cond = Q()
        for n in active_needs:
            cond |= Q(needs__icontains=n)
        qs = qs.filter(cond)
    if priority in ("Critical", "High", "Medium", "Low"):
        qs = qs.filter(priority=priority)
    return render(request, "core/families.html", {
        "families": qs, "needs_list": Family.NEEDS, "active_needs": active_needs, "priority": priority,
        "priorities": ["All", "Critical", "High", "Medium"],
        "amounts": [2000, 5000, 10000, 20000, 50000, 100000],
    })


@records_access_required
@require_POST
def donate(request, pk):
    family = get_object_or_404(Family, pk=pk)
    form = DonationForm(request.POST)
    if form.is_valid():
        donation = form.save(commit=False)
        donation.family = family
        donation.donor = request.user
        donation.save()
        messages.success(request, f"RWF {donation.amount:,} donated to {family.name}. Thank you!")
    else:
        _form_errors_to_messages(request, form)
    return redirect("families")


@records_access_required
@require_POST
def volunteer(request, pk):
    family = get_object_or_404(Family, pk=pk)
    form = VolunteerForm(request.POST)
    if form.is_valid():
        app = form.save(commit=False)
        app.family = family
        app.save()
        messages.success(request, f"Volunteer request sent for {family.name}!")
    else:
        messages.error(request, "Please fill your name and phone.")
    return redirect("families")


@records_access_required
def talents(request):
    category = request.GET.get("category", "All")
    qs = TalentedChild.objects.all()
    if category in TalentedChild.CATEGORIES:
        qs = qs.filter(category=category)
    return render(request, "core/talents.html", {
        "talents": qs, "category": category, "categories": ["All"] + TalentedChild.CATEGORIES,
        "amounts": [5000, 10000, 25000, 50000, 100000, 200000],
    })


@records_access_required
@require_POST
def sponsor(request, pk):
    child = get_object_or_404(TalentedChild, pk=pk)
    form = SponsorshipForm(request.POST)
    if form.is_valid():
        s = form.save(commit=False)
        s.child = child
        s.sponsor = request.user
        s.save()
        period = "/month" if s.frequency == "monthly" else " one-time"
        messages.success(request, f"You are sponsoring {child.name} with RWF {s.amount:,}{period}. Thank you!")
    else:
        _form_errors_to_messages(request, form)
    return redirect("talents")


def organizations(request):
    category = request.GET.get("category", "All")
    q = request.GET.get("q", "").strip()
    qs = Organization.objects.all()
    if category in Organization.CATEGORIES:
        qs = qs.filter(category=category)
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(description__icontains=q) | Q(services__icontains=q) | Q(location__icontains=q))
    return render(request, "core/organizations.html", {
        "orgs": qs, "category": category, "q": q,
        "categories": ["All"] + Organization.CATEGORIES,
    })


# ---------------------------------------------------------------- report a case

def report_case(request):
    if request.method == "POST":
        form = CaseReportForm(request.POST)
        files = request.FILES.getlist("attachments")
        upload_errors = validate_uploads(files)
        if form.is_valid() and not upload_errors:
            case = form.save(commit=False)
            if request.user.is_authenticated:
                case.reporter = request.user
            case.status = "Under Review"
            case.save()
            for f in files:
                CaseAttachment.objects.create(case=case, file=f)
            if case.case_type == "missing":
                # Added to the registry but hidden until staff verify it in the admin
                MissingChild.objects.create(
                    name=case.child_name, age=case.child_age, gender=case.child_gender,
                    date_missing=case.incident_date or timezone.localdate(), location=case.location,
                    province=case.province, description=case.child_description or case.description,
                    status="Missing", is_published=False,
                )
            if request.user.is_authenticated:
                Notification.objects.create(
                    user=request.user, kind="success", title="Report Submitted Successfully",
                    body=f"Your case report {case.reference} has been submitted and will be assigned to a social worker.",
                )
            request.session["last_case_ref"] = case.reference
            return redirect("report_success")
        for e in upload_errors:
            messages.error(request, e)
        if form.errors:
            messages.error(request, "Please correct the highlighted fields.")
    else:
        initial = {"urgency": "High"}
        if request.user.is_authenticated:
            u = request.user
            initial.update({
                "reporter_name": u.get_full_name(), "reporter_email": u.email,
                "reporter_phone": getattr(getattr(u, "profile", None), "phone", ""),
            })
        if request.GET.get("type") in dict(Case.TYPES):
            initial["case_type"] = request.GET["type"]
        form = CaseReportForm(initial=initial)

    icons = {
        "missing": "search", "abuse": "alert", "neglect": "user-x", "vulnerable": "users", "medical": "medical",
        "trafficking": "ban", "labor": "briefcase", "street": "map-pin", "adoption": "heart", "talent": "award",
    }
    case_types = [(key, label, icons[key]) for key, label in Case.TYPES]
    return render(request, "core/report_case.html", {
        "form": form, "case_types": case_types,
        "step_labels": ["Case Type", "Child Info", "Your Info", "Incident", "Review"],
    })


def report_success(request):
    ref = request.session.get("last_case_ref")
    if not ref:
        return redirect("report_case")
    return render(request, "core/report_success.html", {"case_ref": ref})


# ---------------------------------------------------------------- authentication

def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = LoginForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.user)
        get_profile(form.user)
        messages.success(request, f"Welcome back, {form.user.first_name or form.user.username}!")
        return redirect(_safe_next(request, reverse("dashboard")))
    return render(request, "registration/login.html", {"form": form, "next": request.GET.get("next", "")})


def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        Notification.objects.create(
            user=user, kind="info", title="Welcome to ChildSafeConnect",
            body="Your account is ready. You can now report cases, track their status and receive alerts.",
        )
        if user.profile.awaiting_approval:
            for admin_user in User.objects.filter(is_staff=True, is_active=True):
                Notification.objects.create(
                    user=admin_user, kind="alert", title="Account waiting for approval",
                    body=f"{user.get_full_name()} ({user.email}) registered as {user.profile.role}. Verify them, then tick Approved under Profiles in the admin panel.",
                )
        messages.success(request, f"Welcome, {user.first_name}! Your account has been created.")
        return redirect(_safe_next(request, reverse("dashboard")))
    return render(request, "registration/register.html", {"form": form})


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("home")


# ---------------------------------------------------------------- dashboard

# (icon, label, tab)
SIDEBAR = [
    ("grid", "Overview", "overview"), ("clipboard", "My Reports", "reports"), ("folder", "Cases", "cases"),
    ("search", "Missing Children", "children"), ("users", "Families", "families"), ("building", "Organizations", "organizations"),
    ("award", "Talents", "talents"), ("message", "Messages", "messages"), ("bell", "Notifications", "notifications"),
    ("chart", "Analytics", "analytics"), ("settings", "Settings", "settings"),
]


def _pct_change(current, previous):
    if not previous:
        return None
    return round((current - previous) * 100 / previous)


def _monthly_series(cases, months=6):
    today = timezone.localdate()
    keys = []
    y, m = today.year, today.month
    for _ in range(months):
        keys.append((y, m))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    keys.reverse()
    buckets = {k: {"cases": 0, "resolved": 0} for k in keys}
    start = datetime.date(keys[0][0], keys[0][1], 1)
    for created, status in cases.filter(created_at__date__gte=start).values_list("created_at", "status"):
        local = timezone.localtime(created)
        k = (local.year, local.month)
        if k in buckets:
            buckets[k]["cases"] += 1
            if status == "Resolved":
                buckets[k]["resolved"] += 1
    peak = max([b["cases"] for b in buckets.values()] + [1])
    return [{
        "month": datetime.date(k[0], k[1], 1).strftime("%b"),
        "cases": b["cases"], "resolved": b["resolved"],
        "cases_pct": round(b["cases"] * 100 / peak), "resolved_pct": round(b["resolved"] * 100 / peak),
    } for k, b in buckets.items()]


@login_required
def dashboard(request):
    user = request.user
    profile = get_profile(user)
    tab = request.GET.get("tab", "overview")
    sidebar = [t for t in SIDEBAR if profile.can_view_records or t[2] not in RESTRICTED_PAGES]
    if tab not in {t[2] for t in sidebar}:
        tab = "overview"

    all_cases = Case.objects.all()
    visible_cases = all_cases if profile.can_manage_cases else all_cases.filter(reporter=user)
    now = timezone.now()
    last30 = all_cases.filter(created_at__gte=now - datetime.timedelta(days=30))
    prev30 = all_cases.filter(created_at__lt=now - datetime.timedelta(days=30), created_at__gte=now - datetime.timedelta(days=60))

    ctx = {
        "tab": tab, "sidebar": sidebar, "profile": profile,
        "active_label": next(t for t in sidebar if t[2] == tab),
        "can_manage": profile.can_manage_cases,
        "unread_messages": user.received_messages.filter(read=False).count(),
        "today": timezone.localdate(),
        "case_types": Case.TYPES, "provinces": [p for p, _ in Case._meta.get_field("province").choices],
    }

    if tab == "overview":
        total, resolved = all_cases.count(), all_cases.filter(status="Resolved").count()
        ctx["stat_cards"] = [
            {"label": "Total Cases", "value": total, "change": _pct_change(last30.count(), prev30.count()), "icon": "folder", "cls": "blue"},
            {"label": "Resolved", "value": resolved, "change": _pct_change(last30.filter(status="Resolved").count(), prev30.filter(status="Resolved").count()), "icon": "check-circle", "cls": "green"},
            {"label": "Missing Children", "value": MissingChild.objects.filter(is_published=True).exclude(status="Found Safe").count(), "change": None, "icon": "search", "cls": "red"},
            {"label": "Active Investigations", "value": all_cases.filter(status__in=["Active", "In Progress"]).count(), "change": None, "icon": "clock", "cls": "amber"},
            {"label": "Organizations", "value": Organization.objects.count(), "change": None, "icon": "building", "cls": "navy"},
            {"label": "Volunteers", "value": VolunteerApplication.objects.count(), "change": None, "icon": "users", "cls": "green"},
        ]
        ctx["monthly"] = _monthly_series(all_cases)
        ctx["recent_cases"] = visible_cases[:5]

    if tab in ("overview", "analytics"):
        rows = all_cases.exclude(province="").values("province").annotate(n=Count("id"), r=Count("id", filter=Q(status="Resolved"))).order_by("-n")
        peak = max([r["n"] for r in rows] + [1])
        ctx["province_rows"] = [{"province": r["province"], "cases": r["n"], "bar": round(r["n"] * 100 / peak), "rate": round(r["r"] * 100 / r["n"]) if r["n"] else 0} for r in rows]

    if tab == "analytics":
        total = all_cases.count() or 1
        mc = MissingChild.objects.filter(is_published=True)
        found = mc.filter(status="Found Safe").count()
        ctx["analytics"] = [
            {"label": "Case Resolution Rate", "value": f"{all_cases.filter(status='Resolved').count() * 100 / total:.1f}%", "sub": "All cases on the platform", "color": "#1D4ED8"},
            {"label": "Children Found Safe", "value": f"{found} of {mc.count()}", "sub": "Missing children registry", "color": "#047857"},
            {"label": "Donations Received", "value": f"RWF {Donation.objects.aggregate(s=Sum('amount'))['s'] or 0:,}", "sub": f"{Donation.objects.count()} donations", "color": "#D97706"},
            {"label": "Sponsorships", "value": f"RWF {Sponsorship.objects.aggregate(s=Sum('amount'))['s'] or 0:,}", "sub": f"{Sponsorship.objects.count()} sponsors", "color": "#6D28D9"},
            {"label": "Registered Social Workers", "value": Profile.objects.filter(role="Social Worker").count(), "sub": "Active accounts", "color": "#0E7490"},
            {"label": "Sightings Reported", "value": Sighting.objects.count(), "sub": "From the community", "color": "#B91C1C"},
        ]
        ctx["type_rows"] = [{"label": dict(Case.TYPES)[r["case_type"]], "n": r["n"]} for r in all_cases.values("case_type").annotate(n=Count("id")).order_by("-n")]
        peak = max([r["n"] for r in ctx["type_rows"]] + [1])
        for r in ctx["type_rows"]:
            r["bar"] = round(r["n"] * 100 / peak)

    if tab == "reports":
        ctx["my_reports"] = all_cases.filter(reporter=user)

    if tab == "cases":
        case_filter = request.GET.get("status", "All")
        qs = visible_cases
        if case_filter in dict(Case.STATUSES):
            qs = qs.filter(status=case_filter)
        q = request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(Q(reference__icontains=q) | Q(child_name__icontains=q) | Q(location__icontains=q))
        ctx.update({"cases": qs[:100], "case_filter": case_filter, "q": q, "case_count": qs.count(),
                    "statuses": ["All"] + [s for s, _ in Case.STATUSES]})

    if tab == "children":
        ctx["registry"] = MissingChild.objects.all() if profile.can_manage_cases else MissingChild.objects.filter(is_published=True)

    if tab == "families":
        ctx["family_list"] = Family.objects.annotate(donated=Sum("donations__amount"), vol=Count("volunteers", distinct=True))

    if tab == "organizations":
        ctx["org_list"] = Organization.objects.all()

    if tab == "talents":
        ctx["talent_list"] = TalentedChild.objects.annotate(sponsored=Sum("sponsorships__amount"))

    if tab == "messages":
        inbox = user.received_messages.select_related("sender", "sender__profile")
        ctx["inbox"] = inbox
        ctx["sent"] = user.sent_messages.select_related("recipient")[:20]
        ctx["message_form"] = MessageForm(user=user)

    if tab == "notifications":
        notifs = visible_notifications(user)
        read_ids = set(user.read_notifications.values_list("id", flat=True))
        ctx["notif_list"] = [{"obj": n, "read": n.id in read_ids} for n in notifs]

    if tab == "settings":
        ctx["profile_form"] = ProfileForm(initial={
            "name": user.get_full_name(), "phone": profile.phone,
            "email_alerts": profile.email_alerts, "sms_alerts": profile.sms_alerts,
        })

    # mark messages read when the inbox is opened
    response = render(request, "core/dashboard.html", ctx)
    if tab == "messages":
        user.received_messages.filter(read=False).update(read=True)
    return response


@login_required
@require_POST
def dashboard_new_case(request):
    """Quick report from the dashboard modal."""
    form = CaseReportForm(request.POST)
    if form.is_valid():
        case = form.save(commit=False)
        case.reporter = request.user
        case.save()
        messages.success(request, f"Report submitted! Case ID: {case.reference}")
    else:
        _form_errors_to_messages(request, form)
    return redirect(_safe_next(request, reverse("dashboard")))


@login_required
@require_POST
def update_case(request, pk):
    case = get_object_or_404(Case, pk=pk)
    if not get_profile(request.user).can_manage_cases:
        messages.error(request, "Only approved social workers, police officers and administrators can update cases.")
        return redirect(reverse("dashboard") + "?tab=cases")
    status = request.POST.get("status")
    if status in dict(Case.STATUSES):
        old = case.status
        case.status = status
        case.assigned_to = request.POST.get("assigned_to", case.assigned_to)[:120]
        case.save()
        if case.reporter and old != status:
            Notification.objects.create(
                user=case.reporter, kind="success" if status == "Resolved" else "info",
                title=f"Case {case.reference} updated", body=f"Status changed from {old} to {status}.",
            )
        messages.success(request, f"{case.reference} updated to {status}.")
    return redirect(_safe_next(request, reverse("dashboard") + "?tab=cases"))


@login_required
@require_POST
def send_message(request):
    form = MessageForm(request.POST, user=request.user)
    if form.is_valid():
        msg = form.save(commit=False)
        msg.sender = request.user
        msg.save()
        Notification.objects.create(user=msg.recipient, kind="info", title=f"Message from {request.user.get_full_name() or request.user.username}", body=msg.body[:180])
        messages.success(request, "Message sent.")
    else:
        _form_errors_to_messages(request, form)
    return redirect(reverse("dashboard") + "?tab=messages")


@login_required
@require_POST
def save_settings(request):
    form = ProfileForm(request.POST)
    if form.is_valid():
        u, p = request.user, get_profile(request.user)
        parts = form.cleaned_data["name"].strip().split(" ", 1)
        u.first_name, u.last_name = parts[0], parts[1] if len(parts) > 1 else ""
        u.save()
        p.phone = form.cleaned_data["phone"]
        p.email_alerts = form.cleaned_data["email_alerts"]
        p.sms_alerts = form.cleaned_data["sms_alerts"]
        p.save()
        messages.success(request, "Settings saved!")
    else:
        _form_errors_to_messages(request, form)
    return redirect(reverse("dashboard") + "?tab=settings")


# ---------------------------------------------------------------- JSON APIs (used by main.js)

@require_POST
def api_chat(request):
    try:
        text = json.loads(request.body.decode() or "{}").get("message", "")
    except (ValueError, UnicodeDecodeError):
        text = ""
    text = str(text)[:500].strip()
    if not text:
        return JsonResponse({"error": "Empty message"}, status=400)
    return JsonResponse({"reply": get_bot_reply(text), "time": timezone.localtime().strftime("%H:%M")})


def api_notifications(request):
    user = request.user
    notifs = visible_notifications(user)[:30]
    read_ids = set(user.read_notifications.values_list("id", flat=True)) if user.is_authenticated else set()
    data = [{
        "id": n.id, "title": n.title, "body": n.body, "kind": n.kind, "label": n.get_kind_display(),
        "time": "just now" if (timezone.now() - n.created_at).total_seconds() < 60 else timesince(n.created_at).split(",")[0] + " ago",
        "unread": n.id not in read_ids,
    } for n in notifs]
    return JsonResponse({"notifications": data, "authenticated": user.is_authenticated})


@require_POST
def api_notification_action(request):
    if not request.user.is_authenticated:
        return JsonResponse({"ok": True, "stored": False})
    try:
        payload = json.loads(request.body.decode() or "{}")
    except ValueError:
        payload = {}
    action, nid = payload.get("action"), payload.get("id")
    qs = visible_notifications(request.user)
    if action == "read_all":
        request.user.read_notifications.add(*qs)
    elif action in ("read", "dismiss") and nid:
        n = qs.filter(pk=nid).first()
        if n:
            (n.read_by if action == "read" else n.dismissed_by).add(request.user)
    return JsonResponse({"ok": True, "stored": True})
