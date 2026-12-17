from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework_simplejwt.token_blacklist.models import (
    OutstandingToken,
    BlacklistedToken
)
from django.utils import timezone
import binascii
from typing import cast

from users.models.user import (
    User as CustomUser,
    UserSession
)

User = cast(type[CustomUser], get_user_model())


def get_user_from_uid(uid: str):
    try:
        user_id = force_str(urlsafe_base64_decode(uid))
        return User.objects.get(pk=user_id)
    except (
        TypeError,
        ValueError,
        OverflowError,
        UnicodeError,
        binascii.Error,
        User.DoesNotExist
    ):
        return None


@transaction.atomic
def set_user_password(
    user: User,
    new_password: str
):
    now = timezone.now()
    user.set_password(new_password)
    user.save(update_fields=["password"])

    UserSession.objects.filter(
        user=user,
        revoked_at__isnull=True
    ).update(
        revoked_at=now
    )

    outstanding_tokens = OutstandingToken.objects.filter(
        user=user,
        expires_at__gt=now
    )

    for token in outstanding_tokens.iterator():
        BlacklistedToken.objects.get_or_create(
            token=token
        )
