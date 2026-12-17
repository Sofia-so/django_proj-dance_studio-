from rest_framework import serializers
from django.core.exceptions import ValidationError
from django.contrib.auth.password_validation import validate_password


class AccountActivationSerializer(serializers.Serializer):
    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False
    )
    password_confirm = serializers.CharField(
        write_only=True,
        trim_whitespace=False
    )

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError({
                "password": "Passwords do not match"
            })

        try:
            validate_password(
                attrs["password"],
                user=self.context["user"]
            )
        except ValidationError as exc:
            raise serializers.ValidationError({
                "password": exc.messages
            })

        return attrs
