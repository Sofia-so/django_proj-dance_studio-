from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import (
    AllowAny,
    IsAuthenticated
)
from drf_spectacular.utils import (
    extend_schema,
    OpenApiParameter,
    OpenApiExample,
)
from drf_spectacular.types import OpenApiTypes
from rest_framework.renderers import JSONRenderer

from users.models.user import User
from users.tokens import email_verification_token
from users.api.serializers.common import (
    EmptySerializer,
    MessageResponseSerializer
)
from users.api.serializers.email import ChangeEmailSerializer
from users.services.email import (
    confirm_old_email,
    request_email_change,
    confirm_new_email,
    confirm_change_email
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
            400: MessageResponseSerializer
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
                status=status.HTTP_400_BAD_REQUEST
            )

        if not email_verification_token.check_token(user, token):
            return Response(
                {"detail": "Invalid or expired verification link."},
                status=status.HTTP_400_BAD_REQUEST
            )

        user.email_verified = True
        user.save(update_fields=["email_verified"])

        return Response(
            {"detail": "Email successfully verified."},
            status=status.HTTP_200_OK
        )


class ConfirmOldEmail(generics.GenericAPIView):
    serializer_class = EmptySerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    renderer_classes = [JSONRenderer]

    @extend_schema(
        summary="Confirm old email",
        description="Confirm the current email address before proceeding "
                    "with the email change.",
        parameters=[
            OpenApiParameter(
                name="change_request_id",
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.PATH,
                description="Email change request UUID."
            ),
            OpenApiParameter(
                name="token",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.PATH,
                description="Old email confirmation token."
            )
        ],
        request={
            "application/json": EmptySerializer
        },
        responses={
            200: MessageResponseSerializer,
            400: MessageResponseSerializer
        },
        examples=[
            OpenApiExample(
                name="Request",
                description="Request to confirm the old email.",
                value={},
                request_only=True
            ),
            OpenApiExample(
                name="Response",
                description="Success response",
                value={
                    "detail": "Old email confirmed successfully. "
                              "A confirmation link has been sent to your new email."
                },
                response_only=True,
                status_codes=["200"]
            ),
            OpenApiExample(
                name="Bad request",
                description="Invalid, expired, or already processed request.",
                value={
                    "detail": "Invalid confirmation token."
                },
                response_only=True,
                status_codes=["400"]
            )
        ]
    )

    def get(
            self,
            request,
            change_request_id,
            token
    ):
        return Response(
            {
                "detail": (
                    "Please confirm your email change "
                    "by submitting the confirmation."
                )
            },
            status=status.HTTP_200_OK
        )

    def post(
            self,
            request,
            change_request_id,
            token
    ):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        confirm_old_email(
            change_request_id=change_request_id,
            token=token
        )

        return Response(
            {
                "detail": (
                    "Old email confirmed successfully. "
                    "A confirmation link has been sent to your new email."
                )
            },
            status=status.HTTP_200_OK
        )


class RequestEmailChange(generics.GenericAPIView):
    serializer_class = ChangeEmailSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Request email change",
        description="Create an email change request for the authenticated user. "
                    "A confirmation link is sent to"
                    " the user's current email address.",
        request=ChangeEmailSerializer,
        responses={
            200: MessageResponseSerializer,
            400: MessageResponseSerializer
        },
        examples=[
            OpenApiExample(
                name="Success response",
                value={
                    "detail": "Email change request created successfully. "
                              "A confirmation link has been sent"
                              " to your current email."
                },
                response_only=True,
                status_codes=["200"]
            ),
            OpenApiExample(
                name="Bad request",
                value={
                    "detail": "This email is already in use."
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

        request_email_change(
            user=request.user,
            new_email=serializer.validated_data["email"]
        )

        return Response(
            {
                "detail": "Email change request created successfully. "
                          "A confirmation link has been sent to your current email."
             },
            status=status.HTTP_200_OK
        )


class ConfirmNewEmail(generics.GenericAPIView):
    serializer_class = EmptySerializer
    permission_classes = [AllowAny]
    authentication_classes=[]
    renderer_classes = [JSONRenderer]

    @extend_schema(
        summary="Confirm new email",
        description= "Confirm the new email address using the token "
                     "sent to that address.",
        parameters=[
            OpenApiParameter(
                name="change_request_id",
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.PATH,
                description="Email change request UUID."
            ),
            OpenApiParameter(
                name="token",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.PATH,
                description="New email confirmation token."
            )
        ],
        request={
            "application/json": EmptySerializer
        },
        responses={
            200: MessageResponseSerializer,
            400: MessageResponseSerializer
        },
        examples=[
            OpenApiExample(
                name="Request",
                description="Request to confirm the new email.",
                value={},
                request_only=True
            ),
            OpenApiExample(
                name="Response",
                description="Success response",
                value={
                    "detail": "New email address confirmed successfully."
                },
                response_only=True,
                status_codes=["200"]
            ),
            OpenApiExample(
                name="Bad request",
                description="Invalid, expired, or already processed request.",
                value={
                    "detail": "Invalid confirmation token."
                },
                response_only=True,
                status_codes=["400"]
            )
        ]
    )

    def get(
            self,
            request,
            change_request_id,
            token
    ):
        return Response(
            {"detail": "Please confirm your new email address." },
            status=status.HTTP_200_OK
        )

    def post(
            self,
            request,
            change_request_id,
            token
    ):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        confirm_new_email(
            change_request_id,
            token
        )

        return Response(
            {"detail": "New email address confirmed successfully."},
            status=status.HTTP_200_OK
        )


class ConfirmChangeEmail(generics.GenericAPIView):
    serializer_class=EmptySerializer
    permission_classes=[IsAuthenticated]

    extend_schema(
        summary="Confirm change email",
        description="""
        Complete the email change process for the authenticated user. 
        Both the old and new email addresses must be confirmed. 
        All active sessions and outstanding refresh tokens will be revoked.
        """,
        parameters=[
            OpenApiParameter(
                name="change_request_id",
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.PATH,
                description="Email change request UUID."
            )
        ],
        request=EmptySerializer,
        responses={
            200: MessageResponseSerializer,
            400: MessageResponseSerializer
        },
        examples=[
            OpenApiExample(
                name="Success response",
                value={
                    "detail": "Email address changed successfully. "
                              "Please log in again."
                },
                response_only=True,
                status_codes=["200"]
            ),
            OpenApiExample(
                name="Bad request",
                description=(
                    "Email change request is invalid, cancelled, "
                    "already completed, or email addresses "
                    "have not both been confirmed."
                ),
                value={
                    "detail":"Both email addresses must be confirmed."
                },
                response_only=True,
                status_codes=["400"]
            )
        ]
    )

    def post(
            self,
            request,
            change_request_id,
            *args,
            **kwargs
    ):
        serializer=self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user

        confirm_change_email(
            user,
            change_request_id
        )

        return Response(
            {
                "detail": "Email address changed successfully. "
                          "Please log in again."
            },
            status=status.HTTP_200_OK
        )
