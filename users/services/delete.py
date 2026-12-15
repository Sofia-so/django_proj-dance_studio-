from django.conf import settings
from django.core.mail import send_mail
from django.utils.http import (
    urlsafe_base64_encode,
    urlsafe_base64_decode
)
from django.utils.encoding import (
    force_bytes,
    force_str
)
from django.contrib.auth import get_user_model
from django.db import transaction
import binascii
from typing import cast

from users.tokens import account_delete_token
from users.models import User as CustomUser

User = cast(type[CustomUser], get_user_model())


def generate_account_delete_data(user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = account_delete_token.make_token(user)
    return uid, token


def send_account_delete_email(user):
    uid, token = generate_account_delete_data(user)
    verification_url = (
        f"{settings.BACKEND_URL}/api/auth/"
        f"confirm-delete/me/{uid}/{token}"
    )
    subject = "Confirm account deletion"
    message = (
        f"You requested to delete your account.\n\n "
        f"Follow this link to confirm account deletion:\n\n"
        f" {verification_url}\n"
        f"If you did not request this action,"
        f"you can ignore this email"
    )
    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False
    )


def request_account_delete(user):
    send_account_delete_email(user)


def get_user_from_account_delete(uid):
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
def delete_account(user, token):
    user = User.objects.select_for_update().get(pk=user.pk)

    if not account_delete_token.check_token(user, token):
        return False

    user.delete()
    return True
