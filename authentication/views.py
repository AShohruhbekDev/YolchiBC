from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.hashers import check_password, make_password
from django.utils.crypto import get_random_string
from django.db import transaction
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .models import Certificate, PlatformAdmin, TeacherVerification, UserProfile
from .serializers import (
    ProfileUpdateSerializer,
    RegisterSerializer,
    serialize_certificate,
    serialize_directory_user,
    serialize_user,
    serialize_verification,
)

User = get_user_model()


def _split_name(full_name: str):
    parts = (full_name or "").strip().split(None, 1)
    first = parts[0] if parts else ""
    last = parts[1] if len(parts) > 1 else ""
    return first, last


@api_view(["POST"])
@permission_classes([AllowAny])
def register_view(request):
    serializer = RegisterSerializer(data=request.data)
    if not serializer.is_valid():
        return Response({"error": "Ma'lumotlarni tekshiring.", "details": serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

    data = serializer.validated_data
    username = data["username"]
    if User.objects.filter(username__iexact=username).exists():
        return Response({"error": "Bu username band."}, status=status.HTTP_409_CONFLICT)

    first_name, last_name = _split_name(data.get("fullName", ""))
    wants_teacher = data.get("role") == "teacher"

    with transaction.atomic():
        user = User.objects.create_user(
            username=username,
            email=data.get("email", ""),
            password=data["password"],
            first_name=first_name,
            last_name=last_name,
        )
        UserProfile.objects.create(
            user=user,
            role="teacher" if wants_teacher else "student",
            city=data.get("city", ""),
        )
        if wants_teacher:
            uploaded = request.FILES.get("certificateFile")
            TeacherVerification.objects.create(
                user=user,
                status="pending",
                subject=data["subject"].strip(),
                certificate_name=data["certificateName"].strip(),
                certificate_issuer=data["certificateIssuer"].strip(),
                certificate_score=data["certificateScore"].strip(),
                credential_id=data["credentialId"].strip(),
                experience_years=data.get("experienceYears", 0),
                file=uploaded,
                file_name=uploaded.name if uploaded else "",
            )
            Certificate.objects.create(
                user=user,
                title=data["certificateName"].strip(),
                issuer=data["certificateIssuer"].strip(),
                score=data["certificateScore"].strip(),
                credential_id=data["credentialId"].strip(),
                file=uploaded,
                file_name=uploaded.name if uploaded else "",
            )
        token, _ = Token.objects.get_or_create(user=user)

    return Response(
        {
            "token": token.key,
            "user": serialize_user(user, request),
            "message": (
                "Ariza yuborildi. Ustoz sertifikatingiz admin tomonidan tekshirilgach dars e'lon qila olasiz."
                if wants_teacher
                else "Ro'yxatdan o'tish muvaffaqiyatli."
            ),
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def login_view(request):
    username = str(request.data.get("username", "")).strip().lower()
    password = str(request.data.get("password", ""))
    if not username or not password:
        return Response({"error": "Username va parolni kiriting."}, status=status.HTTP_400_BAD_REQUEST)

    user = authenticate(username=username, password=password)
    if not user:
        matched = User.objects.filter(username__iexact=username).first()
        if matched and matched.check_password(password):
            user = matched
    if not user:
        return Response({"error": "Username yoki parol noto'g'ri."}, status=status.HTTP_401_UNAUTHORIZED)

    UserProfile.objects.get_or_create(user=user)
    token, _ = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "user": serialize_user(user, request)})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout_view(request):
    Token.objects.filter(user=request.user).delete()
    return Response({"ok": True})


@api_view(["GET", "PATCH", "PUT"])
@permission_classes([IsAuthenticated])
def profile_view(request):
    user = request.user
    profile, _ = UserProfile.objects.get_or_create(user=user)

    if request.method == "GET":
        return Response({"user": serialize_user(user, request)})

    serializer = ProfileUpdateSerializer(data=request.data, partial=True)
    if not serializer.is_valid():
        return Response({"error": "Profil ma'lumotlari noto'g'ri.", "details": serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

    data = serializer.validated_data
    if "fullName" in data:
        user.first_name, user.last_name = _split_name(data["fullName"])
    if "email" in data:
        user.email = data["email"]
    user.save()

    field_map = {
        "bio": "bio",
        "city": "city",
        "school": "school",
        "grade": "grade",
        "headline": "headline",
        "gpa": "gpa",
        "budgetUsd": "budget_usd",
        "interests": "interests",
    }
    for src, dst in field_map.items():
        if src in data:
            setattr(profile, dst, data[src])
    profile.save()

    return Response({"user": serialize_user(user, request)})


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def teacher_verification_view(request):
    user = request.user
    if request.method == "GET":
        ver = getattr(user, "teacher_verification", None)
        return Response({"teacherVerification": serialize_verification(ver, request)})

    required = ["subject", "certificateName", "certificateIssuer", "certificateScore", "credentialId"]
    missing = [k for k in required if not str(request.data.get(k, "")).strip()]
    if missing:
        return Response({"error": "Barcha majburiy sertifikat maydonlarini to'ldiring.", "missing": missing}, status=status.HTTP_400_BAD_REQUEST)

    uploaded = request.FILES.get("certificateFile")
    try:
        exp_years = max(0, int(request.data.get("experienceYears") or 0))
    except (TypeError, ValueError):
        exp_years = 0

    ver, _ = TeacherVerification.objects.update_or_create(
        user=user,
        defaults={
            "status": "pending",
            "subject": str(request.data["subject"]).strip(),
            "certificate_name": str(request.data["certificateName"]).strip(),
            "certificate_issuer": str(request.data["certificateIssuer"]).strip(),
            "certificate_score": str(request.data["certificateScore"]).strip(),
            "credential_id": str(request.data["credentialId"]).strip(),
            "experience_years": exp_years,
            "note": "",
            "reviewed_at": None,
            "reviewed_by": None,
            **({"file": uploaded, "file_name": uploaded.name} if uploaded else {}),
        },
    )
    return Response(
        {"teacherVerification": serialize_verification(ver, request), "user": serialize_user(user, request)},
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def certificate_create_view(request):
    title = str(request.data.get("title", "")).strip()
    issuer = str(request.data.get("issuer", "")).strip()
    score = str(request.data.get("score", "")).strip()
    if not title or not issuer or not score:
        return Response({"error": "Nomi, tashkilot va ball kiritilishi shart."}, status=status.HTTP_400_BAD_REQUEST)

    try:
        year = int(request.data.get("year") or 2025)
    except (TypeError, ValueError):
        year = 2025

    uploaded = request.FILES.get("file")
    cert = Certificate.objects.create(
        user=request.user,
        title=title,
        issuer=issuer,
        score=score,
        credential_id=str(request.data.get("credentialId", "")).strip(),
        year=year,
        file=uploaded,
        file_name=uploaded.name if uploaded else "",
    )
    return Response({"certificate": serialize_certificate(cert, request)}, status=status.HTTP_201_CREATED)


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def certificate_delete_view(request, cert_id: int):
    cert = Certificate.objects.filter(id=cert_id, user=request.user).first()
    if not cert:
        return Response({"error": "Sertifikat topilmadi."}, status=status.HTTP_404_NOT_FOUND)
    cert.delete()
    return Response({"ok": True})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def toggle_saved_university_view(request, uni_id: str):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    saved = list(profile.saved_universities or [])
    if uni_id in saved:
        saved.remove(uni_id)
        is_saved = False
    else:
        saved.append(uni_id)
        is_saved = True
    profile.saved_universities = saved
    profile.save(update_fields=["saved_universities", "updated_at"])
    return Response({"savedUniversities": saved, "saved": is_saved})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def roadmap_progress_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    roadmap_id = str(request.data.get("roadmapId", "")).strip()
    topic_id = str(request.data.get("topicId", "")).strip()
    done = bool(request.data.get("done", True))
    if not roadmap_id or not topic_id:
        return Response({"error": "roadmapId va topicId kerak."}, status=status.HTTP_400_BAD_REQUEST)

    progress = dict(profile.roadmap_progress or {})
    completed = set(progress.get(roadmap_id, []))
    if done:
        completed.add(topic_id)
    else:
        completed.discard(topic_id)
    progress[roadmap_id] = sorted(completed)
    profile.roadmap_progress = progress
    profile.save(update_fields=["roadmap_progress", "updated_at"])
    return Response({"roadmapProgress": progress})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def upgrade_plan_view(request):
    plan = str(request.data.get("plan", "")).strip()
    if plan not in ("free", "pro", "mentor"):
        return Response({"error": "Noto'g'ri tarif."}, status=status.HTTP_400_BAD_REQUEST)
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    profile.plan = plan
    profile.save(update_fields=["plan", "updated_at"])
    return Response({"user": serialize_user(request.user, request)})


def _ensure_admin_user():
    user = User.objects.filter(username="__yolchi_admin__").first()
    if not user:
        user = User.objects.create_user(
            username="__yolchi_admin__",
            email="",
            password=get_random_string(length=32),
        )
    user.is_staff = True
    user.is_superuser = True
    user.save(update_fields=["is_staff", "is_superuser"])
    profile, _ = UserProfile.objects.get_or_create(user=user)
    profile.role = "admin"
    profile.save(update_fields=["role", "updated_at"])
    return user


@api_view(["GET"])
@permission_classes([AllowAny])
def admin_status_view(request):
    return Response({"configured": PlatformAdmin.objects.exists()})


@api_view(["POST"])
@permission_classes([AllowAny])
def admin_setup_view(request):
    passcode = str(request.data.get("passcode", "")).strip()
    if len(passcode) < 6:
        return Response({"error": "Parol kamida 6 ta belgidan iborat bo'lsin."}, status=status.HTTP_400_BAD_REQUEST)
    credential = PlatformAdmin.objects.first()
    if credential:
        return Response({"error": "Administrator paroli allaqachon sozlangan."}, status=status.HTTP_409_CONFLICT)
    credential = PlatformAdmin.objects.create(passcode_hash=make_password(passcode))
    user = _ensure_admin_user()
    token, _ = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "configured": True, "message": "Administrator paroli sozlandi."}, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([AllowAny])
def admin_login_view(request):
    passcode = str(request.data.get("passcode", "")).strip()
    credential = PlatformAdmin.objects.first()
    if not credential or not check_password(passcode, credential.passcode_hash):
        return Response({"error": "Administrator paroli noto'g'ri."}, status=status.HTTP_401_UNAUTHORIZED)
    user = _ensure_admin_user()
    token, _ = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "ok": True})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def admin_logout_view(request):
    if not (request.user.is_staff or getattr(request.user.profile, "role", "") == "admin"):
        return Response({"error": "Administrator emas."}, status=status.HTTP_403_FORBIDDEN)
    Token.objects.filter(user=request.user).delete()
    return Response({"ok": True})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def directory_view(request):
    users = User.objects.select_related("profile").order_by("username")
    return Response({"users": [serialize_directory_user(u) for u in users if hasattr(u, "profile")]})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def user_by_username_view(request, username: str):
    user = User.objects.select_related("profile").filter(username__iexact=username).first()
    if not user:
        return Response({"error": "Foydalanuvchi topilmadi."}, status=status.HTTP_404_NOT_FOUND)
    return Response({"user": serialize_directory_user(user)})