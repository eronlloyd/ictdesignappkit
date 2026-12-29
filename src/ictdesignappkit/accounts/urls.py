"""Signing in and out, and changing a password or choosing a new one by email. A site
includes these where it wants them:
``path("accounts/", include("ictdesignappkit.accounts.urls"))``."""

from django.conf import settings
from django.contrib.auth import views
from django.contrib.auth.decorators import login_not_required
from django.http import Http404
from django.urls import path, reverse_lazy

from . import company
from .forms import ForgotForm, SignInForm

app_name = "accounts"

TEMPLATES = "ictdesignappkit/accounts"


class LoginView(views.LoginView):
    template_name = f"{TEMPLATES}/login.html"
    authentication_form = SignInForm
    redirect_authenticated_user = True

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["can_reset"] = resets_by_email()
        return context | company.login_context(self.request, self.get_redirect_url())


def resets_by_email() -> bool:
    return getattr(settings, "ACCOUNTS_PASSWORD_EMAIL", False)


class ByEmail:
    """A page that is there only if the site can send email."""

    @login_not_required  # Django marks its own dispatch, which this one hides
    def dispatch(self, *args, **kwargs):
        if not resets_by_email():
            raise Http404
        return super().dispatch(*args, **kwargs)


class ForgotView(ByEmail, views.PasswordResetView):
    template_name = f"{TEMPLATES}/forgot.html"
    form_class = ForgotForm
    subject_template_name = f"{TEMPLATES}/forgot_subject.txt"
    email_template_name = f"{TEMPLATES}/forgot_email.txt"
    success_url = reverse_lazy("accounts:forgot_sent")


class ForgotSentView(ByEmail, views.PasswordResetDoneView):
    template_name = f"{TEMPLATES}/forgot_sent.html"


class ForgotNewView(ByEmail, views.PasswordResetConfirmView):
    template_name = f"{TEMPLATES}/forgot_new.html"
    success_url = reverse_lazy("accounts:forgot_done")


class ForgotDoneView(ByEmail, views.PasswordResetCompleteView):
    template_name = f"{TEMPLATES}/forgot_done.html"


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
    path("forgot/", ForgotView.as_view(), name="forgot"),
    path("forgot/sent/", ForgotSentView.as_view(), name="forgot_sent"),
    path("forgot/done/", ForgotDoneView.as_view(), name="forgot_done"),
    path("forgot/<uidb64>/<token>/", ForgotNewView.as_view(), name="forgot_new"),
]
