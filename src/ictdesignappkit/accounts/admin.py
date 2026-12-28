"""People in Django's administration pages, for a site that installs those."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .forms import AddPersonForm, ChangePersonForm
from .models import User


@admin.register(User)
class PersonAdmin(UserAdmin):
    form = ChangePersonForm
    add_form = AddPersonForm
    ordering = ("email",)
    list_display = ("email", "name", "is_active", "is_staff")
    search_fields = ("email", "name")
    readonly_fields = ("last_login", "date_joined")
    fieldsets = (
        (None, {"fields": ("email", "name", "password")}),
        ("Access", {"fields": ("is_active", "is_staff", "is_superuser", "groups")}),
        ("Dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "name", "usable_password", "password1", "password2"),
            },
        ),
    )
