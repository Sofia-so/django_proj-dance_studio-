from rest_framework import (
    generics,
    status,
    serializers
)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from django.core.exceptions import ValidationError as DjangoValidationError
from drf_spectacular.utils import extend_schema, OpenApiExample

from users.api.serializers.account_activation import (
    AccountActivationSerializer
)
from users.api.serializers.common import MessageResponseSerializer
from users.services.account_activation import (
    get_activation_request,
    confirm_account_activation
)


class AccountActivation(generics.GenericAPIView):
    serializer_class = AccountActivationSerializer
    permission_classes = [AllowAny]

    @extend_schema(
        summary="Account activation",
        description="Activates a user account and sets its password.",
        request=AccountActivationSerializer,
        responses={
            200: MessageResponseSerializer,
            400: MessageResponseSerializer
        },
        examples=[
            OpenApiExample(
                name="Success request",
                value={
                    "detail": "Account successfully activated."
                },
                response_only=True,
                status_codes=["200"]
            ),
            OpenApiExample(
                name="Bad request",
                value={
                    "detail": "Invalid or expired activation link."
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
        activation = get_activation_request(uid)

        if activation is None:
            raise serializers.ValidationError({
                "detail": "Invalid or expired activation link."
            })

        serializer = self.get_serializer(
            data=request.data,
            context={
                **self.get_serializer_context(),
                "user": activation.user
            }
        )
        serializer.is_valid(raise_exception=True)

        try:
            confirm_account_activation(
                uid=uid,
                token=token,
                password=serializer.validated_data["password"]
            )
        except DjangoValidationError as exc:
            raise serializers.ValidationError({
                "detail": exc.messages
            })

        return Response(
            {"detail": "Account successfully activated."},
            status=status.HTTP_200_OK
        )
