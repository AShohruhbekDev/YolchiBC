import json
import re
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from authentication.models import TeacherVerification, UserProfile
from authentication.permissions import IsAdminProfile, IsVerifiedTeacher
from authentication.serializers import full_name_of, serialize_verification

from .models import (
    DirectMessage,
    DiscussionPost,
    DiscussionReply,
    FieldRanking,
    Lesson,
    LessonRating,
    RoomMessage,
    University,
    UniversityField,
)
from .serializers import (
    DirectMessageCreateSerializer,
    RoomMessageCreateSerializer,
    serialize_direct_message,
    serialize_discussion,
    serialize_field,
    serialize_lesson,
    serialize_reply,
    serialize_room_message,
    serialize_university,
)

User = get_user_model()

VALID_ROOMS = {
    "programming", "math", "english", "ielts-ingliz", "ielts",
    "sat", "digital-sat", "physics", "fizika", "biology-chemistry",
    "biology", "chemistry", "law-history", "law", "history",
    "general", "universities", "umumiy", "grant-stipendiya", "dasturlash", "matematika",
}

ROOM_ALIASES = {
    "dasturlash": "programming",
    "matematika": "math",
    "ielts": "english",
    "ielts-ingliz": "english",
    "digital-sat": "sat",
    "fizika": "physics",
    "biology": "biology-chemistry",
    "chemistry": "biology-chemistry",
    "law": "law-history",
    "history": "law-history",
    "umumiy": "general",
    "universities": "general",
    "grant-stipendiya": "general",
}


def _extract_json(text: str):
    if not text:
        return None
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.IGNORECASE)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", cleaned)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                return None
    return None


def _call_gemini(prompt: str) -> str:
    api_key = settings.GEMINI_API_KEY
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY sozlanmagan (Backend/.env faylini tekshiring).")
    from google import genai

    client = genai.Client(api_key=api_key)
    models = ("gemini-2.5-flash", "gemini-3.5-flash-lite")
    last_error = None
    for model_name in models:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )
            text = getattr(response, "text", "") or ""
            if text:
                return text
        except Exception as exc:
            last_error = exc
            continue
    if last_error:
        raise RuntimeError(f"Gemini modeli bilan bog'lanib bo'lmadi: {last_error}")
    raise RuntimeError("Gemini bo'sh javob qaytardi.")


@api_view(["GET"])
@permission_classes([AllowAny])
def fields_view(request):
    fields = UniversityField.objects.all().order_by("name")
    return Response({"fields": [serialize_field(f) for f in fields]})


@api_view(["GET"])
@permission_classes([AllowAny])
def universities_view(request):
    qs = University.objects.prefetch_related("fields").all()
    region = request.query_params.get("region", "").strip()
    search = request.query_params.get("q", "").strip()
    field = request.query_params.get("field", "").strip()
    if region in ("uz", "abroad"):
        qs = qs.filter(region=region)
    if search:
        qs = qs.filter(Q(name__icontains=search) | Q(country__icontains=search) | Q(city__icontains=search))
    if field:
        qs = qs.filter(fields__code=field)
    return Response({"universities": [serialize_university(u) for u in qs.distinct()]})


