from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import (
    extend_schema,
    OpenApiParameter,
    OpenApiExample
)

from users.models import User
from users.tokens import email_verification_token
from users.api.serializers.common import (
    EmptySerializer,
    MessageResponseSerializer
)


class VerifyEmailAPIView(generics.GenericAPIView):
    serializer_class = EmptySerializer
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        summary="Verify email address",
        description=(
                "Verifies the user's email address using "
                "the UID and token provided in the verification link."
        ),
        parameters=[
            OpenApiParameter(
                name="uid",
                type=str,
                location=OpenApiParameter.PATH,
                description="Base64-encoded user ID."
            ),
            OpenApiParameter(
                name="token",
                type=str,
                location=OpenApiParameter.PATH,
                description="Email verification token."
            ),
        ],
        responses={
            200: MessageResponseSerializer,
            400: MessageResponseSerializer,
        },
        examples=[
            OpenApiExample(
                name="Email successfully verified",
                description="The email address has been verified.",
                value={
                    "detail": "Email successfully verified."
                },
                response_only=True,
                status_codes=["200"]
            ),
            OpenApiExample(
                name="Invalid verification link",
                description="The UID or token is invalid or expired.",
                value={
                    "detail": "Invalid or expired verification link."
                },
                response_only=True,
                status_codes=["400"]
            )
        ]
    )

    def get(
            self,
            request,
            uid,
            token
    ):
        try:
            user_id = force_str(urlsafe_base64_decode(uid))
            user = User.objects.get(pk=user_id)

        except (
                TypeError,
                ValueError,
                OverflowError,
                User.DoesNotExist
        ):
            return Response(
                {"detail": "Invalid verification link."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not email_verification_token.check_token(user, token):
            return Response(
                {"detail": "Invalid or expired verification link."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.email_verified = True
        user.save(update_fields=["email_verified"])

        return Response(
            {"detail": "Email successfully verified."},
            status=status.HTTP_200_OK
        )
