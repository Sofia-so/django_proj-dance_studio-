from rest_framework import serializers


class LoginResponseSerializer(serializers.Serializer):
    access = serializers.CharField(
        help_text="Access JWT. Використовується для авторизації запитів."
    )


class APIErrorSerializer(serializers.Serializer):
    detail = serializers.CharField(
        help_text="Опис помилки."
    )


class EmptySerializer(serializers.Serializer):
    pass


class MessageResponseSerializer(serializers.Serializer):
    detail = serializers.CharField()
