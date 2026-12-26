from django.conf import settings
from django.db import models


class UniversityField(models.Model):
    code = models.CharField(max_length=60, unique=True)
    name = models.CharField(max_length=140)
    category = models.CharField(max_length=80, blank=True, default="Texnologiya")
    description = models.TextField(blank=True, default="")

    def __str__(self):
        return self.name


class University(models.Model):
    code = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=200)
    country = models.CharField(max_length=80)
    city = models.CharField(max_length=100, blank=True, default="")
    region = models.CharField(max_length=24, default="abroad")
    ranking_tier = models.CharField(max_length=40, default="Mos")
    tuition_usd = models.IntegerField(default=0)
    min_gpa = models.FloatField(default=3.0)
    ielts_min = models.FloatField(default=6.0)
    scholarship_available = models.BooleanField(default=False)
    website = models.URLField(blank=True, default="")
    description = models.TextField(blank=True, default="")
    scholarship_details = models.TextField(blank=True, default="")
    sat_min = models.IntegerField(default=0)
    toefl_min = models.FloatField(default=0)
    cefr_min = models.CharField(max_length=20, blank=True, default="")
    acceptance_rate = models.FloatField(null=True, blank=True)
    annual_intake = models.IntegerField(null=True, blank=True)
    programs = models.JSONField(default=list, blank=True)
    ownership = models.CharField(max_length=40, blank=True, default="")
    founded_year = models.IntegerField(null=True, blank=True)
    campus_image = models.CharField(max_length=255, blank=True, default="")
    fields = models.ManyToManyField(UniversityField, related_name="universities", blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.country})"


class Lesson(models.Model):
    teacher = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="taught_lessons")
    title = models.CharField(max_length=180)
    subject = models.CharField(max_length=100)
    description = models.TextField()
    format = models.CharField(max_length=30, default="Online")
    level = models.CharField(max_length=40, default="Boshlang'ich")
    price_uzs = models.PositiveIntegerField(default=0)
    schedule_text = models.CharField(max_length=140, blank=True, default="")
    duration_minutes = models.PositiveIntegerField(default=60)
    max_seats = models.PositiveIntegerField(default=20)
    meeting_link = models.URLField(blank=True, default="")
    enrolled_users = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name="enrolled_lessons", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class LessonRating(models.Model):
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="ratings")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    score = models.PositiveSmallIntegerField()
    comment = models.CharField(max_length=300, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("lesson", "user")


class FieldRanking(models.Model):
    university = models.ForeignKey(University, on_delete=models.CASCADE, related_name="rankings")
    field = models.ForeignKey(UniversityField, on_delete=models.CASCADE, related_name="rankings")
    rank = models.PositiveIntegerField(default=0)
    source = models.CharField(max_length=160, blank=True, default="")
    year = models.PositiveIntegerField(default=2026)

    class Meta:
        unique_together = ("university", "field")
        ordering = ["rank", "university__name"]


class DiscussionPost(models.Model):
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="discussions")
    title = models.CharField(max_length=200)
    body = models.TextField()
    category = models.CharField(max_length=80, default="Umumiy")
    topic_tags = models.JSONField(default=list, blank=True)
    solved = models.BooleanField(default=False)
    upvotes = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name="upvoted_discussions", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class DiscussionReply(models.Model):
    post = models.ForeignKey(DiscussionPost, on_delete=models.CASCADE, related_name="replies")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    body = models.TextField()
    is_best = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]


class RoomMessage(models.Model):
    room_id = models.CharField(max_length=80, db_index=True)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="room_messages")
    body = models.TextField()
    reply_to = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="replies",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]


class DirectMessage(models.Model):
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_messages")
    receiver = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="received_messages")
    body = models.TextField()
    read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]