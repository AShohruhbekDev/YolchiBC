from rest_framework import serializers


def full_name_of(user) -> str:
    full = f"{user.first_name} {user.last_name}".strip()
    return full or user.username


def serialize_certificate(cert, request=None) -> dict:
    file_url = ""
    if cert.file:
        file_url = request.build_absolute_uri(cert.file.url) if request else cert.file.url
    return {
        "id": cert.id,
        "title": cert.title,
        "issuer": cert.issuer,
        "score": cert.score,
        "credentialId": cert.credential_id,
        "year": cert.year,
        "fileName": cert.file_name,
        "fileUrl": file_url,
        "createdAt": cert.created_at.isoformat(),
    }


def serialize_verification(ver, request=None):
    if not ver:
        return None
    file_url = ""
    if ver.file:
        file_url = request.build_absolute_uri(ver.file.url) if request else ver.file.url
    return {
        "id": ver.id,
        "userId": ver.user_id,
        "username": ver.user.username,
        "fullName": full_name_of(ver.user),
        "status": ver.status,
        "subject": ver.subject,
        "certificateName": ver.certificate_name,
        "certificateIssuer": ver.certificate_issuer,
        "certificateScore": ver.certificate_score,
        "credentialId": ver.credential_id,
        "fileName": ver.file_name,
        "fileUrl": file_url,
        "experienceYears": ver.experience_years,
        "note": ver.note,
        "submittedAt": ver.submitted_at.isoformat(),
        "reviewedAt": ver.reviewed_at.isoformat() if ver.reviewed_at else None,
    }


def serialize_user(user, request=None) -> dict:
    profile = user.profile
    ver = getattr(user, "teacher_verification", None)
    certs = [serialize_certificate(c, request) for c in user.certificates.all()]
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "fullName": full_name_of(user),
        "role": "admin" if user.is_staff else profile.role,
        "plan": profile.plan,
        "bio": profile.bio,
        "city": profile.city,
        "school": profile.school,
        "grade": profile.grade,
        "headline": profile.headline,
        "gpa": profile.gpa,
        "budgetUsd": profile.budget_usd,
        "interests": profile.interests or [],
        "savedUniversities": profile.saved_universities or [],
        "roadmapProgress": profile.roadmap_progress or {},
        "recommendedFields": profile.recommended_fields or [],
        "aiAnswers": profile.ai_answers or [],
        "latestAiRecommendation": profile.latest_ai_recommendation or {},
        "certificates": certs,
        "teacherVerification": serialize_verification(ver, request),
        "isVerifiedTeacher": bool(
            user.is_staff
            or profile.role == "admin"
            or (profile.role == "teacher" and ver and ver.status == "approved")
        ),
        "createdAt": profile.created_at.isoformat(),
    }


def serialize_directory_user(user) -> dict:
    profile = user.profile
    ver = getattr(user, "teacher_verification", None)
    return {
        "id": user.id,
        "username": user.username,
        "fullName": full_name_of(user),
        "role": "admin" if user.is_staff else profile.role,
        "city": profile.city,
        "headline": profile.headline,
        "isVerifiedTeacher": bool(
            user.is_staff
            or profile.role == "admin"
            or (profile.role == "teacher" and ver and ver.status == "approved")
        ),
    }


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=60)
    password = serializers.CharField(min_length=6, write_only=True)
    email = serializers.EmailField(required=False, allow_blank=True, default="")
    fullName = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    role = serializers.ChoiceField(choices=["student", "teacher"], default="student")
    city = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    subject = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    certificateName = serializers.CharField(max_length=160, required=False, allow_blank=True, default="")
    certificateIssuer = serializers.CharField(max_length=160, required=False, allow_blank=True, default="")
    certificateScore = serializers.CharField(max_length=60, required=False, allow_blank=True, default="")
    credentialId = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    experienceYears = serializers.IntegerField(min_value=0, max_value=60, required=False, default=0)

    def validate_username(self, value):
        cleaned = value.strip().lower().replace(" ", "_")
        if len(cleaned) < 3:
            raise serializers.ValidationError("Username kamida 3 ta belgidan iborat bo'lsin.")
        return cleaned

    def validate(self, attrs):
        if attrs.get("role") == "teacher":
            required_fields = [
                ("subject", "Mutaxassislik fani kiritilishi shart."),
                ("certificateName", "Sertifikat nomi kiritilishi shart."),
                ("certificateIssuer", "Sertifikat beruvchi tashkilot kiritilishi shart."),
                ("certificateScore", "Sertifikat ball/darajasi kiritilishi shart."),
                ("credentialId", "Sertifikat ID raqami kiritilishi shart."),
            ]
            errors = {}
            for key, message in required_fields:
                if not str(attrs.get(key, "")).strip():
                    errors[key] = message
            if errors:
                raise serializers.ValidationError(errors)
        return attrs


class ProfileUpdateSerializer(serializers.Serializer):
    fullName = serializers.CharField(max_length=150, required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    bio = serializers.CharField(max_length=1000, required=False, allow_blank=True)
    city = serializers.CharField(max_length=120, required=False, allow_blank=True)
    school = serializers.CharField(max_length=160, required=False, allow_blank=True)
    grade = serializers.CharField(max_length=60, required=False, allow_blank=True)
    headline = serializers.CharField(max_length=180, required=False, allow_blank=True)
    gpa = serializers.FloatField(min_value=0, max_value=5, required=False, allow_null=True)
    budgetUsd = serializers.IntegerField(min_value=0, max_value=200000, required=False, allow_null=True)
    interests = serializers.ListField(
        child=serializers.CharField(max_length=80),
        required=False,
        max_length=20,
    )