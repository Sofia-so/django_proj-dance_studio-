from rest_framework import serializers
from django.contrib.auth import get_user_model

User = get_user_model()


class ChangeEmailSerializer(serializers.Serializer):
    email = serializers.EmailField()
    current_password = serializers.CharField(
        write_only=True
    )

    def validate_email(self, value):
        value = value.strip().lower()
        user = self.context["request"].user

        if value == user.email.lower():
            raise serializers.ValidationError(
                "This is already your current email."
            )

        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "This email is already in use."
            )

        return value

    def validate_current_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError(
                "Incorrect password."
            )
        return value
