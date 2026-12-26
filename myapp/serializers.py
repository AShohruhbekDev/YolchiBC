from django.db.models import Avg
from rest_framework import serializers
from authentication.serializers import full_name_of


def serialize_field(f) -> dict:
    return {"id": f.code, "name": f.name, "category": f.category, "description": f.description}


def serialize_university(u) -> dict:
    return {
        "id": u.code,
        "name": u.name,
        "country": u.country,
        "city": u.city,
        "region": u.region,
        "rankingTier": u.ranking_tier,
        "tuitionUsd": u.tuition_usd,
        "minGpa": u.min_gpa,
        "ieltsMin": u.ielts_min,
        "scholarshipAvailable": u.scholarship_available,
        "scholarshipDetails": u.scholarship_details,
        "satMin": u.sat_min,
        "toeflMin": u.toefl_min,
        "cefrMin": u.cefr_min,
        "acceptanceRate": u.acceptance_rate,
        "annualIntake": u.annual_intake,
        "programs": u.programs or [],
        "ownership": u.ownership,
        "foundedYear": u.founded_year,
        "campusImage": u.campus_image,
        "rankings": [
            {"fieldCode": r.field.code, "fieldName": r.field.name, "rank": r.rank, "source": r.source, "year": r.year}
            for r in u.rankings.select_related("field").all()
        ],
        "website": u.website,
        "description": u.description,
        "fields": [f.code for f in u.fields.all()],
    }


def serialize_lesson(lesson, user=None) -> dict:
    avg_rating = lesson.ratings.aggregate(avg=Avg("score"))["avg"]
    enrolled_ids = list(lesson.enrolled_users.values_list("id", flat=True))
    own_rating = lesson.ratings.filter(user=user).first() if user and user.is_authenticated else None
    ver = getattr(lesson.teacher, "teacher_verification", None)
    return {
        "id": lesson.id,
        "teacherId": lesson.teacher_id,
        "teacherName": full_name_of(lesson.teacher),
        "teacherUsername": lesson.teacher.username,
        "teacherSpecialization": ver.subject if ver else "",
        "title": lesson.title,
        "subject": lesson.subject,
        "description": lesson.description,
        "format": lesson.format,
        "level": lesson.level,
        "priceUzs": lesson.price_uzs,
        "scheduleText": lesson.schedule_text,
        "schedule": lesson.schedule_text,
        "duration": lesson.duration_minutes,
        "durationMinutes": lesson.duration_minutes,
        "maxSeats": lesson.max_seats,
        "meetingLink": lesson.meeting_link,
        "enrolledCount": len(enrolled_ids),
        "enrolledUserIds": enrolled_ids,
        "isEnrolled": bool(user and user.is_authenticated and user.id in enrolled_ids),
        "individualRating": own_rating.score if own_rating else None,
        "individualRatingComment": own_rating.comment if own_rating else "",
        "ratings": [
            {"userId": r.user_id, "score": r.score, "comment": r.comment}
            for r in lesson.ratings.select_related("user").all()
        ],
        "ratingAvg": round(avg_rating, 1) if avg_rating else 0,
        "ratingCount": lesson.ratings.count(),
        "createdAt": lesson.created_at.isoformat(),
    }


def serialize_reply(reply) -> dict:
    return {
        "id": reply.id,
        "authorId": reply.author_id,
        "authorName": full_name_of(reply.author),
        "authorUsername": reply.author.username,
        "body": reply.body,
        "isBest": reply.is_best,
        "createdAt": reply.created_at.isoformat(),
    }


def serialize_discussion(post, user=None) -> dict:
    upvote_ids = list(post.upvotes.values_list("id", flat=True))
    return {
        "id": post.id,
        "authorId": post.author_id,
        "authorName": full_name_of(post.author),
        "authorUsername": post.author.username,
        "title": post.title,
        "body": post.body,
        "category": post.category,
        "topicTags": post.topic_tags or [],
        "tags": post.topic_tags or [],
        "solved": post.solved,
        "upvotesCount": len(upvote_ids),
        "isUpvoted": bool(user and user.is_authenticated and user.id in upvote_ids),
        "replies": [serialize_reply(r) for r in post.replies.select_related("author").all()],
        "createdAt": post.created_at.isoformat(),
    }


def serialize_room_message(msg) -> dict:
    profile = getattr(msg.author, "profile", None)
    reply = msg.reply_to
    reply_preview = None
    if reply:
        reply_preview = {
            "id": reply.id,
            "authorId": reply.author_id,
            "authorName": full_name_of(reply.author),
            "authorUsername": reply.author.username,
            "body": reply.body[:300],
        }
    return {
        "id": msg.id,
        "roomId": msg.room_id,
        "authorId": msg.author_id,
        "authorName": full_name_of(msg.author),
        "authorUsername": msg.author.username,
        "authorRole": "admin" if msg.author.is_staff else (profile.role if profile else "student"),
        "body": msg.body,
        "replyTo": msg.reply_to_id,
        "replyToMessage": reply_preview,
        "createdAt": msg.created_at.isoformat(),
    }


def serialize_direct_message(msg) -> dict:
    return {
        "id": msg.id,
        "senderId": msg.sender_id,
        "senderName": full_name_of(msg.sender),
        "senderUsername": msg.sender.username,
        "receiverId": msg.receiver_id,
        "receiverName": full_name_of(msg.receiver),
        "receiverUsername": msg.receiver.username,
        "body": msg.body,
        "read": msg.read,
        "createdAt": msg.created_at.isoformat(),
    }


class RoomMessageCreateSerializer(serializers.Serializer):
    body = serializers.CharField(max_length=1500, trim_whitespace=True)
    replyTo = serializers.IntegerField(min_value=1, required=False, allow_null=True)


class DirectMessageCreateSerializer(serializers.Serializer):
    receiverId = serializers.IntegerField(min_value=1)
    body = serializers.CharField(max_length=2000, trim_whitespace=True)