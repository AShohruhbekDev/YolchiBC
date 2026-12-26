from django.contrib import admin
from django.utils import timezone
from .models import Certificate, TeacherVerification, UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "plan", "city", "created_at")
    list_filter = ("role", "plan")
    search_fields = ("user__username", "user__first_name", "city")


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "issuer", "score", "year")
    search_fields = ("title", "issuer", "user__username")


@admin.register(TeacherVerification)
class TeacherVerificationAdmin(admin.ModelAdmin):
    list_display = ("user", "subject", "certificate_name", "certificate_score", "status", "submitted_at")
    list_filter = ("status", "subject")
    actions = ["approve_selected", "reject_selected"]

    @admin.action(description="Tanlangan ustozlarni tasdiqlash")
    def approve_selected(self, request, queryset):
        for ver in queryset:
            ver.status = "approved"
            ver.reviewed_at = timezone.now()
            ver.reviewed_by = request.user
            ver.save()
            profile = ver.user.profile
            profile.role = "teacher"
            profile.save(update_fields=["role"])

    @admin.action(description="Tanlangan arizalarni rad etish")
    def reject_selected(self, request, queryset):
        for ver in queryset:
            ver.status = "rejected"
            ver.reviewed_at = timezone.now()
            ver.reviewed_by = request.user
            ver.save()
            profile = ver.user.profile
            if profile.role == "teacher":
                profile.role = "student"
                profile.save(update_fields=["role"])