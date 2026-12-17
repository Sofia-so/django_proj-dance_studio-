from django.contrib.auth.models import Group
from django.db import transaction

from users.models.user import User
from users.services.email import send_verification_email


@transaction.atomic
def register_user(**validated_data):
    password = validated_data.pop("password")
    validated_data.pop("password_confirm")
    validated_data["email"] = validated_data["email"].lower()
    user = User.objects.create_user(
        password=password,
        **validated_data,
    )
    client_group = Group.objects.get(name="Client")
    user.groups.add(client_group)
    transaction.on_commit(
        lambda: send_verification_email(user)
    )
    return user
