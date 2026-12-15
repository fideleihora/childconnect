"""Loads the sample data from the original ChildSafeConnect prototype into SQLite."""
import datetime
import random

from django.db import migrations
from django.utils import timezone

U = "https://images.unsplash.com/"

MISSING = [
    ("Claudine Mukamana", 8, "Female", "2024-11-12", "Kigali, Gasabo", "Kigali City", "Missing", U + "photo-1547496613-4e19af6736dc?w=300&h=300&fit=crop&auto=format", "Last seen near Remera market wearing a blue school uniform."),
    ("Jean-Paul Niyonzima", 12, "Male", "2024-11-08", "Musanze, Kinigi", "Northern", "Found Safe", U + "flagged/photo-1579210504744-6b283eddf3ac?w=300&h=300&fit=crop&auto=format", "Located near the national park. Reunited with family."),
    ("Aline Uwamahoro", 6, "Female", "2024-11-15", "Huye, Tumba", "Southern", "Under Investigation", U + "photo-1509099927777-1b8a87bc3b21?w=300&h=300&fit=crop&auto=format", "Missing since school trip. Authorities actively investigating."),
    ("Emmanuel Habimana", 10, "Male", "2024-10-28", "Rubavu, Gisenyi", "Western", "Missing", U + "flagged/photo-1579210504673-f2ab5e3e8221?w=300&h=300&fit=crop&auto=format", "Last seen near Lake Kivu shore. Community search ongoing."),
    ("Diane Ingabire", 9, "Female", "2024-11-01", "Kigali, Nyarugenge", "Kigali City", "Missing", U + "photo-1543689604-6fe8dbcd1f59?w=300&h=300&fit=crop&auto=format", "Did not return from school. Wearing red dress, short hair."),
    ("Patrick Nsengiyumva", 14, "Male", "2024-10-20", "Nyagatare, Eastern", "Eastern", "Found Safe", U + "photo-1569020478562-0236bf23bb9b?w=300&h=300&fit=crop&auto=format", "Found with relatives in a neighbouring district."),
]

FAMILIES = [
    ("Uwimana Family", U + "flagged/photo-1579210504658-94fcc9cfa42f?w=400&h=250&fit=crop&auto=format", "Kigali, Kicukiro", "Kigali City", 4, "Food,Education,Medical", "Critical", "Single mother of 4, lost her job recently. Children at risk of dropping out of school.", "Dr. Mugisha"),
    ("Habimana Family", U + "photo-1507427100689-2bf8574e32d4?w=400&h=250&fit=crop&auto=format", "Musanze, Northern", "Northern", 3, "Shelter,Food", "High", "Family displaced after house damage. Living in temporary shelter for 2 months.", "Sarah K."),
    ("Mukamana Family", U + "photo-1567057419565-4349c49d8a04?w=400&h=250&fit=crop&auto=format", "Huye, Southern", "Southern", 2, "Counseling,Education", "Medium", "Children need psychological support. School performance declining.", "Unassigned"),
    ("Niyonzima Family", U + "photo-1664846244616-9f853e0d4acd?w=400&h=250&fit=crop&auto=format", "Rubavu, Western", "Western", 5, "Food,Medical,Shelter", "Critical", "Father ill, unable to work. Eldest child aged 12 trying to support the family.", "Unassigned"),
    ("Ingabire Family", U + "photo-1658129850537-ea7517a9682f?w=400&h=250&fit=crop&auto=format", "Nyagatare, Eastern", "Eastern", 3, "Education,Food", "High", "Children have not been in school for 6 months due to financial difficulties.", "Unassigned"),
    ("Nsengiyumva Family", U + "photo-1756245994833-e95f4e16cb7d?w=400&h=250&fit=crop&auto=format", "Karongi, Western", "Western", 2, "Counseling,Medical", "Medium", "Recently lost a parent. Surviving parent struggling with grief while caring for children.", "Unassigned"),
]

TALENTS = [
    ("Amina Uwase", 14, "Music", "Classical Piano & Composition", "National Youth Music Winner 2023, UNESCO Young Artist Grant", "Piano lessons, music school scholarship", U + "photo-1606416132922-22ab37c1231e?w=400&h=400&fit=crop&auto=format", "Kigali Music Institute"),
    ("Eric Habimana", 16, "Coding", "App Development & AI", "Built school management app, Rwanda Coding Academy finalist", "Laptop, internet, coding bootcamp", U + "flagged/photo-1579210504744-6b283eddf3ac?w=400&h=400&fit=crop&auto=format", "Digital Rwanda Foundation"),
    ("Diane Ingabire", 12, "Science", "Biology & Environmental Science", "Won national science fair, invented water purification model", "Science lab access, university prep", U + "photo-1678225892688-e4a3bd3d9214?w=400&h=400&fit=crop&auto=format", "Rwanda Science Initiative"),
    ("Patrick Nsengiyumva", 17, "Leadership", "Community Organizing & Public Speaking", "Led youth council in 3 districts, TEDx Rwanda Youth speaker", "Leadership training, scholarship", U + "photo-1616805765352-beedbad46b2a?w=400&h=400&fit=crop&auto=format", "Youth Rwanda Alliance"),
]

