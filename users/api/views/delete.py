from rest_framework import (
    generics,
    status,
    serializers
)
from rest_framework.permissions import (
    IsAuthenticated,
    AllowAny
)
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from drf_spectacular.utils import (
    extend_schema,
    OpenApiExample,
    OpenApiParameter
)

from users.api.serializers.delete import DeleteAccountSerializer
from users.api.serializers.common import (
    MessageResponseSerializer,
    EmptySerializer
)
from users.services.delete import (
    request_account_delete,
    account_delete_token,
    delete_account
)
from users.services.common import get_user_from_uid


class RequestAccountDelete(generics.GenericAPIView):
    serializer_class = DeleteAccountSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Request account deletion",
        description="""
        Initiates the account deletion process. 
        Requires the user's current password. 
        A confirmation email will be sent to the user's email address.
        """,
        request=DeleteAccountSerializer,
        responses={
            200: MessageResponseSerializer,
            400: serializers.ValidationError,
            401: MessageResponseSerializer
        },
        examples=[
            OpenApiExample(
                name="Success request",
                value={
                    "detail": "Account deletion confirmation email "
                              "has been sent."
                },
                response_only=True,
                status_codes=["200"]
            ),
            OpenApiExample(
                name="Bad request",
                value={
                    "current_password": ["Password is incorrect."]
                },
                response_only=True,
                status_codes=["400"]
            ),
            OpenApiExample(
                name="Unauthorized",
                value={
                    "detail": "Authentication credentials were not provided."
                },
                response_only=True,
                status_codes=["401"]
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

        request_account_delete(user=request.user)

        return Response(
            {
                "detail": "Account deletion confirmation email "
                          "has been sent."
            },
            status=status.HTTP_200_OK
        )


class DeleteAccount(generics.GenericAPIView):
    serializer_class = EmptySerializer
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        summary="Delete account",
        description="""
        Confirms account deletion using the UID and token 
        received by email. The account and its related records 
        will be deleted.
        """,
        parameters=[
            OpenApiParameter(
                name="uid",
                type=str,
                location=OpenApiParameter.PATH,
                description="User ID encoded in URL-safe Base64."
            ),
            OpenApiParameter(
                name="token",
                type=str,
                location=OpenApiParameter.PATH,
                description="Account deletion confirmation token."
            )
        ],
        responses={
            200: MessageResponseSerializer,
            400: MessageResponseSerializer
        },
        examples=[
            OpenApiExample(
                name="Success request",
                value={
                    "detail": "Account successfully deleted."
                },
                response_only=True,
                status_codes=["200"]
            ),
            OpenApiExample(
                name="Invalid or expired token",
                value={
                    "detail": "Invalid or expired account deletion link."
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
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = get_user_from_uid(uid)

        if (
                user is None
                or not account_delete_token.check_token(user, token)
        ):
            raise ValidationError(
                {"detail": "Invalid or expired account deletion link."}
            )

        delete_account(user=user, token=token)

        return Response(
            {"detail": "Account successfully deleted."},
            status=status.HTTP_200_OK
        )
