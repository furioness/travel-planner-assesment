from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITransactionTestCase

User = get_user_model()


@override_settings(ALLOWED_HOSTS=["testserver", "localhost"])
class UserAuthApiTests(APITransactionTestCase):
    def test_register_login_and_logout(self):
        register_response = self.client.post(
            "/api/auth/register/",
            {"username": "charlie", "password": "password123"},
            format="json",
        )
        self.assertEqual(register_response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(username="charlie").exists())

        login_response = self.client.post(
            "/api/auth/login/",
            {"username": "charlie", "password": "password123"},
            format="json",
        )
        self.assertEqual(login_response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            int(self.client.session["_auth_user_id"]),
            User.objects.get(username="charlie").pk,
        )

        logout_response = self.client.post("/api/auth/logout/", format="json")
        self.assertEqual(logout_response.status_code, status.HTTP_204_NO_CONTENT)
