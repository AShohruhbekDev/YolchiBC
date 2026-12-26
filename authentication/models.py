from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    ROLE_CHOICES = [
        ("student", "O'quvchi"),
        ("teacher", "Ustoz"),
        ("admin", "Admin"),
    ]
    PLAN_CHOICES = [
        ("free", "Bepul"),
        ("pro", "Pro"),
        ("mentor", "Mentor"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    role = models.CharField(max_length=16, choices=ROLE_CHOICES, default="student")
    plan = models.CharField(max_length=16, choices=PLAN_CHOICES, default="free")
    bio = models.TextField(blank=True, default="")
    city = models.CharField(max_length=120, blank=True, default="")
    school = models.CharField(max_length=160, blank=True, default="")
    grade = models.CharField(max_length=60, blank=True, default="")
    headline = models.CharField(max_length=180, blank=True, default="")
    gpa = models.FloatField(null=True, blank=True)
    budget_usd = models.IntegerField(null=True, blank=True)
    interests = models.JSONField(default=list, blank=True)
    saved_universities = models.JSONField(default=list, blank=True)
    roadmap_progress = models.JSONField(default=dict, blank=True)
    recommended_fields = models.JSONField(default=list, blank=True)
    ai_answers = models.JSONField(default=list, blank=True)
    latest_ai_recommendation = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} ({self.role})"


class Certificate(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="certificates",
    )
    title = models.CharField(max_length=160)
    issuer = models.CharField(max_length=160)
    score = models.CharField(max_length=60)
    credential_id = models.CharField(max_length=120, blank=True, default="")
    year = models.IntegerField(default=2025)
    file = models.FileField(upload_to="certificates/", null=True, blank=True)
    file_name = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} - {self.user.username}"


class TeacherVerification(models.Model):
    STATUS_CHOICES = [
        ("pending", "Tekshirilmoqda"),
        ("approved", "Tasdiqlangan"),
        ("rejected", "Rad etilgan"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="teacher_verification",
    )
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="pending")
    subject = models.CharField(max_length=120)
    certificate_name = models.CharField(max_length=160)
    certificate_issuer = models.CharField(max_length=160)
    certificate_score = models.CharField(max_length=60)
    credential_id = models.CharField(max_length=120)
    file = models.FileField(upload_to="teacher_verifications/", null=True, blank=True)
    file_name = models.CharField(max_length=255, blank=True, default="")
    experience_years = models.PositiveIntegerField(default=0)
    note = models.TextField(blank=True, default="")
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_teachers",
    )

    class Meta:
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"{self.user.username} - {self.subject} ({self.status})"


class PlatformAdmin(models.Model):
    passcode_hash = models.CharField(max_length=128)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)