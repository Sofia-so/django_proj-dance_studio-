from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.conf import settings
from django.core.mail import send_mail
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.db import transaction
from rest_framework_simplejwt.tokens import (
    OutstandingToken,
    BlacklistedToken
)
from rest_framework.exceptions import ValidationError
from typing import cast
from datetime import timedelta

from users.tokens import email_verification_token
from users.models.user import UserSession, EmailChangeRequest
from users.models.user import User as CustomUser
from users.tokens import (
    check_email_change_token,
    generate_email_change_token
)

User = cast(type[CustomUser], get_user_model())


def generate_email_verification_data(user):
    uid = urlsafe_base64_encode(
        force_bytes(user.pk)
    )
    token = email_verification_token.make_token(user)

    return uid, token


def send_verification_email(user):
    uid, token = generate_email_verification_data(user)

    verification_url = (
        f"{settings.BACKEND_URL}/api/auth/"
        f"verify-email/{uid}/{token}/"
    )

    send_mail(
        subject="Verify your email",
        message=(
            "Please verify your email by opening this link:\n\n"
            f"{verification_url}"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email]
    )


@transaction.atomic
def request_email_change(user, new_email):
    user = User.objects.select_for_update().get(pk=user.pk)
    new_email = new_email.strip().lower()

    if new_email == user.email:
        raise ValidationError(
            "This is already your current email."
        )

    if User.objects.filter(email__iexact=new_email).exists():
        raise ValidationError(
            "This email is already in use."
        )

    EmailChangeRequest.objects.filter(
        user=user,
        completed_at__isnull=True,
        cancelled_at__isnull=True
    ).update(cancelled_at=timezone.now())

    token, token_hash = generate_email_change_token()

    change_request = EmailChangeRequest.objects.create(
        user=user,
        old_email=user.email,
        new_email=new_email,
        old_email_token_hash=token_hash,
        old_email_token_expires_at=timezone.now() + timedelta(hours=1)
    )

    verification_url = (
        f"{settings.BACKEND_URL}/api/auth/confirm-old-email-change/"
        f"{change_request.pk}/{token}/"
    )

    transaction.on_commit(
        lambda: send_mail(
            subject="Confirm email change",
            message=(
                "Confirm your email change by opening this link:\n\n"
                f"{verification_url}"
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[change_request.old_email]
        )
    )

    return change_request


def send_email_change_verification(
        recipient,
        token,
        change_request_id
):
    verification_url = (
        f"{settings.BACKEND_URL}/api/auth/confirm-new-email-change/"
        f"{change_request_id}/{token}/"
    )

    send_mail(
        subject="Confirm your new email address",
        message=(
            "You requested to change your email address.\n\n"
            "Confirm your new email address by opening this link:\n\n"
            f"{verification_url}\n\n"
            "This link expires in 1 hour."
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[recipient]
    )


@transaction.atomic
def confirm_old_email(change_request_id, token):
    change_request = (
        EmailChangeRequest.objects
        .select_for_update()
        .select_related("user")
        .get(pk=change_request_id)
    )

    if change_request.cancelled_at is not None:
        raise ValidationError(
            "Email change request has been cancelled."
        )

    if change_request.completed_at is not None:
        raise ValidationError(
            "Email change request has already been completed."
        )

    if change_request.old_email_confirmed_at is not None:
        raise ValidationError("Old email has already been confirmed.")

    if change_request.user.email != change_request.old_email:
        raise ValidationError("User's current email has changed.")

    if (
            change_request.old_email_token_expires_at is None
            or change_request.old_email_token_expires_at <= timezone.now()
    ):
        raise ValidationError("Confirmation token has expired.")

    if not check_email_change_token(
            change_request,
            token,
            stage="old_email"
    ):
        raise ValidationError("Invalid confirmation token.")

    change_request.old_email_confirmed_at = timezone.now()
    new_token, new_token_hash = generate_email_change_token()
    change_request.new_email_token_hash = new_token_hash
    change_request.new_email_token_expires_at = (
            timezone.now() + timedelta(hours=1)
    )
    change_request.save(
        update_fields=[
            "old_email_confirmed_at",
            "new_email_token_hash",
            "new_email_token_expires_at"
        ]
    )

    transaction.on_commit(
        lambda: send_email_change_verification(
            recipient=change_request.new_email,
            token=new_token,
            change_request_id=change_request.pk
        )
    )

    return change_request


@transaction.atomic
def confirm_new_email(change_request_id, token):
    change_request = (
        EmailChangeRequest.objects
        .select_for_update()
        .select_related("user")
        .get(pk=change_request_id)
    )

    if change_request.cancelled_at is not None:
        raise ValidationError(
            "Email change request has been cancelled."
        )

    if change_request.completed_at is not None:
        raise ValidationError(
            "Email change request has already been completed."
        )

    if change_request.old_email_confirmed_at is None:
        raise ValidationError(
            "Old email must be confirmed first."
        )

    if change_request.new_email_confirmed_at is not None:
        raise ValidationError("New email has already been confirmed.")

    if (
            change_request.new_email_token_expires_at is None
            or change_request.new_email_token_expires_at <= timezone.now()
    ):
        raise ValidationError("Confirmation token has expired.")

    if not check_email_change_token(
            change_request,
            token,
            stage="new_email"
    ):
        raise ValidationError("Invalid confirmation token.")

    change_request.new_email_confirmed_at = timezone.now()
    change_request.save(update_fields=["new_email_confirmed_at"])

    return change_request


@transaction.atomic
def confirm_change_email(user, change_request_id):
    user = User.objects.select_for_update().get(pk=user.pk)
    change_request = (
        EmailChangeRequest.objects
        .select_for_update()
        .get(
            pk=change_request_id,
            user=user,
            completed_at__isnull=True,
            cancelled_at__isnull=True
        )
    )
    user = User.objects.select_for_update().get(pk=change_request.user.pk)
    now = timezone.now()

    if (
            change_request.old_email_confirmed_at is None
            or change_request.new_email_confirmed_at is None
    ):
        raise ValidationError(
            "Both email addresses must be confirmed."
        )

    if user.email != change_request.old_email:
        raise ValidationError(
            "Current email address does not match the request."
        )

    if User.objects.filter(
            email__iexact=change_request.new_email
    ).exclude(pk=user.pk).exists():
        raise ValidationError(
            "This email is already in use."
        )

    user.email = change_request.new_email.lower()
    user.email_verified = True
    user.save(update_fields=[
        "email",
        "email_verified"
    ])

    UserSession.objects.filter(
        user=user,
        revoked_at__isnull=True
    ).update(revoked_at=now)

    outstanding_tokens = OutstandingToken.objects.filter(
        user=user,
        expires_at__gt=now
    )

    for token in outstanding_tokens.iterator():
        BlacklistedToken.objects.get_or_create(
            token=token
        )

    change_request.completed_at = now
    change_request.save(update_fields=["completed_at"])

    return user
