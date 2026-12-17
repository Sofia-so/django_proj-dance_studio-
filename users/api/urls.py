from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views.email import (
    VerifyEmailAPIView,
    ConfirmOldEmail,
    RequestEmailChange,
    ConfirmNewEmail,
    ConfirmChangeEmail
)
from .views.authentication import (
    RegistrationAPIView,
    LoginAPIView,
    LogoutAPIView
)
from .views.password import (
    ResetPasswordAPIView,
    ForgotPasswordAPIView,
    ChangePasswordAPIView
)

from .views.update import UpdateUserAPIView
from .views.delete import (
    RequestAccountDelete,
    DeleteAccount
)
from .views.account_activation import AccountActivation
from users.views import (
    confirm_account_delete_page,
    account_activation_page
)

app_name = "users"

urlpatterns = [
    path(
        "register/",
        RegistrationAPIView.as_view(),
        name="register"
    ),
    path(
        "verify-email/<uid>/<token>/",
        VerifyEmailAPIView.as_view(),
        name="verify-email"
    ),
    path(
        "token/refresh/",
        TokenRefreshView.as_view(),
        name="token-refresh"
    ),
    path(
        "login/",
        LoginAPIView.as_view(),
        name="login"
    ),
    path(
        "logout/",
        LogoutAPIView.as_view(),
        name="logout"
    ),
    path(
        "password/forgot/",
        ForgotPasswordAPIView.as_view(),
        name="forgot-password"
    ),
    path(
        "password/reset/<str:uid>/<str:token>/",
        ResetPasswordAPIView.as_view(),
        name="reset-password"
    ),
    path(
        "password/change/",
        ChangePasswordAPIView.as_view(),
        name="password-change"
    ),
    path(
        "update/me/",
        UpdateUserAPIView.as_view(),
        name="update-user"
    ),
    path(
        "confirm-old-email-change/<uuid:change_request_id>/<str:token>/",
        ConfirmOldEmail.as_view(),
        name="confirm-old-email"
    ),
    path(
        "email/change",
        RequestEmailChange.as_view(),
        name="request-email-change"
    ),
    path(
        "confirm-new-email-change/<uuid:change_request_id>/<str:token>/",
        ConfirmNewEmail.as_view(),
        name="confirm-new-email"
    ),
    path(
        "confirm-email-change/<uuid:change_request_id>/",
        ConfirmChangeEmail.as_view(),
        name="confirm-change-email"
    ),
    path(
        "request-delete/me/",
        RequestAccountDelete.as_view(),
        name="request-account-delete"
    ),
    path(
        "confirm-delete/me/<str:uid>/<str:token>/",
        confirm_account_delete_page,
        name="confirm-account-delete-page"
    ),
    path(
        "delete/me/<str:uid>/<str:token>/",
        DeleteAccount.as_view(),
        name="delete-account"
    ),
    path(
        "activate-account/<str:uid>/<str:token>",
        account_activation_page,
        name="account-activation-page"
    ),
    path(
        "confirm-activate-account/<str:uid>/<str:token>",
        AccountActivation.as_view(),
        name="confirm-activate-account"
    )
]
