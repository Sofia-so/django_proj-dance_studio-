from django.shortcuts import render
from django.views.decorators.http import require_http_methods
from django.core.exceptions import ValidationError
from django.http import HttpResponse

from users.services.account_activation import confirm_account_activation


def confirm_account_delete_page(request, uid, token):
    return render(
        request,
        "users/confirm_account_delete.html",
        {
            "uid": uid,
            "token": token
        }
    )


@require_http_methods(["GET", "POST"])
def account_activation_page(request, uid, token):
    if request.method == "GET":
        return render(
            request,
            "users/account_activation.html",
            {
                "uid": uid,
                "token": token
            }
        )

    password = request.POST.get("password")
    password_confirm = request.POST.get("password_confirm")

    if not password or not password_confirm:
        return render(
            request,
            "users/account_activation.html",
            {
                "uid": uid,
                "token": token,
                "error": "Both password fields are required."
            },
            status=400
        )

    if password != password_confirm:
        return render(
            request,
            "users/account_activation.html",
            {
                "uid": uid,
                "token": token,
                "error": "Passwords do not match."
            },
            status=400
        )

    try:
        confirm_account_activation(
            uid,
            token,
            password
        )
    except ValidationError as exc:
        return render(
            request,
            "users/account_activation.html",
            {
                "uid": uid,
                "token": token,
                "error": exc.message
            },
            status=400
        )

    return HttpResponse(
    "Your account has been successfully activated."
    )
