from django.shortcuts import render


def confirm_account_delete_page(request, uid, token):
    return render(
        request,
        "users/confirm_account_delete.html",
        {
            "uid": uid,
            "token": token,
        }
    )
