"""Run with:  python manage.py test"""
import json

from django.contrib.auth.models import User
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import (
    Case, CaseAttachment, Donation, Family, Message, MissingChild, Notification,
    Organization, Profile, Sighting, Sponsorship, Subscriber, TalentedChild, VolunteerApplication,
)

REPORT = {
    "case_type": "missing", "child_name": "Test Child", "child_age": "9", "child_gender": "Female",
    "child_description": "Blue dress", "parent_name": "Parent", "parent_phone": "0788000000",
    "parent_relation": "Mother", "reporter_name": "Reporter", "reporter_phone": "0788111111",
    "reporter_email": "r@example.com", "incident_date": "2026-01-10", "urgency": "Critical",
    "location": "Kigali, Gasabo", "province": "Kigali City", "description": "Did not come home.",
}


def make_user(email="sw@example.com", role="Social Worker", password="secret123", approved=True):
    user = User.objects.create_user(username=email, email=email, password=password, first_name="Sarah")
    Profile.objects.create(user=user, role=role, approved=approved)
    return user


@override_settings(MEDIA_ROOT="/tmp/csc-test-media")
class PublicPagesTests(TestCase):
    def test_pages_load_with_seed_data(self):
        for name in ["home", "missing_children", "organizations", "report_case", "login", "register", "password_reset"]:
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 200, name)
        self.assertContains(self.client.get(reverse("missing_children")), "Claudine Mukamana")
        self.assertContains(self.client.get(reverse("organizations")), "UNICEF Rwanda")

    def test_filters(self):
        r = self.client.get(reverse("missing_children"), {"status": "Found Safe"})
        self.assertEqual(len(r.context["children"]), 2)
        r = self.client.get(reverse("missing_children"), {"q": "rubavu"})
        self.assertEqual(len(r.context["children"]), 1)
        self.client.force_login(make_user(role="Administrator"))
        r = self.client.get(reverse("families"), {"need": ["Shelter"], "priority": "Critical"})
        self.assertEqual([f.name for f in r.context["families"]], ["Niyonzima Family"])
        r = self.client.get(reverse("talents"), {"category": "Coding"})
        self.assertEqual(len(r.context["talents"]), 1)
        r = self.client.get(reverse("organizations"), {"category": "Police"})
        self.assertEqual(len(r.context["orgs"]), 1)

    def test_dashboard_requires_login(self):
        r = self.client.get(reverse("dashboard"))
        self.assertRedirects(r, reverse("login") + "?next=" + reverse("dashboard"))

    def test_subscribe(self):
        self.client.post(reverse("subscribe"), {"email": "a@b.rw"})
        self.assertTrue(Subscriber.objects.filter(email="a@b.rw").exists())

    def test_sighting_donation_volunteer_sponsor(self):
        child = MissingChild.objects.first()
        self.client.post(reverse("report_sighting", args=[child.pk]), {"location": "Nyabugogo"})
        self.assertEqual(Sighting.objects.count(), 1)

        self.client.force_login(make_user(role="Administrator"))
        fam = Family.objects.first()
        self.client.post(reverse("donate", args=[fam.pk]), {"amount": "100"})  # below minimum
        self.assertEqual(Donation.objects.count(), 0)
        self.client.post(reverse("donate", args=[fam.pk]), {"amount": "5000", "message": "Stay strong"})
        self.assertEqual(Donation.objects.get().amount, 5000)

        self.client.post(reverse("volunteer", args=[fam.pk]), {"name": "Ana", "phone": "0788"})
        self.assertEqual(VolunteerApplication.objects.count(), 1)

        t = TalentedChild.objects.first()
        self.client.post(reverse("sponsor", args=[t.pk]), {"amount": "25000", "frequency": "monthly"})
        self.assertEqual(Sponsorship.objects.get().frequency, "monthly")

    def test_report_case_with_attachment(self):
        data = dict(REPORT, attachments=SimpleUploadedFile("photo.jpg", b"fakeimage", content_type="image/jpeg"))
        r = self.client.post(reverse("report_case"), data)
        self.assertRedirects(r, reverse("report_success"))
        case = Case.objects.get(child_name="Test Child")
        self.assertEqual(case.attachments.count(), 1)
        self.assertEqual(case.status, "Under Review")
        # missing-child reports are added to the registry but hidden until verified
        mc = MissingChild.objects.get(name="Test Child")
        self.assertFalse(mc.is_published)
        self.assertNotContains(self.client.get(reverse("missing_children")), "Test Child")
        self.assertContains(self.client.get(reverse("report_success")), case.reference)

    def test_report_case_validation(self):
        r = self.client.post(reverse("report_case"), dict(REPORT, reporter_name="", child_age="25"))
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.context["form"].errors.get("reporter_name"))
        self.assertTrue(r.context["form"].errors.get("child_age"))
        # anonymous reports don't need reporter details
        r = self.client.post(reverse("report_case"), dict(REPORT, anonymous="on", reporter_name="", reporter_phone=""))
        self.assertRedirects(r, reverse("report_success"))

    def test_bad_upload_rejected(self):
        data = dict(REPORT, attachments=SimpleUploadedFile("virus.exe", b"x"))
        r = self.client.post(reverse("report_case"), data)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(CaseAttachment.objects.count(), 0)

    def test_chat_api(self):
        r = self.client.post(reverse("api_chat"), json.dumps({"message": "How do I report abuse?"}), content_type="application/json")
        self.assertIn("report", r.json()["reply"].lower())
        r = self.client.post(reverse("api_chat"), json.dumps({"message": "find a child"}), content_type="application/json")
        self.assertNotIn("How can I assist", r.json()["reply"])  # "hi" inside "child" must not match

    def test_notifications_api_anonymous(self):
        r = self.client.get(reverse("api_notifications"))
        self.assertGreaterEqual(len(r.json()["notifications"]), 1)


