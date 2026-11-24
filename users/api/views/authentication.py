from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.utils import timezone
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import (
    extend_schema,
    OpenApiParameter,
    OpenApiExample,
    OpenApiResponse
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.views import APIView
from django.conf import settings

from users.api.serializers.authentication import (
    RegistrationSerializer,
    LoginSerializer
)
from users.api.serializers.common import(
    APIErrorSerializer,
    LoginResponseSerializer
)
from users.services.session import (
    create_user_session,
    revoke_user_session
)


class RegistrationAPIView(generics.CreateAPIView):
    serializer_class = RegistrationSerializer
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        summary="User registration",
        description=(
                "Creates a new user account. "
                "An email verification message is sent after registration."
        ),
        request=RegistrationSerializer,
        responses={
            201: RegistrationSerializer,
            400: OpenApiResponse(
                description="Validation error. Invalid or missing registration data."
            ),
        },
        examples=[
            OpenApiExample(
                name="Registration request",
                description="Valid user registration data.",
                value={
                    "email": "user@example.com",
                    "first_name": "John",
                    "last_name": "Smith",
                    "phone": "+380501234567",
                    "password": "StrongPassword123!",
                    "password_confirm": "StrongPassword123!"
                },
                request_only=True
            ),
            OpenApiExample(
                name="Successful registration",
                description="The user account has been successfully created.",
                value={
                    "email": "user@example.com",
                    "first_name": "John",
                    "last_name": "Smith",
                    "phone": "+380501234567"
                },
                response_only=True,
                status_codes=["201"]
            ),
            OpenApiExample(
                name="Password mismatch",
                description="The password and password confirmation do not match.",
                value={
                    "password": "Passwords do not match."
                },
                response_only=True,
                status_codes=["400"]
            ),
            OpenApiExample(
                name="Invalid registration data",
                description="One or more required fields are missing or invalid.",
                value={
                    "email": [
                        "Enter a valid email address."
                    ]
                },
                response_only=True,
                status_codes=["400"]
            )
        ]
    )

    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class LoginAPIView(generics.GenericAPIView):
    serializer_class = LoginSerializer
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        summary="User login",
        description=(
                "Authenticates a user using email and password. "
                "Returns an Access Token in the response body and "
                "sets a Refresh Token in an HttpOnly cookie."
        ),
        request=LoginSerializer,
        responses={
            200: LoginResponseSerializer,
            400: APIErrorSerializer,
            500: APIErrorSerializer
        },
        parameters=[
            OpenApiParameter(
                name="Set-Cookie",
                type=str,
                location=OpenApiParameter.HEADER,
                response=["200"],
                description=(
                        "Refresh Token cookie. "
                        "HttpOnly; Secure; SameSite=Lax; "
                        "Path=/api/auth/refresh/. "
                        "Max-Age is calculated from the token expiration."
                ),
            ),
        ],
        examples=[
            OpenApiExample(
                name="Login request",
                value={
                    "email": "user@example.com",
                    "password": "StrongPassword123!",
                },
                request_only=True
            ),
            OpenApiExample(
                name="Successful login",
                value={
                    "access": "<access_token>",
                },
                response_only=True,
                status_codes=["200"]
            ),
            OpenApiExample(
                name="Invalid credentials",
                value={
                    "detail": "Invalid email or password.",
                },
                response_only=True,
                status_codes=["400"],
            )
        ]
    )

    def post(
            self,
            request,
            *args,
            **kwargs
    ):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]

        _, tokens = create_user_session(user)

        refresh_token = tokens["refresh"]
        access_token = tokens["access"]

        response = Response(
            {"access": access_token},
            status=status.HTTP_200_OK,
        )

        refresh = RefreshToken(refresh_token)
        expires_at = int(refresh["exp"])
        max_age = max(
            0,
            expires_at - int(timezone.now().timestamp()),
        )

        response.set_cookie(
            key="refresh_token",
            value=refresh_token,
            max_age=max_age,
            httponly=True,
            secure=True,
            samesite="Lax",
            path="/api/auth/refresh/"
        )

        return response


class LogoutAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="User logout",
        description=(
                "Revokes the current user session. "
                "The Refresh Token is blacklisted if it is valid "
                "and belongs to the current session. "
                "The Refresh Token cookie is deleted."
        ),
        responses={
            204: OpenApiResponse(
                description=(
                        "User successfully logged out. "
                        "The Refresh Token cookie is deleted."
                ),
            ),
            401: APIErrorSerializer
        },
        examples=[
            OpenApiExample(
                name="Successful logout",
                description="The user session is successfully revoked.",
                value=None,
                response_only=True,
                status_codes=["204"],
            ),
            OpenApiExample(
                name="Authentication error",
                description="The Access Token is missing or invalid.",
                value={
                    "detail": "Authentication credentials were not provided."
                },
                response_only=True,
                status_codes=["401"],
            ),
        ]
    )

    def post(self, request):
        access_token = request.auth

        try:
            session_id = access_token["session_id"]
        except (KeyError, TypeError):
            raise AuthenticationFailed(
                "Invalid authentication token."
            )

        refresh_token = request.COOKIES.get(
            settings.AUTH_REFRESH_COOKIE_NAME
        )
        session_revoked = revoke_user_session(
            user=request.user,
            session_id=session_id,
            refresh_token=refresh_token
        )

        if not session_revoked:
            raise AuthenticationFailed(
                "Session not found."
            )

        response = Response(
            status=status.HTTP_204_NO_CONTENT
        )
        response.delete_cookie(
            key=settings.AUTH_REFRESH_COOKIE_NAME,
            path=settings.AUTH_REFRESH_COOKIE_PATH,
            samesite=settings.AUTH_REFRESH_COOKIE_SAMESITE
        )

        return response
