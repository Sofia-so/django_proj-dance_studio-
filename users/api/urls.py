from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    RegistrationAPIView,
    VerifyEmailAPIView,
    LoginAPIView,
    LogoutAPIView,
    ResetPasswordAPIView,
    ForgotPasswordAPIView,
    ChangePasswordAPIView,
    UpdateUserAPIView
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
        "confirm-email-change/<uuid:request_id>/<str:token>/",
        ConfirmOldEmail.as_view(),
        name="confirm-old-email"
)
]
