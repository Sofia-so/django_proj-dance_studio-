from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import (
    extend_schema,
    OpenApiExample
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import AuthenticationFailed
from django.core.exceptions import ValidationError

from users.tokens import password_reset_token

from users.api.serializers.password import (
    ForgotPasswordSerializer,
    ResetPasswordSerializer,
    ChangePasswordSerializer
)
from users.api.serializers.common import(
    APIErrorSerializer,
    MessageResponseSerializer
)
from users.services.password import (
    request_password_reset,
    change_password
)
from users.services.common import (
    set_user_password,
    get_user_from_uid
)


class ForgotPasswordAPIView(generics.GenericAPIView):
    serializer_class = ForgotPasswordSerializer
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        summary="Request password reset",
        description=(
                "Request a password reset email. "
                "If an active user with a verified email address exists, "
                "a password reset link will be sent. "
                "The same response is returned regardless of whether "
                "the email address is registered."
        ),
        request=ForgotPasswordSerializer,
        responses={
            200: MessageResponseSerializer,
            400: APIErrorSerializer
        },
        examples=[
            OpenApiExample(
                name="Forgot password request",
                value={
                    "email": "user@example.com"
                },
                request_only=True
            ),
            OpenApiExample(
                name="Forgot password request successful",
                value={
                    "detail": (
                            "If an account with this email exists, "
                            "a password reset link has been sent."
                    )
                },
                response_only=True,
                status_codes=["200"]
            ),
            OpenApiExample(
                name="Invalid email",
                value={
                    "email": ["Enter a valid email address."]
                },
                response_only=True,
                status_codes=["400"]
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

        request_password_reset(
            email=serializer.validated_data["email"]
        )

        return Response(
            {
                "detail": (
                    "If an account with this email exists, "
                    "a password reset link has been sent."
                )
            },
            status=status.HTTP_200_OK
        )


class ResetPasswordAPIView(generics.GenericAPIView):
    serializer_class = ResetPasswordSerializer
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        summary="Reset user password",
        description=(
                "Reset the user's password using a valid password reset link. "
                "The link contains a user UID and a password reset token. "
                "The new password must satisfy the configured password "
                "validation rules and match the confirmation password. "
                "After a successful reset, all active user sessions "
                "are revoked."
        ),
        request=ResetPasswordSerializer,
        responses={
            200: MessageResponseSerializer,
            400: APIErrorSerializer
        },
        examples=[
            OpenApiExample(
                name="Reset password request",
                value={
                    "new_password": "NewSecurePassword123!",
                    "new_password_confirm": "NewSecurePassword123!"
                },
                request_only=True
            ),
            OpenApiExample(
                name="Password reset successful",
                value={
                    "detail": "Password has been reset successfully."
                },
                response_only=True,
                status_codes=["200"]
            ),
            OpenApiExample(
                name="Invalid or expired reset link",
                value={
                    "new_password": [
                        "This password is too short."
                    ]
                },
                response_only=True,
                status_codes=["400"]
            )
        ]
    )

    def post(
            self,
            request,
            uid,
            token,
            *args,
            **kwargs
    ):
        user = get_user_from_uid(uid)

        if (
            user is None
            or not user.is_active
            or not user.email_verified
            or not password_reset_token.check_token(user, token)
        ):
            raise ValidationError({
                "detail": "Invalid or expired password reset link"
            })

        serializer = self.get_serializer(
            data=request.data,
            context={
                **self.get_serializer_context(),
                "user": user
            }
        )
        serializer.is_valid(raise_exception=True)
        set_user_password(
            user=user,
            new_password=serializer.validated_data["new_password"]
        )

        return Response(
            {"detail": "Password has been reset successfully"},
            status=status.HTTP_200_OK
        )


class ChangePasswordAPIView(generics.GenericAPIView):
    serializer_class = ChangePasswordSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Change password",
        description="Change password for authenticated users.",
        request=ChangePasswordSerializer,
        responses={
            200: MessageResponseSerializer,
            400: APIErrorSerializer,
            401: APIErrorSerializer
        },
        examples=[
            OpenApiExample(
                name="Change password request",
                value={
                    "old_password": "OldSecurePassword123!",
                    "new_password": "NewSecurePassword123!",
                    "new_password_confirm": "NewSecurePassword123!"
                },
                request_only=True
            ),
            OpenApiExample(
                name="Change password successfully",
                value={
                    "detail": "Password has been changed successfully"
                },
                response_only=True,
                status_codes=["200"]
            ),
            OpenApiExample(
                name="Change password validation error",
                value={
                    "old_password": ["Current password is incorrect."]
                },
                response_only=True,
                status_codes=["400"]
            ),
            OpenApiExample(
                name="Change password authentication error",
                value={
                    "detail": "Authentication credentials were not provided."
            },
                response_only=True,
                status_codes=["401"]
            )
        ]
    )

    def patch(
            self,
            request,
            *args,
            **kwargs
    ):
        serializer = self.get_serializer(
            data=request.data,
            context={
                **self.get_serializer_context(),
                "user": request.user
            }
        )
        serializer.is_valid(raise_exception=True)
        user = request.user
        new_password = serializer.validated_data["new_password"]

        if not user.email_verified:
            raise ValidationError({
                "detail": "Email address is not verified."
            })

        access_token = request.auth
        try:
            current_session_id = access_token["session_id"]
        except (KeyError, TypeError):
            raise AuthenticationFailed({
                "detail": "Invalid authentication token"
            })

        change_password(
            user=user,
            new_password=new_password,
            current_session_id=current_session_id
        )

        return Response(
            {"detail": "Password has been changed successfully"},
            status=status.HTTP_200_OK
        )
