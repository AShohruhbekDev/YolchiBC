from django.contrib import admin
from .models import (
    DirectMessage,
    DiscussionPost,
    DiscussionReply,
    Lesson,
    LessonRating,
    RoomMessage,
    University,
    UniversityField,
)

admin.site.register(UniversityField)
admin.site.register(University)
admin.site.register(Lesson)
admin.site.register(LessonRating)
admin.site.register(DiscussionPost)
admin.site.register(DiscussionReply)
admin.site.register(RoomMessage)
admin.site.register(DirectMessage)