ORGS = [
    ("Rwanda Child Rights Coalition", "NGOs", "Kigali", "Child Protection,Advocacy,Legal Aid", "4.9", "Leading coalition of 45 organisations protecting children's rights across all 30 districts.", "+250 788 311 101", "info@rcrc.rw", 45),
    ("National Child Development Agency", "Government", "Kigali, Kacyiru", "Policy,Programs,Monitoring", "4.7", "Government agency responsible for national child development policies and programs.", "+250 252 586 000", "ncda@gov.rw", 12),
    ("Rwanda National Police — Child Desk", "Police", "Kigali + Districts", "Investigations,Rescue,Alerts", "4.8", "Specialised unit handling all child-related criminal cases and missing children.", "113", "childdesk@police.gov.rw", 30),
    ("UNICEF Rwanda", "International", "Kigali", "Nutrition,Education,WASH,Protection", "5.0", "United Nations agency supporting child rights and development across Rwanda since 1996.", "+250 252 576 393", "kigali@unicef.org", 200),
    ("Kigali Children's Hospital", "Health", "Kigali, Muhima", "Pediatric Care,Emergency,Mental Health", "4.6", "Leading pediatric hospital providing comprehensive healthcare for children 0–18.", "+250 252 575 555", "admin@kch.rw", 8),
    ("Rwanda Education Board", "Education", "Kigali", "Scholarships,Enrollment,Special Needs", "4.5", "National education authority managing child enrollment, scholarships, and inclusive education.", "+250 252 583 051", "info@reb.rw", 15),
]

TESTIMONIALS = [
    ("Marie Uwase", "Social Worker, Kigali", "ChildSafeConnect has fundamentally changed how we coordinate case management. We've supported over 200 families this year that we would never have reached alone.", U + "photo-1534470717-233b39a41c54?w=80&h=80&fit=crop&auto=format"),
    ("Jean-Pierre Habimana", "Parent, Musanze", "When my daughter went missing, this platform connected us with police within hours. She was found safe that evening. I cannot express my gratitude.", U + "photo-1614023342667-6f060e9d1e04?w=80&h=80&fit=crop&auto=format"),
    ("Dr. Amina Nkurunziza", "NGO Director, Kigali", "The coordination tools are exceptional. We now work seamlessly with government agencies across all 30 districts. Case resolution time dropped by 40%.", U + "photo-1743871698163-a2e470d8eac7?w=80&h=80&fit=crop&auto=format"),
]

NOTIFICATIONS = [
    ("Urgent: Missing Child Alert", "Claudine M., 8, last seen near Remera market in Kigali. Report any sightings to 113.", "alert", 0.1),
    ("Case CSC-2845 Resolved", "Eric H. talent support case has been successfully resolved. Organization contact confirmed.", "success", 1),
    ("New Organization Registered", "Kigali Youth Foundation has been verified and added to our partner network.", "info", 3),
    ("Weekly Digest", "This week: 47 cases resolved, 12 new missing children located, 8 families supported. Thank you.", "info", 48),
]

# The named cases from the prototype dashboard
NAMED_CASES = [
    ("missing", "Claudine M.", 8, "Female", "Kigali", "Kigali City", "Active", "Critical"),
    ("vulnerable", "Habimana Family", 9, "Male", "Musanze", "Northern", "In Progress", "High"),
    ("talent", "Eric H.", 16, "Male", "Kigali", "Kigali City", "Resolved", "Medium"),
    ("medical", "Aline U.", 6, "Female", "Huye", "Southern", "Active", "Critical"),
    ("abuse", "Anonymous", 11, "Female", "Rubavu", "Western", "Under Review", "High"),
    ("missing", "Jean B.", 12, "Male", "Kigali", "Kigali City", "Resolved", "High"),
    ("talent", "Diane I.", 12, "Female", "Nyanza", "Southern", "In Progress", "Medium"),
]