@api_view(["GET", "POST"])
@permission_classes([AllowAny])
def lessons_view(request):
    if request.method == "GET":
        subject = request.query_params.get("subject", "").strip()
        qs = Lesson.objects.select_related("teacher").prefetch_related("enrolled_users", "ratings")
        if subject:
            qs = qs.filter(subject__icontains=subject)
        return Response({"lessons": [serialize_lesson(l, request.user) for l in qs]})

    if not request.user or not request.user.is_authenticated:
        return Response({"error": "Hisobingizga kiring."}, status=status.HTTP_401_UNAUTHORIZED)

    perm = IsVerifiedTeacher()
    if not perm.has_permission(request, None):
        return Response({"error": perm.message}, status=status.HTTP_403_FORBIDDEN)

    title = str(request.data.get("title", "")).strip()
    subject = str(request.data.get("subject", "")).strip()
    description = str(request.data.get("description", "")).strip()
    if not title or not subject or not description:
        return Response({"error": "Sarlavha, fan va tavsif majburiy."}, status=status.HTTP_400_BAD_REQUEST)

    try:
        price_uzs = max(0, int(request.data.get("priceUzs") or 0))
    except (TypeError, ValueError):
        price_uzs = 0

    try:
        duration_minutes = max(1, int(request.data.get("durationMinutes") or request.data.get("duration") or 60))
        max_seats = max(1, int(request.data.get("maxSeats") or 20))
    except (TypeError, ValueError):
        return Response({"error": "Davomiylik va o'rinlar soni noto'g'ri."}, status=status.HTTP_400_BAD_REQUEST)

    lesson = Lesson.objects.create(
        teacher=request.user,
        title=title,
        subject=subject,
        description=description,
        format=str(request.data.get("format", "Online")).strip() or "Online",
        level=str(request.data.get("level", "Boshlang'ich")).strip() or "Boshlang'ich",
        price_uzs=price_uzs,
        schedule_text=str(request.data.get("scheduleText", "")).strip(),
        duration_minutes=duration_minutes,
        max_seats=max_seats,
        meeting_link=str(request.data.get("meetingLink", "")).strip(),
    )
    return Response({"lesson": serialize_lesson(lesson, request.user)}, status=status.HTTP_201_CREATED)


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def lesson_delete_view(request, lesson_id: int):
    lesson = Lesson.objects.filter(id=lesson_id).first()
    if not lesson:
        return Response({"error": "Dars topilmadi."}, status=status.HTTP_404_NOT_FOUND)
    profile = getattr(request.user, "profile", None)
    if lesson.teacher_id != request.user.id and not request.user.is_staff and not (profile and profile.role == "admin"):
        return Response({"error": "Ruxsat yo'q."}, status=status.HTTP_403_FORBIDDEN)
    lesson.delete()
    return Response({"ok": True})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def lesson_enroll_view(request, lesson_id: int):
    lesson = Lesson.objects.filter(id=lesson_id).first()
    if not lesson:
        return Response({"error": "Dars topilmadi."}, status=status.HTTP_404_NOT_FOUND)
    if lesson.enrolled_users.filter(id=request.user.id).exists():
        lesson.enrolled_users.remove(request.user)
    else:
        lesson.enrolled_users.add(request.user)
    return Response({"lesson": serialize_lesson(lesson, request.user)})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def lesson_rate_view(request, lesson_id: int):
    lesson = Lesson.objects.filter(id=lesson_id).first()
    if not lesson:
        return Response({"error": "Dars topilmadi."}, status=status.HTTP_404_NOT_FOUND)
    try:
        score = int(request.data.get("score"))
    except (TypeError, ValueError):
        return Response({"error": "Baho 1 dan 5 gacha bo'lsin."}, status=status.HTTP_400_BAD_REQUEST)
    if not (1 <= score <= 5):
        return Response({"error": "Baho 1 dan 5 gacha bo'lsin."}, status=status.HTTP_400_BAD_REQUEST)
    LessonRating.objects.update_or_create(
        lesson=lesson,
        user=request.user,
        defaults={"score": score, "comment": str(request.data.get("comment", "")).strip()[:300]},
    )
    return Response({"lesson": serialize_lesson(lesson, request.user)})


