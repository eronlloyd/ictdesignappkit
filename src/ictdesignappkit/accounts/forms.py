"""Forms to sign in, and for administrators to add and change people."""

from django.contrib.auth.forms import AdminUserCreationForm, AuthenticationForm, UserChangeForm

from .models import User


class SignInForm(AuthenticationForm):
    # The same words for a wrong password and an unknown address, so neither gives away who
    # has an account.
    error_messages = AuthenticationForm.error_messages | {
        "invalid_login": "That email address and password don't match an account."
    }


class AddPersonForm(AdminUserCreationForm):
    class Meta:
        model = User
        fields = ("email", "first_name", "last_name")


class ChangePersonForm(UserChangeForm):
    class Meta:
        model = User
        fields = "__all__"