FIRST = ["Aline", "Eric", "Grace", "Jean", "Diane", "Patrick", "Claudine", "Emmanuel", "Amina", "Olivier", "Sandrine", "Kevin", "Alice", "Fabrice", "Ange"]
LAST = ["M.", "H.", "U.", "N.", "I.", "B.", "K.", "R."]
PLACES = {
    "Kigali City": ["Kigali, Gasabo", "Kigali, Kicukiro", "Kigali, Nyarugenge"],
    "Northern": ["Musanze", "Gicumbi", "Burera"],
    "Southern": ["Huye", "Nyanza", "Muhanga"],
    "Eastern": ["Nyagatare", "Rwamagana", "Kayonza"],
    "Western": ["Rubavu", "Karongi", "Rusizi"],
}
MONTHLY = [210, 245, 198, 267, 312, 287]  # cases per month, oldest first (scaled down below)


def seed(apps, schema_editor):
    MissingChild = apps.get_model("core", "MissingChild")
    Family = apps.get_model("core", "Family")
    TalentedChild = apps.get_model("core", "TalentedChild")
    Organization = apps.get_model("core", "Organization")
    Testimonial = apps.get_model("core", "Testimonial")
    Notification = apps.get_model("core", "Notification")
    Case = apps.get_model("core", "Case")

    for name, age, g, d, loc, prov, status, photo, desc in MISSING:
        MissingChild.objects.create(name=name, age=age, gender=g, date_missing=datetime.date.fromisoformat(d), location=loc, province=prov, status=status, photo_url=photo, description=desc)
    for name, photo, loc, prov, kids, needs, pr, desc, assigned in FAMILIES:
        Family.objects.create(name=name, photo_url=photo, location=loc, province=prov, children=kids, needs=needs, priority=pr, description=desc, assigned_to=assigned)
    for name, age, cat, talent, ach, needs, photo, org in TALENTS:
        TalentedChild.objects.create(name=name, age=age, category=cat, talent=talent, achievements=ach, needs=needs, photo_url=photo, organization=org)
    for name, cat, loc, services, rating, desc, phone, email, staff in ORGS:
        Organization.objects.create(name=name, category=cat, location=loc, services=services, rating=rating, description=desc, phone=phone, email=email, staff_count=staff)
    for name, role, text, avatar in TESTIMONIALS:
        Testimonial.objects.create(name=name, role=role, text=text, avatar_url=avatar)

    now = timezone.now()
    for title, body, kind, hours_ago in NOTIFICATIONS:
        Notification.objects.create(title=title, body=body, kind=kind, created_at=now - datetime.timedelta(hours=hours_ago))

    rng = random.Random(42)
    ref_no = 2600
    # Background cases spread over the last six months so the dashboard charts have data
    type_keys = ["missing", "abuse", "neglect", "vulnerable", "medical", "trafficking", "labor", "street", "adoption", "talent"]
    provinces = list(PLACES.keys())
    for months_back, volume in zip(range(5, -1, -1), MONTHLY):
        count = volume // 10
        for _ in range(count):
            ref_no += 1
            prov = rng.choices(provinces, weights=[847, 512, 634, 423, 431])[0]
            created = now - datetime.timedelta(days=30 * months_back + rng.randint(0, 27), hours=rng.randint(0, 23))
            resolved_share = 0.86 if months_back > 0 else 0.6
            status = "Resolved" if rng.random() < resolved_share else rng.choice(["Active", "In Progress", "Under Review"])
            Case.objects.create(
                reference=f"CSC-{ref_no}",
                case_type=rng.choice(type_keys),
                status=status,
                urgency=rng.choice(["Critical", "High", "High", "Medium", "Low"]),
                child_name=f"{rng.choice(FIRST)} {rng.choice(LAST)}",
                child_age=rng.randint(3, 17),
                child_gender=rng.choice(["Male", "Female"]),
                location=rng.choice(PLACES[prov]),
                province=prov,
                description="Sample case loaded with the demo data.",
                anonymous=rng.random() < 0.2,
                created_at=created,
            )

    for i, (ctype, name, age, g, loc, prov, status, pr) in enumerate(NAMED_CASES):
        Case.objects.create(
            reference=f"CSC-{2847 - i}", case_type=ctype, status=status, urgency=pr,
            child_name=name, child_age=age, child_gender=g, location=loc, province=prov,
            description="Case from the ChildSafeConnect prototype.", anonymous=(name == "Anonymous"),
            assigned_to=["Sarah K.", "Dr. Mugisha", "Police Desk"][i % 3],
            created_at=now - datetime.timedelta(days=i, hours=2),
        )


def unseed(apps, schema_editor):
    for model in ["Case", "Notification", "Testimonial", "Organization", "TalentedChild", "Family", "MissingChild"]:
        apps.get_model("core", model).objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0001_initial")]
    operations = [migrations.RunPython(seed, unseed)]
