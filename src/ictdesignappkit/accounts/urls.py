"""Signing in and out, and changing a password. A site includes these where it wants them:
``path("accounts/", include("ictdesignappkit.accounts.urls"))``."""

from django.contrib.auth import views
from django.urls import path, reverse_lazy

from .forms import SignInForm

app_name = "accounts"

TEMPLATES = "ictdesignappkit/accounts"

urlpatterns = [
    path(
        "login/",
        views.LoginView.as_view(
            template_name=f"{TEMPLATES}/login.html",
            authentication_form=SignInForm,
            redirect_authenticated_user=True,
        ),
        name="login",
    ),
    path("logout/", views.LogoutView.as_view(), name="logout"),
    path(
        "password/",
        views.PasswordChangeView.as_view(
            template_name=f"{TEMPLATES}/password.html",
            success_url=reverse_lazy("accounts:password_done"),
        ),
        name="password",
    ),
    path(
        "password/done/",
        views.PasswordChangeDoneView.as_view(template_name=f"{TEMPLATES}/password_done.html"),
        name="password_done",
    ),
]
