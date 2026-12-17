import hashlib
import hmac
import secrets
from datetime import timedelta
from django.utils import timezone
from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.contrib.auth.password_validation import validate_password
from typing import cast

from users.models.account_activation import AccountActivation
from users.models.user import User as CustomUser

User = cast(type[CustomUser], get_user_model())


def create_activation_token(user):
    raw_token = secrets.token_urlsafe(32)

    AccountActivation.objects.filter(
        user=user,
        used_at__isnull=True
    ).update(used_at=timezone.now())

    activation = AccountActivation.objects.create(
        user=user,
        token_hash=hashlib.sha256(
            raw_token.encode()
        ).hexdigest(),
        expires_at=timezone.now() + timedelta(hours=24)
    )

    return activation.id, raw_token


def send_activation_email(user):
    uid, token = create_activation_token(user)
    url = (
        f"{settings.BACKEND_URL}/api/auth/"
        f"activate-account/{uid}/{token}"
    )
    subject = "Activate your account"
    message = (
        f"You have been invited to activate your account.\n\n"
        f"Follow this link to set your password "
        f"and activate your account:\n{url}\n\n "
        f"This link expires in 24 hours.\n"
        f"If you did not expect this invitation, "
        f"you can ignore this email."
    )
    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False
    )


def get_activation_request(uid):
    try:
        return AccountActivation.objects.get(pk=uid)
    except (
            TypeError,
            ValueError,
            OverflowError,
            AccountActivation.DoesNotExist
    ):
        return None


def validate_activation_token(activation, token):
    if activation.used_at is not None:
        return False

    if activation.expires_at <= timezone.now():
        return False

    token_hash = hashlib.sha256(
        token.encode()
    ).hexdigest()

    return hmac.compare_digest(
        activation.token_hash,
        token_hash
    )


@transaction.atomic
def activate_user(activation, password):
    activation = (AccountActivation.objects.select_for_update()
                  .get(pk=activation.pk))
    user = (User.objects.select_for_update()
            .get(pk=activation.user.pk))
    now = timezone.now()
    user.is_active = True
    user.email_verified = True
    user.save(update_fields=["is_active", "email_verified"])
    activation.used_at=now
    activation.save(update_fields=["used_at"])


def confirm_account_activation(
        uid,
        token,
        password
):
    activation = get_activation_request(uid)

    if activation is None:
        raise ValidationError("Invalid activation link.")

    if not validate_activation_token(activation, token):
        raise ValidationError("Invalid or expired activation link.")

    user = activation.user
    validate_password(password, user)
    activate_user(activation, password)

    return True
