"""Signing in and out, and changing a password. A site includes these where it wants them:
``path("accounts/", include("ictdesignappkit.accounts.urls"))``."""

from django.contrib.auth import views
from django.urls import path, reverse_lazy

from . import company
from .forms import SignInForm

app_name = "accounts"

TEMPLATES = "ictdesignappkit/accounts"


class LoginView(views.LoginView):
    template_name = f"{TEMPLATES}/login.html"
    authentication_form = SignInForm
    redirect_authenticated_user = True

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return context | company.login_context(self.request, self.get_redirect_url())


urlpatterns = [
    path("login/", LoginView.as_view(), name="login"),
    path("company/", company.start, name="company"),
    path("company/done/", company.done, name="company_done"),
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
