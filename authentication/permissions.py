from rest_framework.permissions import BasePermission


def is_verified_teacher(user) -> bool:
    if not user or not user.is_authenticated:
        return False
    profile = getattr(user, "profile", None)
    if user.is_staff or (profile and profile.role == "admin"):
        return True
    verification = getattr(user, "teacher_verification", None)
    return bool(
        profile
        and profile.role == "teacher"
        and verification
        and verification.status == "approved"
    )


class IsVerifiedTeacher(BasePermission):
    message = "Dars e'lon qilish uchun ustoz sertifikatingiz admin tomonidan tasdiqlanishi kerak."

    def has_permission(self, request, view):
        return is_verified_teacher(request.user)


class IsAdminProfile(BasePermission):
    message = "Faqat administratorlar uchun ruxsat etilgan."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        profile = getattr(user, "profile", None)
        return bool(user.is_staff or (profile and profile.role == "admin"))