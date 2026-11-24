from rest_framework import generics, status
from rest_framework.response import Response
from drf_spectacular.utils import (
    extend_schema,
    OpenApiExample

)
from rest_framework.permissions import IsAuthenticated

from users.api.serializers.update import UpdateUserSerializer
from users.api.serializers.common import (
    APIErrorSerializer,
    MessageResponseSerializer
)
from users.services.update import update_user


class UpdateUserAPIView(generics.GenericAPIView):
    serializer_class = UpdateUserSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Update user",
        description="Partially update the authenticated user's profile.",
        request=UpdateUserSerializer,
        responses={
            200: MessageResponseSerializer,
            400: APIErrorSerializer,
            401: APIErrorSerializer
        },
        examples=[
            OpenApiExample(
                name="Uptate user request",
                value={
                    "first_name": "Name",
                    "last_name": "Lastname",
                    "phone": "+380XXXXXXXXX"
                },
                request_only=True,
                status_codes=["200"]
            ),
            OpenApiExample(
                name="Bad request",
                value={
                    "phone": ["Enter a valid phone number."]
                },
                response_only=True,
                status_codes=["400"]
            ),
            OpenApiExample(
                name="Not authenticated",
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
            partial=True
        )
        serializer.is_valid(raise_exception=True)

        update_user(
            user=request.user,
            **serializer.validated_data
        )

        return Response(
            {"detail": "User updated successfully."},
            status=status.HTTP_200_OK
        )
