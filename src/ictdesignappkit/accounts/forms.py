"""Forms to sign in, and for administrators to add and change people."""

from django.contrib.auth.forms import (
    AdminUserCreationForm,
    AuthenticationForm,
    PasswordResetForm,
    UserChangeForm,
)
from django.core.cache import cache

from .models import User


class SignInForm(AuthenticationForm):
    # The same words for a wrong password and an unknown address, so neither gives away who
    # has an account.
    error_messages = AuthenticationForm.error_messages | {
        "invalid_login": "That email address and password don't match an account."
    }


ASK_AGAIN_S = 5 * 60


class ForgotForm(PasswordResetForm):
    """Sends a link to choose a new password, but at most one in five minutes to an address, so that
    nobody can fill someone's mailbox. (The count is kept in Django's cache, which may be one for
    each of the server's processes.)

    An administrator gets none. Otherwise whoever runs the company's email could take over the site
    (``ictdesignappkit.accounts.company`` refuses them for the same reason)."""

    def get_users(self, email):
        for user in super().get_users(email):
            if user.is_staff or user.is_superuser:
                continue
            if cache.add(f"appkit_accounts.forgot.{user.pk}", 1, ASK_AGAIN_S):
                yield user


class AddPersonForm(AdminUserCreationForm):
    class Meta:
        model = User
        fields = ("email", "first_name", "last_name")


class ChangePersonForm(UserChangeForm):
    class Meta:
        model = User
        fields = "__all__"
