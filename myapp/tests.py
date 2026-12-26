from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import override_settings
from rest_framework.test import APITestCase

from authentication.models import PlatformAdmin, TeacherVerification, UserProfile


class YolchiApiTests(APITestCase):
    def setUp(self):
        call_command("seed_reference_data")
        self.user = get_user_model().objects.create_user(username="api_student", password="secret123")
        UserProfile.objects.create(user=self.user, role="student")
        token_response = self.client.post("/api/auth/login/", {"username": "api_student", "password": "secret123"}, format="json")
        self.token = token_response.data["token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token}")

    def test_universities_and_roadmap(self):
        universities = self.client.get("/api/universities/")
        self.assertEqual(universities.status_code, 200)
        self.assertGreaterEqual(len(universities.data["universities"]), 14)
        progress = self.client.post("/api/auth/roadmap-progress/", {"roadmapId": "it", "topicId": "topic-1", "done": True}, format="json")
        self.assertEqual(progress.status_code, 200)
        self.assertIn("topic-1", progress.data["roadmapProgress"]["it"])

    def test_lesson_chat_dm_and_admin(self):
        teacher = get_user_model().objects.create_user(username="api_teacher", password="secret123")
        profile = UserProfile.objects.create(user=teacher, role="teacher")
        TeacherVerification.objects.create(
            user=teacher, status="approved", subject="Matematika",
            certificate_name="IELTS", certificate_issuer="Test",
            certificate_score="7.0", credential_id="CERT-1",
        )
        teacher_token = self.client.post("/api/auth/login/", {"username": "api_teacher", "password": "secret123"}, format="json").data["token"]

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {teacher_token}")
        lesson = self.client.post("/api/lessons/", {
            "title": "Algebra", "subject": "Matematika", "description": "Test lesson",
            "priceUzs": 50000, "durationMinutes": 90, "maxSeats": 15,
        }, format="json")
        self.assertEqual(lesson.status_code, 201)

        room = self.client.post("/api/chat/rooms/matematika/messages/", {"body": "Salom"}, format="json")
        self.assertEqual(room.status_code, 201)
        room_get = self.client.get("/api/chat/rooms/math/messages/?after=0")
        self.assertEqual(room_get.status_code, 200)

        dm = self.client.post("/api/messages/", {"receiverId": self.user.id, "body": "Salom student"}, format="json")
        self.assertEqual(dm.status_code, 201)

        setup = self.client.post("/api/admin/setup/", {"passcode": "admin123"}, format="json")
        self.assertEqual(setup.status_code, 201)
        admin_token = setup.data["token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {admin_token}")
        overview = self.client.get("/api/admin/overview/")
        self.assertEqual(overview.status_code, 200)

    def test_ai_validation(self):
        response = self.client.post("/api/ai/recommend/", {"answers": ["A"]}, format="json")
        self.assertEqual(response.status_code, 400)
        with override_settings(GEMINI_API_KEY=""):
            missing_key = self.client.post(
                "/api/ai/recommend/",
                {"answers": ["A", "B", "C", "D", "E"]},
                format="json",
            )
            self.assertEqual(missing_key.status_code, 503)
            self.assertIn("GEMINI_API_KEY", str(missing_key.data["error"]))

    def test_discussions_and_messages_contract(self):
        created = self.client.post(
            "/api/discussions/",
            {"question": "Qanday boshlash kerak?", "content": "Dasturlashni qayerdan o'rgansam bo'ladi?", "tags": ["IT"]},
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        post_id = created.data["discussion"]["id"]
        self.assertEqual(created.data["discussion"]["topicTags"], ["IT"])

        self.client.credentials()
        self.assertEqual(self.client.get("/api/discussions/").status_code, 200)
        self.assertEqual(self.client.get("/api/chat/rooms/programming/messages/").status_code, 200)
        self.assertEqual(
            self.client.post("/api/chat/rooms/programming/messages/", {"text": "Hello"}, format="json").status_code,
            401,
        )

        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token}")
        reply = self.client.post(f"/api/discussions/{post_id}/reply/", {"body": "Python bilan boshlang"}, format="json")
        self.assertEqual(reply.status_code, 201)

        sent = self.client.post(
            "/api/messages/",
            {"peerId": self.user.id, "content": "O'zimga test xabar"},
            format="json",
        )
        self.assertEqual(sent.status_code, 201)
        filtered = self.client.get(f"/api/messages/?peer={self.user.id}")
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual(len(filtered.data["messages"]), 1)