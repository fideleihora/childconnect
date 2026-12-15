from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("subscribe/", views.subscribe, name="subscribe"),

    path("missing-children/", views.missing_children, name="missing_children"),
    path("missing-children/<int:pk>/sighting/", views.report_sighting, name="report_sighting"),

    path("vulnerable-families/", views.families, name="families"),
    path("vulnerable-families/<int:pk>/donate/", views.donate, name="donate"),
    path("vulnerable-families/<int:pk>/volunteer/", views.volunteer, name="volunteer"),

    path("talented-children/", views.talents, name="talents"),
    path("talented-children/<int:pk>/sponsor/", views.sponsor, name="sponsor"),

    path("organizations/", views.organizations, name="organizations"),

    path("report-case/", views.report_case, name="report_case"),
    path("report-case/submitted/", views.report_success, name="report_success"),

    path("dashboard/", views.dashboard, name="dashboard"),
    path("dashboard/new-case/", views.dashboard_new_case, name="dashboard_new_case"),
    path("dashboard/cases/<int:pk>/update/", views.update_case, name="update_case"),
    path("dashboard/messages/send/", views.send_message, name="send_message"),
    path("dashboard/settings/save/", views.save_settings, name="save_settings"),

    # Accounts
    path("accounts/login/", views.login_view, name="login"),
    path("accounts/register/", views.register_view, name="register"),
    path("accounts/logout/", views.logout_view, name="logout"),
    path("accounts/password-reset/", auth_views.PasswordResetView.as_view(), name="password_reset"),
    path("accounts/password-reset/sent/", auth_views.PasswordResetDoneView.as_view(), name="password_reset_done"),
    path("accounts/reset/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("accounts/reset/done/", auth_views.PasswordResetCompleteView.as_view(), name="password_reset_complete"),

    # JSON endpoints used by static/js/main.js
    path("api/chat/", views.api_chat, name="api_chat"),
    path("api/notifications/", views.api_notifications, name="api_notifications"),
    path("api/notifications/action/", views.api_notification_action, name="api_notification_action"),
]
