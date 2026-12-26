from django.urls import path
from . import views

urlpatterns = [
    path("register/", views.register_view, name="auth-register"),
    path("login/", views.login_view, name="auth-login"),
    path("logout/", views.logout_view, name="auth-logout"),
    path("profile/", views.profile_view, name="auth-profile"),
    path("me/", views.profile_view, name="auth-me"),
    path("teacher-verification/", views.teacher_verification_view, name="teacher-verification"),
    path("certificates/", views.certificate_create_view, name="certificate-create"),
    path("certificates/<int:cert_id>/", views.certificate_delete_view, name="certificate-delete"),
    path("saved-universities/<str:uni_id>/toggle/", views.toggle_saved_university_view, name="saved-uni-toggle"),
    path("roadmap-progress/", views.roadmap_progress_view, name="roadmap-progress"),
    path("upgrade-plan/", views.upgrade_plan_view, name="upgrade-plan"),
    path("admin/status/", views.admin_status_view, name="admin-status"),
    path("admin/setup/", views.admin_setup_view, name="admin-setup"),
    path("admin/login/", views.admin_login_view, name="admin-login"),
    path("admin/logout/", views.admin_logout_view, name="admin-logout"),
    path("directory/", views.directory_view, name="user-directory"),
    path("users/<str:username>/", views.user_by_username_view, name="user-by-username"),
]