@api_view(["GET", "POST"])
@permission_classes([AllowAny])
def discussions_view(request):
    if request.method == "GET":
        qs = DiscussionPost.objects.select_related("author").prefetch_related("upvotes", "replies__author")
        category = request.query_params.get("category", "").strip()
        if category and category != "Hammasi":
            qs = qs.filter(category=category)
        return Response({"discussions": [serialize_discussion(p, request.user) for p in qs]})

    if not request.user or not request.user.is_authenticated:
        return Response({"error": "Hisobingizga kiring."}, status=status.HTTP_401_UNAUTHORIZED)

    title = str(request.data.get("title") or request.data.get("question") or "").strip()
    body = str(request.data.get("body") or request.data.get("content") or request.data.get("description") or "").strip()
    if not title or not body:
        return Response({"error": "Savol sarlavhasi va matni majburiy."}, status=status.HTTP_400_BAD_REQUEST)
    post = DiscussionPost.objects.create(
        author=request.user,
        title=title[:200],
        body=body,
        category=str(request.data.get("category", "Umumiy")).strip() or "Umumiy",
        topic_tags=[
            str(tag).strip()
            for tag in (
                request.data.get("topicTags")
                or request.data.get("tags")
                or []
            )
            if str(tag).strip()
        ] if isinstance(request.data.get("topicTags") or request.data.get("tags") or [], list) else [],
    )
    return Response({"discussion": serialize_discussion(post, request.user)}, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def discussion_upvote_view(request, post_id: int):
    post = DiscussionPost.objects.filter(id=post_id).first()
    if not post:
        return Response({"error": "Savol topilmadi."}, status=status.HTTP_404_NOT_FOUND)
    if post.upvotes.filter(id=request.user.id).exists():
        post.upvotes.remove(request.user)
    else:
        post.upvotes.add(request.user)
    return Response({"discussion": serialize_discussion(post, request.user)})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def discussion_reply_view(request, post_id: int):
    post = DiscussionPost.objects.filter(id=post_id).first()
    if not post:
        return Response({"error": "Savol topilmadi."}, status=status.HTTP_404_NOT_FOUND)
    body = str(request.data.get("body", "")).strip()
    if not body:
        return Response({"error": "Javob matni bo'sh bo'lmasin."}, status=status.HTTP_400_BAD_REQUEST)
    reply = DiscussionReply.objects.create(post=post, author=request.user, body=body)
    return Response({"reply": serialize_reply(reply), "discussion": serialize_discussion(post, request.user)}, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def discussion_solve_view(request, post_id: int):
    post = DiscussionPost.objects.filter(id=post_id).first()
    if not post:
        return Response({"error": "Savol topilmadi."}, status=status.HTTP_404_NOT_FOUND)
    if post.author_id != request.user.id and not request.user.is_staff:
        return Response({"error": "Faqat muallif hal qilindi deb belgilashi mumkin."}, status=status.HTTP_403_FORBIDDEN)
    post.solved = not post.solved
    post.save(update_fields=["solved"])
    return Response({"discussion": serialize_discussion(post, request.user)})


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def discussion_delete_view(request, post_id: int):
    post = DiscussionPost.objects.filter(id=post_id).first()
    if not post:
        return Response({"error": "Savol topilmadi."}, status=status.HTTP_404_NOT_FOUND)
    if post.author_id != request.user.id and not request.user.is_staff:
        return Response({"error": "Ruxsat yo'q."}, status=status.HTTP_403_FORBIDDEN)
    post.delete()
    return Response({"ok": True})


@api_view(["GET", "POST"])
@permission_classes([AllowAny])
def room_messages_view(request, room_id: str):
    if room_id not in VALID_ROOMS:
        return Response({"error": "Noto'g'ri xona."}, status=status.HTTP_404_NOT_FOUND)
    canonical_room = ROOM_ALIASES.get(room_id, room_id)

    if request.method == "GET":
        qs = RoomMessage.objects.select_related("author", "author__profile", "reply_to").filter(room_id=canonical_room)
        alias_ids = [alias for alias, target in ROOM_ALIASES.items() if target == canonical_room]
        if alias_ids:
            qs = RoomMessage.objects.select_related("author", "author__profile", "reply_to").filter(
                Q(room_id=canonical_room) | Q(room_id__in=alias_ids)
            )
        after = request.query_params.get("after")
        if after and after.isdigit():
            qs = qs.filter(id__gt=int(after))
        return Response({"messages": [serialize_room_message(m) for m in qs[:200]]})

    if not request.user or not request.user.is_authenticated:
        return Response({"error": "Xabar yuborish uchun hisobingizga kiring."}, status=status.HTTP_401_UNAUTHORIZED)

    message_data = request.data.copy()
    if not message_data.get("body"):
        message_data["body"] = message_data.get("content") or message_data.get("text") or message_data.get("message") or ""
    serializer = RoomMessageCreateSerializer(data=message_data)
    if not serializer.is_valid():
        return Response({"error": "Xabar matnini kiriting."}, status=status.HTTP_400_BAD_REQUEST)
    reply_to = None
    reply_id = serializer.validated_data.get("replyTo")
    if reply_id:
        reply_to = RoomMessage.objects.filter(id=reply_id).filter(
            Q(room_id=canonical_room) | Q(room_id__in=[a for a, t in ROOM_ALIASES.items() if t == canonical_room])
        ).first()
        if not reply_to:
            return Response({"error": "Javob berilayotgan xabar topilmadi."}, status=status.HTTP_404_NOT_FOUND)
    msg = RoomMessage.objects.create(
        room_id=canonical_room,
        author=request.user,
        body=serializer.validated_data["body"],
        reply_to=reply_to,
    )
    return Response({"message": serialize_room_message(msg)}, status=status.HTTP_201_CREATED)


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def room_message_delete_view(request, room_id: str, msg_id: int):
    canonical_room = ROOM_ALIASES.get(room_id, room_id)
    alias_ids = [alias for alias, target in ROOM_ALIASES.items() if target == canonical_room]
    msg = RoomMessage.objects.filter(id=msg_id).filter(
        Q(room_id=canonical_room) | Q(room_id__in=alias_ids)
    ).first()
    if not msg:
        return Response({"error": "Xabar topilmadi."}, status=status.HTTP_404_NOT_FOUND)
    if msg.author_id != request.user.id and not request.user.is_staff:
        return Response({"error": "Ruxsat yo'q."}, status=status.HTTP_403_FORBIDDEN)
    msg.delete()
    return Response({"ok": True})


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def direct_messages_view(request):
    if request.method == "GET":
        qs = DirectMessage.objects.select_related("sender", "receiver").filter(
            Q(sender=request.user) | Q(receiver=request.user)
        )
        peer_id = request.query_params.get("peerId")
        if not peer_id:
            peer_id = (
                request.query_params.get("peer")
                or request.query_params.get("userId")
                or request.query_params.get("receiverId")
            )
        if peer_id and peer_id.isdigit():
            pid = int(peer_id)
            qs = qs.filter(
                Q(sender=request.user, receiver_id=pid)
                | Q(sender_id=pid, receiver=request.user)
            )
        after = request.query_params.get("after")
        if after and after.isdigit():
            qs = qs.filter(id__gt=int(after))
        return Response({"messages": [serialize_direct_message(m) for m in qs[:300]]})

    message_data = request.data.copy()
    if "receiverId" not in message_data:
        for key in ("peerId", "recipientId", "userId", "receiver"):
            if message_data.get(key) not in (None, ""):
                message_data["receiverId"] = message_data[key]
                break
    if not message_data.get("body"):
        message_data["body"] = message_data.get("content") or message_data.get("text") or message_data.get("message") or ""
    serializer = DirectMessageCreateSerializer(data=message_data)
    if not serializer.is_valid():
        return Response({"error": "Qabul qiluvchi va xabar matni majburiy."}, status=status.HTTP_400_BAD_REQUEST)

    receiver = User.objects.filter(id=serializer.validated_data["receiverId"]).first()
    if not receiver:
        return Response({"error": "Foydalanuvchi topilmadi."}, status=status.HTTP_404_NOT_FOUND)
    msg = DirectMessage.objects.create(sender=request.user, receiver=receiver, body=serializer.validated_data["body"])
    return Response({"message": serialize_direct_message(msg)}, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def direct_messages_mark_read_view(request, peer_id: int):
    updated = DirectMessage.objects.filter(sender_id=peer_id, receiver=request.user, read=False).update(read=True)
    return Response({"updated": updated})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def direct_message_threads_view(request):
    messages = DirectMessage.objects.select_related("sender", "receiver").filter(
        Q(sender=request.user) | Q(receiver=request.user)
    ).order_by("-created_at")
    peers = {}
    for message in messages:
        peer = message.receiver if message.sender_id == request.user.id else message.sender
        if peer.id not in peers:
            peers[peer.id] = {
                "peerId": peer.id,
                "peerUsername": peer.username,
                "peerName": full_name_of(peer),
                "lastMessage": serialize_direct_message(message),
                "unreadCount": DirectMessage.objects.filter(sender=peer, receiver=request.user, read=False).count(),
            }
    return Response({"threads": list(peers.values())})


@api_view(["POST"])
@permission_classes([AllowAny])
def ai_recommend_view(request):
    answers = request.data.get("answers", [])
    if not isinstance(answers, list) or len(answers) != 5:
        return Response({"error": "Tavsiya testi uchun aynan 5 ta javob kerak."}, status=status.HTTP_400_BAD_REQUEST)

    prompt = (
        "Sen o'zbek tilidagi ta'lim va kasb yo'nalishi maslahatchisisan. "
        "Quyidagi 5 ta test javobiga asoslanib tabiiy o'zbekcha, aniq JSON formatda qaytar. "
        "Majburiy top-level maydonlar: overallSummary; topCareers (eng mos 3 ta element); recommendedUzUniversities; "
        "recommendedInternationalUniversities; actionPlan. Har bir topCareers elementi: track, matchPercentage, reasoning, "
        "skills, roadmapTrackId. Universitet elementlari: name, grantOutlook. actionPlan - konkret bosqichlar ro'yxati.\n"
        f"Javoblar: {json.dumps(answers, ensure_ascii=False)}"
    )
    try:
        raw = _call_gemini(prompt)
        parsed = _extract_json(raw)
        if not parsed:
            return Response({"error": "AI javobini tahlil qilib bo'lmadi."}, status=status.HTTP_502_BAD_GATEWAY)
        recs = parsed.get("topCareers") or parsed.get("recommendations") or []
        if request.user and request.user.is_authenticated:
            profile, _ = UserProfile.objects.get_or_create(user=request.user)
            profile.recommended_fields = recs
            profile.ai_answers = answers
            profile.latest_ai_recommendation = parsed
            profile.save(update_fields=["recommended_fields", "ai_answers", "latest_ai_recommendation", "updated_at"])
        return Response({"recommendation": parsed, "recommendations": recs})
    except RuntimeError as exc:
        return Response({"error": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    except Exception:
        return Response(
            {"error": "Gemini xizmatiga ulanib bo'lmadi. API kaliti, internet ulanishi yoki kalit huquqlarini tekshiring."},
            status=status.HTTP_502_BAD_GATEWAY,
        )


@api_view(["POST"])
@permission_classes([AllowAny])
def ai_analyze_view(request):
    text = str(request.data.get("text", "")).strip()
    if len(text) < 10:
        return Response({"error": "Qiziqishlaringizni kamida 10 ta belgi bilan yozing."}, status=status.HTTP_400_BAD_REQUEST)

    prompt = (
        "Sen o'zbek tilidagi ta'lim maslahatchisisan. Quyidagi matnni tahlil qil va JSON qaytar:\n"
        '{"summary":"...","topFields":["...","...","..."],"strengths":["..."],"actionPlan":["..."]}\n'
        f"Matn: {text}"
    )
    try:
        raw = _call_gemini(prompt)
        parsed = _extract_json(raw)
        if not parsed:
            return Response({"error": "AI tahlil javobini o'qib bo'lmadi."}, status=status.HTTP_502_BAD_GATEWAY)
        if request.user and request.user.is_authenticated:
            profile, _ = UserProfile.objects.get_or_create(user=request.user)
            profile.latest_ai_recommendation = parsed
            profile.save(update_fields=["latest_ai_recommendation", "updated_at"])
        return Response({"analysis": parsed})
    except RuntimeError as exc:
        return Response({"error": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    except Exception:
        return Response(
            {"error": "Gemini xizmatiga ulanib bo'lmadi. API kaliti, internet ulanishi yoki kalit huquqlarini tekshiring."},
            status=status.HTTP_502_BAD_GATEWAY,
        )


@api_view(["GET"])
@permission_classes([IsAdminProfile])
def admin_overview_view(request):
    verifications = TeacherVerification.objects.select_related("user").all()
    return Response(
        {
            "stats": {
                "users": User.objects.count(),
                "universities": University.objects.count(),
                "lessons": Lesson.objects.count(),
                "discussions": DiscussionPost.objects.count(),
                "pendingTeachers": verifications.filter(status="pending").count(),
            },
            "teacherVerifications": [serialize_verification(v, request) for v in verifications],
        }
    )


@api_view(["POST"])
@permission_classes([IsAdminProfile])
def admin_teacher_decision_view(request, ver_id: int):
    ver = TeacherVerification.objects.select_related("user", "user__profile").filter(id=ver_id).first()
    if not ver:
        return Response({"error": "Ariza topilmadi."}, status=status.HTTP_404_NOT_FOUND)
    decision = str(request.data.get("decision", "")).strip()
    if decision not in ("approved", "rejected"):
        return Response({"error": "decision faqat approved yoki rejected bo'lishi mumkin."}, status=status.HTTP_400_BAD_REQUEST)
    ver.status = decision
    ver.note = str(request.data.get("note", "")).strip()
    ver.reviewed_at = timezone.now()
    ver.reviewed_by = request.user
    ver.save()
    profile = ver.user.profile
    profile.role = "teacher" if decision == "approved" else "student"
    profile.save(update_fields=["role", "updated_at"])
    return Response({"verification": serialize_verification(ver, request)})


@api_view(["POST"])
@permission_classes([IsAdminProfile])
def admin_university_create_view(request):
    name = str(request.data.get("name", "")).strip()
    country = str(request.data.get("country", "")).strip()
    if not name or not country:
        return Response({"error": "Nomi va mamlakat majburiy."}, status=status.HTTP_400_BAD_REQUEST)
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:50] or "uni"
    code = f"uni-{slug}"
    if University.objects.filter(code=code).exists():
        code = f"{code}-{University.objects.count() + 1}"
    def safe_int(value, default=0):
        try:
            return int(value)
        except (TypeError, ValueError):
            return default
    def safe_float(value, default=0.0):
        try:
            return float(value)
        except (TypeError, ValueError):
            return default
    uni = University.objects.create(
        code=code,
        name=name,
        country=country,
        city=str(request.data.get("city", "")).strip(),
        region=request.data.get("region", "uz") if request.data.get("region") in ("uz", "abroad") else "abroad",
        ranking_tier=str(request.data.get("rankingTier", "Mos")).strip() or "Mos",
        tuition_usd=max(0, safe_int(request.data.get("tuitionUsd"), 0)),
        min_gpa=safe_float(request.data.get("minGpa"), 3.0),
        ielts_min=safe_float(request.data.get("ieltsMin"), 6.0),
        sat_min=safe_int(request.data.get("satMin"), 0),
        toefl_min=safe_float(request.data.get("toeflMin"), 0),
        cefr_min=str(request.data.get("cefrMin", "")).strip(),
        scholarship_details=str(request.data.get("scholarshipDetails", "")).strip(),
        acceptance_rate=safe_float(request.data.get("acceptanceRate"), None),
        annual_intake=safe_int(request.data.get("annualIntake"), None),
        programs=request.data.get("programs") if isinstance(request.data.get("programs"), list) else [],
        ownership=str(request.data.get("ownership", "")).strip(),
        founded_year=safe_int(request.data.get("foundedYear"), None),
        campus_image=str(request.data.get("campusImage", "")).strip(),
        scholarship_available=bool(request.data.get("scholarshipAvailable", False)),
        website=str(request.data.get("website", "")).strip(),
        description=str(request.data.get("description", "")).strip(),
    )
    return Response({"university": serialize_university(uni)}, status=status.HTTP_201_CREATED)


@api_view(["DELETE"])
@permission_classes([IsAdminProfile])
def admin_university_delete_view(request, code: str):
    uni = University.objects.filter(code=code).first()
    if not uni:
        return Response({"error": "Universitet topilmadi."}, status=status.HTTP_404_NOT_FOUND)
    uni.delete()
    return Response({"ok": True})


@api_view(["POST"])
@permission_classes([IsAdminProfile])
def admin_field_create_view(request):
    code = str(request.data.get("code") or request.data.get("id") or "").strip().lower()
    name = str(request.data.get("name", "")).strip()
    if not code or not name:
        return Response({"error": "Fan kodi va nomi majburiy."}, status=status.HTTP_400_BAD_REQUEST)
    if UniversityField.objects.filter(code=code).exists():
        return Response({"error": "Bu fan kodi mavjud."}, status=status.HTTP_409_CONFLICT)
    field = UniversityField.objects.create(
        code=code,
        name=name,
        category=str(request.data.get("category", "Umumiy")).strip(),
        description=str(request.data.get("description", "")).strip(),
    )
    return Response({"field": serialize_field(field)}, status=status.HTTP_201_CREATED)


@api_view(["DELETE"])
@permission_classes([IsAdminProfile])
def admin_field_delete_view(request, code: str):
    field = UniversityField.objects.filter(code=code).first()
    if not field:
        return Response({"error": "Fan topilmadi."}, status=status.HTTP_404_NOT_FOUND)
    field.delete()
    return Response({"ok": True})


@api_view(["POST"])
@permission_classes([IsAdminProfile])
def admin_ranking_create_view(request):
    university_code = str(request.data.get("universityCode") or request.data.get("university") or "").strip()
    field_code = str(request.data.get("fieldCode") or request.data.get("field") or "").strip()
    uni = University.objects.filter(code=university_code).first()
    field = UniversityField.objects.filter(code=field_code).first()
    if not uni or not field:
        return Response({"error": "Universitet yoki fan topilmadi."}, status=status.HTTP_404_NOT_FOUND)
    try:
        rank = max(0, int(request.data.get("rank") or 0))
        year = max(0, int(request.data.get("year") or 2026))
    except (TypeError, ValueError):
        return Response({"error": "Reyting ma'lumotlari noto'g'ri."}, status=status.HTTP_400_BAD_REQUEST)
    ranking, _ = FieldRanking.objects.update_or_create(
        university=uni,
        field=field,
        defaults={"rank": rank, "source": str(request.data.get("source", "")).strip(), "year": year},
    )
    uni.refresh_from_db()
    return Response({"ranking": {"id": ranking.id, "university": uni.code, "field": field.code, "rank": rank, "source": ranking.source, "year": year}})


@api_view(["DELETE"])
@permission_classes([IsAdminProfile])
def admin_ranking_delete_view(request, ranking_id: int):
    ranking = FieldRanking.objects.filter(id=ranking_id).first()
    if not ranking:
        return Response({"error": "Reyting topilmadi."}, status=status.HTTP_404_NOT_FOUND)
    ranking.delete()
    return Response({"ok": True})


@api_view(["DELETE"])
@permission_classes([IsAdminProfile])
def admin_user_delete_view(request, user_id: int):
    user = User.objects.filter(id=user_id).first()
    if not user:
        return Response({"error": "Foydalanuvchi topilmadi."}, status=status.HTTP_404_NOT_FOUND)
    if user.is_superuser:
        return Response({"error": "Bosh administratorni o'chirib bo'lmaydi."}, status=status.HTTP_403_FORBIDDEN)
    user.delete()
    return Response({"ok": True})


@api_view(["DELETE"])
@permission_classes([IsAdminProfile])
def admin_lesson_delete_view(request, lesson_id: int):
    lesson = Lesson.objects.filter(id=lesson_id).first()
    if not lesson:
        return Response({"error": "Dars topilmadi."}, status=status.HTTP_404_NOT_FOUND)
    lesson.delete()
    return Response({"ok": True})


@api_view(["DELETE"])
@permission_classes([IsAdminProfile])
def admin_discussion_delete_view(request, post_id: int):
    post = DiscussionPost.objects.filter(id=post_id).first()
    if not post:
        return Response({"error": "Savol topilmadi."}, status=status.HTTP_404_NOT_FOUND)
    post.delete()
    return Response({"ok": True})


@api_view(["DELETE"])
@permission_classes([IsAdminProfile])
def admin_room_message_delete_view(request, msg_id: int):
    msg = RoomMessage.objects.filter(id=msg_id).first()
    if not msg:
        return Response({"error": "Xabar topilmadi."}, status=status.HTTP_404_NOT_FOUND)
    msg.delete()
    return Response({"ok": True})