class RestrictedRecordsTests(TestCase):
    """Vulnerable families and talented children: administrators and verified organizations only."""

    def can_open(self):
        return [self.client.get(reverse(n)).status_code == 200 for n in ("families", "talents")]

    def test_visitors_are_sent_to_login(self):
        for name in ("families", "talents"):
            self.assertRedirects(self.client.get(reverse(name)), reverse("login") + "?next=" + reverse(name))
        self.assertNotContains(self.client.get(reverse("home")), reverse("families"))
        self.assertNotContains(self.client.get(reverse("home")), reverse("talents"))

    def test_choosing_a_role_is_not_enough(self):
        for i, role in enumerate(["NGO Staff", "Talent Sponsor", "Social Worker", "Community Member"]):
            self.client.force_login(make_user(f"u{i}@example.com", role))
            r = self.client.get(reverse("families"))
            self.assertEqual(r.status_code, 403, role)
            self.assertNotContains(r, "Uwimana Family", status_code=403)
            self.assertEqual(self.client.get(reverse("talents")).status_code, 403, role)
            for tab in ("families", "talents"):
                self.assertEqual(self.client.get(reverse("dashboard"), {"tab": tab}).context["tab"], "overview")

    def test_forms_are_blocked_too(self):
        fam, child = Family.objects.first(), TalentedChild.objects.first()
        posts = [("donate", fam.pk, {"amount": "5000"}), ("volunteer", fam.pk, {"name": "A", "phone": "1"}),
                 ("sponsor", child.pk, {"amount": "5000", "frequency": "once"})]
        for name, pk, data in posts:
            self.assertEqual(self.client.post(reverse(name, args=[pk]), data).status_code, 302)
        self.client.force_login(make_user(role="NGO Staff"))
        for name, pk, data in posts:
            self.assertEqual(self.client.post(reverse(name, args=[pk]), data).status_code, 403)
        self.assertEqual(Donation.objects.count() + VolunteerApplication.objects.count() + Sponsorship.objects.count(), 0)

    def test_registration_cannot_set_organization(self):
        self.client.post(reverse("register"), {
            "name": "X Y", "email": "x@x.rw", "role": "NGO Staff", "password": "secret123", "confirm": "secret123",
            "organization": Organization.objects.first().pk,
        })
        self.assertIsNone(Profile.objects.get(user__email="x@x.rw").organization)

    def test_verified_organization_and_admin_have_access(self):
        user = make_user(role="NGO Staff")
        org = Organization.objects.first()
        Profile.objects.filter(user=user).update(organization=org)
        self.client.force_login(user)
        self.assertEqual(self.can_open(), [True, True])
        for tab in ("families", "talents"):
            self.assertEqual(self.client.get(reverse("dashboard"), {"tab": tab}).context["tab"], tab)

        org.verified = False  # removing verification removes access
        org.save()
        self.assertEqual(self.can_open(), [False, False])

        self.client.force_login(User.objects.create_superuser("boss@example.com", "boss@example.com", "secret123"))
        self.assertEqual(self.can_open(), [True, True])


