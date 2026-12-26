from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase


class AuthenticationApiTests(APITestCase):
    def test_register_login_profile_and_certificates(self):
        register = self.client.post("/api/auth/register/", {
            "username": "test_student",
            "password": "secret123",
            "fullName": "Test Student",
            "role": "student",
        }, format="json")
        self.assertEqual(register.status_code, 201)
        token = register.data["token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        profile = self.client.patch("/api/auth/profile/", {"city": "Toshkent", "gpa": 4.1}, format="json")
        self.assertEqual(profile.status_code, 200)
        self.assertEqual(profile.data["user"]["city"], "Toshkent")
        certificate = self.client.post("/api/auth/certificates/", {
            "title": "IELTS", "issuer": "British Council", "score": "7.0", "year": 2026,
        }, format="json")
        self.assertEqual(certificate.status_code, 201)

        cert_id = certificate.data["certificate"]["id"]
        self.assertEqual(self.client.delete(f"/api/auth/certificates/{cert_id}/").status_code, 200)

        login = self.client.post("/api/auth/login/", {"username": "test_student", "password": "secret123"}, format="json")
        self.assertEqual(login.status_code, 200)