from django.contrib import admin

from .models import (
    Case, CaseAttachment, Donation, Family, Message, MissingChild, Notification,
    Organization, Profile, Sighting, Sponsorship, Subscriber, TalentedChild,
    Testimonial, VolunteerApplication,
)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "approved", "organization", "phone")
    list_filter = ("approved", "role", "organization")
    list_editable = ("approved", "organization")
    search_fields = ("user__username", "user__email", "user__first_name", "user__last_name")


class SightingInline(admin.TabularInline):
    model = Sighting
    extra = 0
    readonly_fields = ("created_at",)


@admin.register(MissingChild)
class MissingChildAdmin(admin.ModelAdmin):
    list_display = ("name", "age", "gender", "location", "date_missing", "status", "is_published")
    list_filter = ("status", "gender", "province", "is_published")
    list_editable = ("status", "is_published")
    search_fields = ("name", "location")
    inlines = [SightingInline]


@admin.register(Sighting)
class SightingAdmin(admin.ModelAdmin):
    list_display = ("child", "location", "reporter_name", "reporter_phone", "created_at")
    search_fields = ("child__name", "location")


class DonationInline(admin.TabularInline):
    model = Donation
    extra = 0


class VolunteerInline(admin.TabularInline):
    model = VolunteerApplication
    extra = 0


@admin.register(Family)
class FamilyAdmin(admin.ModelAdmin):
    list_display = ("name", "location", "children", "needs", "priority", "assigned_to")
    list_filter = ("priority", "province")
    list_editable = ("priority", "assigned_to")
    search_fields = ("name", "location")
    inlines = [DonationInline, VolunteerInline]


@admin.register(Donation)
class DonationAdmin(admin.ModelAdmin):
    list_display = ("family", "amount", "donor", "created_at")


@admin.register(VolunteerApplication)
class VolunteerAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "family", "skill", "approved", "created_at")
    list_editable = ("approved",)
    list_filter = ("approved",)


@admin.register(TalentedChild)
class TalentedChildAdmin(admin.ModelAdmin):
    list_display = ("name", "age", "category", "talent", "organization")
    list_filter = ("category",)
    search_fields = ("name", "talent")


@admin.register(Sponsorship)
class SponsorshipAdmin(admin.ModelAdmin):
    list_display = ("child", "amount", "frequency", "sponsor", "created_at")
    list_filter = ("frequency",)


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "location", "rating", "verified")
    list_filter = ("category", "verified")
    list_editable = ("verified",)
    search_fields = ("name",)


class AttachmentInline(admin.TabularInline):
    model = CaseAttachment
    extra = 0


@admin.register(Case)
class CaseAdmin(admin.ModelAdmin):
    list_display = ("reference", "case_type", "child_name", "location", "urgency", "status", "assigned_to", "created_at")
    list_filter = ("status", "case_type", "urgency", "province")
    list_editable = ("status", "assigned_to")
    search_fields = ("reference", "child_name", "location", "reporter_name")
    date_hierarchy = "created_at"
    inlines = [AttachmentInline]


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("title", "kind", "user", "created_at")
    list_filter = ("kind",)
    exclude = ("read_by", "dismissed_by")


admin.site.register(Message)
admin.site.register(Subscriber)
admin.site.register(Testimonial)