@override_settings(MEDIA_ROOT="/tmp/csc-test-media", EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class AccountAndDashboardTests(TestCase):
    def test_register_login_logout(self):
        r = self.client.post(reverse("register"), {
            "name": "Jean Claude", "email": "JC@Example.com", "phone": "078", "role": "Parent / Guardian",
            "password": "secret123", "confirm": "secret123",
        })
        self.assertRedirects(r, reverse("dashboard"))
        u = User.objects.get(username="jc@example.com")
        self.assertEqual(u.profile.role, "Parent / Guardian")
        self.client.post(reverse("logout"))
        r = self.client.post(reverse("login"), {"email": "jc@example.com", "password": "secret123"})
        self.assertRedirects(r, reverse("dashboard"))

    def test_register_rejects_admin_role_and_mismatch(self):
        r = self.client.post(reverse("register"), {"name": "X", "email": "x@x.rw", "role": "Administrator", "password": "secret123", "confirm": "nope"})
        self.assertEqual(r.status_code, 200)
        self.assertIn("role", r.context["form"].errors)
        self.assertIn("confirm", r.context["form"].errors)

    def test_wrong_password(self):
        make_user()
        r = self.client.post(reverse("login"), {"email": "sw@example.com", "password": "wrong"})
        self.assertContains(r, "Incorrect email or password")

    def test_password_reset_email(self):
        make_user()
        self.client.post(reverse("password_reset"), {"email": "sw@example.com"})
        self.assertEqual(len(mail.outbox), 1)

    def test_all_dashboard_tabs(self):
        self.client.force_login(make_user())
        for tab in ["overview", "reports", "cases", "children", "families", "organizations", "talents", "messages", "notifications", "analytics", "settings"]:
            r = self.client.get(reverse("dashboard"), {"tab": tab})
            self.assertEqual(r.status_code, 200, tab)
        r = self.client.get(reverse("dashboard"))
        self.assertEqual(len(r.context["monthly"]), 6)
        self.assertGreater(sum(m["cases"] for m in r.context["monthly"]), 50)

    def test_case_scope_and_update(self):
        parent = make_user("p@example.com", "Parent / Guardian")
        worker = make_user("w@example.com", "Social Worker")
        self.client.force_login(parent)
        self.client.post(reverse("report_case"), REPORT)
        case = Case.objects.get(child_name="Test Child")
        r = self.client.get(reverse("dashboard"), {"tab": "cases"})
        self.assertEqual(r.context["case_count"], 1)  # parent only sees own cases
        r = self.client.post(reverse("update_case", args=[case.pk]), {"status": "Resolved"})
        case.refresh_from_db()
        self.assertEqual(case.status, "Under Review")  # not allowed

        self.client.force_login(worker)
        r = self.client.get(reverse("dashboard"), {"tab": "cases"})
        self.assertGreater(r.context["case_count"], 100)
        self.client.post(reverse("update_case", args=[case.pk]), {"status": "Resolved", "assigned_to": "Sarah K."})
        case.refresh_from_db()
        self.assertEqual(case.status, "Resolved")
        self.assertTrue(Notification.objects.filter(user=parent, title__contains=case.reference).exists())

    def test_officers_need_approval_to_see_cases(self):
        boss = User.objects.create_superuser("boss@example.com", "boss@example.com", "secret123")
        for i, role in enumerate(["Social Worker", "Police Officer"]):
            self.client.logout()
            email = f"new{i}@example.com"
            self.client.post(reverse("register"), {
                "name": "New Person", "email": email, "role": role,
                "password": "secret123", "confirm": "secret123", "approved": "on",  # must be ignored
            })
            profile = Profile.objects.get(user__email=email)
            self.assertFalse(profile.approved)
            self.assertTrue(Notification.objects.filter(user=boss, body__contains=email).exists())

            r = self.client.get(reverse("dashboard"), {"tab": "cases"})
            self.assertEqual(r.context["case_count"], 0)
            self.assertContains(r, "waiting for an administrator")
            self.assertEqual(len(self.client.get(reverse("dashboard")).context["recent_cases"]), 0)
            case = Case.objects.exclude(status="Resolved").first()
            self.client.post(reverse("update_case", args=[case.pk]), {"status": "Resolved"})
            case.refresh_from_db()
            self.assertNotEqual(case.status, "Resolved")

            Profile.objects.filter(pk=profile.pk).update(approved=True)
            r = self.client.get(reverse("dashboard"), {"tab": "cases"})
            self.assertGreater(r.context["case_count"], 100)

    def test_approval_does_not_unlock_cases_for_other_roles(self):
        self.client.force_login(make_user(role="Community Member", approved=True))
        self.assertEqual(self.client.get(reverse("dashboard"), {"tab": "cases"}).context["case_count"], 0)

    def test_messages_settings_and_notifications(self):
        a, b = make_user("a@example.com"), make_user("b@example.com", "Police Officer")
        self.client.force_login(a)
        self.client.post(reverse("send_message"), {"recipient": b.pk, "body": "Please check CSC-2847"})
        self.assertEqual(Message.objects.get().recipient, b)

        self.client.post(reverse("save_settings"), {"name": "Alice Mukamana", "phone": "0788999", "email_alerts": "on"})
        a.refresh_from_db()
        self.assertEqual(a.last_name, "Mukamana")
        self.assertFalse(a.profile.sms_alerts)

        n = Notification.objects.first()
        self.client.post(reverse("api_notification_action"), json.dumps({"action": "dismiss", "id": n.id}), content_type="application/json")
        ids = [x["id"] for x in self.client.get(reverse("api_notifications")).json()["notifications"]]
        self.assertNotIn(n.id, ids)
        self.client.post(reverse("api_notification_action"), json.dumps({"action": "read_all"}), content_type="application/json")
        self.assertFalse(any(x["unread"] for x in self.client.get(reverse("api_notifications")).json()["notifications"]))

    def test_dashboard_quick_report(self):
        self.client.force_login(make_user())
        self.client.post(reverse("dashboard_new_case"), {
            "case_type": "abuse", "child_name": "Kid", "child_age": "7", "child_gender": "Male",
            "location": "Huye", "reporter_name": "Sarah", "reporter_phone": "078", "description": "x", "urgency": "High",
        })
        self.assertTrue(Case.objects.filter(child_name="Kid").exists())
