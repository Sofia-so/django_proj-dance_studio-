from django.db import transaction
from django.conf import settings
from django.utils import timezone

from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.settings import api_settings

from users.models.user import User, UserSession
from users.tokens import generate_jwt_tokens


@transaction.atomic
def create_user_session(user: User):
    now = timezone.now()
    session = UserSession.objects.create(
        user=user,
        expires_at=now + settings.USER_SESSION_ABSOLUTE_LIFETIME,
        last_activity_at=now,
    )
    tokens = generate_jwt_tokens(user, session)
    return session, tokens


@transaction.atomic
def revoke_user_session(
    user: User,
    session_id: str,
    refresh_token: str | None = None
):
    session = (
        UserSession.objects
        .select_for_update()
        .filter(
            pk=session_id,
            user=user
        )
        .first()
    )

    if session is None:
        return False

    if session.revoked_at is None:
        session.revoked_at = timezone.now()
        session.save(update_fields=["revoked_at"])

    if refresh_token:
        try:
            refresh = RefreshToken(refresh_token)
            refresh_session_id = refresh["session_id"]
            refresh_user_id = refresh[api_settings.USER_ID_CLAIM]
            if (
                str(refresh_session_id) == str(session.pk)
                and str(refresh_user_id) == str(user.pk)
            ):
                refresh.blacklist()
        except TokenError:
            pass

    return True
