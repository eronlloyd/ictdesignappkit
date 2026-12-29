"""People in Django's administration pages, for a site that installs those."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .forms import AddPersonForm, ChangePersonForm
from .models import Identity, User

RIGHTS = ("is_staff", "is_superuser", "groups")


def _may_touch(request, person: User | None) -> bool:
    return request.user.is_superuser or not (person and (person.is_staff or person.is_superuser))


class IdentityInline(admin.TabularInline):
    """Remove one to let the person's next sign-in link their account again."""

    model = Identity
    extra = 0
    readonly_fields = ("issuer", "subject", "linked_at")

    def has_add_permission(self, request, obj=None) -> bool:
        return False


@admin.register(User)
class PersonAdmin(UserAdmin):
    """Someone with permission to change people may do so, but only a superuser changes or deletes
    an administrator, or decides what a person may do. Otherwise that permission would be enough to
    take over a superuser's account, or to become one."""

    form = ChangePersonForm
    add_form = AddPersonForm
    ordering = ("email",)
    list_display = ("email", "first_name", "last_name", "organization", "is_active", "is_staff")
    search_fields = ("email", "first_name", "last_name", "organization")
    readonly_fields = ("last_login", "date_joined")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (
            "About",
            {
                "fields": (
                    "first_name",
                    "last_name",
                    "job_title",
                    "organization",
                    "credentials",
                    "phone",
                )
            },
        ),
        ("Preferences", {"fields": ("time_zone", "units")}),
        ("Access", {"fields": ("is_active", "is_staff", "is_superuser", "groups")}),
        ("Dates", {"fields": ("last_login", "date_joined")}),
    )

    def has_change_permission(self, request, obj=None) -> bool:
        return super().has_change_permission(request, obj) and _may_touch(request, obj)

    def has_delete_permission(self, request, obj=None) -> bool:
        return super().has_delete_permission(request, obj) and _may_touch(request, obj)

    def get_readonly_fields(self, request, obj=None):
        fields = super().get_readonly_fields(request, obj)
        return fields if request.user.is_superuser else (*fields, *RIGHTS)

    def get_inlines(self, request, obj):
        return [IdentityInline] if obj else []  # a new person has none

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "email",
                    "first_name",
                    "last_name",
                    "usable_password",
                    "password1",
                    "password2",
                ),
            },
        ),
    )
