from rest_framework.authentication import TokenAuthentication
from rest_framework.exceptions import AuthenticationFailed


class BearerOrTokenAuthentication(TokenAuthentication):
    """Accept both `Authorization: Token <key>` and `Authorization: Bearer <key>`."""

    keyword = "Token"

    def authenticate(self, request):
        auth_header = request.META.get("HTTP_AUTHORIZATION", "")
        if not auth_header:
            auth_header = request.META.get("HTTP_X_AUTHORIZATION", "")
        if not auth_header:
            raw_token = request.META.get("HTTP_X_AUTH_TOKEN", "")
            if raw_token:
                auth_header = f"Token {raw_token}"
        if not auth_header:
            auth_header = request.META.get("X_AUTHORIZATION", "")
        if not auth_header:
            for cookie_name in ("auth_token", "token", "access_token"):
                token = request.COOKIES.get(cookie_name)
                if token:
                    auth_header = f"Token {token}"
                    break
        if not auth_header:
            return None
        parts = auth_header.split()
        if len(parts) != 2:
            return None
        scheme, key = parts[0], parts[1]
        if scheme.lower() not in ("token", "bearer"):
            return None
        if key.lower() in ("", "undefined", "null", "none"):
            return None
        try:
            return self.authenticate_credentials(key)
        except AuthenticationFailed:
            return None