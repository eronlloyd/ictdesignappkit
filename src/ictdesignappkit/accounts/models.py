"""The user model. Every site shares it, so a site keeps what only it needs in a model of its own
that points here. Django can't cleanly change the login or the id once a site has a database."""

import uuid
from zoneinfo import available_timezones

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone


def validate_time_zone(name: str) -> None:
    if name not in available_timezones():
        raise ValidationError("Use a time zone's name, such as America/New_York.")


class UserManager(BaseUserManager["User"]):
    """Finds people by email address, in any mix of upper and lower case."""

    use_in_migrations = True

    def get_by_natural_key(self, email: str) -> User:
        return self.get(email=email.lower())

    def create_user(self, email: str, password: str | None = None, **fields) -> User:
        """Add a person. Without a ``password`` they can't sign in with one, as when another
        service signs them in."""
        if not email:
            raise ValueError("A person needs an email address.")
        user = self.model(email=email, **fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email: str, password: str | None = None, **fields) -> User:
        """Add an administrator, who may do anything. ``manage.py createsuperuser`` uses this."""
        if not all(fields.setdefault(name, True) for name in ("is_staff", "is_superuser")):
            raise ValueError("An administrator has is_staff and is_superuser on.")
        return self.create_user(email, password, **fields)


class User(AbstractBaseUser, PermissionsMixin):
    """A person who signs in. Their email address is kept in lower case, so it is one account
    however it is typed. What they may do comes from their groups."""

    class Units(models.TextChoices):
        METRIC = "metric", "Metric"
        IMPERIAL = "imperial", "Imperial"

    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    email = models.EmailField("email address", unique=True)
    first_name = models.CharField(max_length=150, blank=True)
    last_name = models.CharField(max_length=150, blank=True)
    job_title = models.CharField(max_length=150, blank=True)
    organization = models.CharField(max_length=150, blank=True)
    credentials = models.CharField(max_length=150, blank=True, help_text="Such as RCDD, PE.")
    phone = models.CharField(max_length=50, blank=True)
    time_zone = models.CharField(
        max_length=64,
        blank=True,
        validators=[validate_time_zone],
        help_text="Such as America/New_York. Empty for the site's own.",
    )
    units = models.CharField(
        "preferred units",
        max_length=8,
        blank=True,
        choices=Units,
        help_text="Empty for each page's own.",
    )
    is_staff = models.BooleanField(
        "administrator", default=False, help_text="May open the administration pages."
    )
    is_active = models.BooleanField(
        "active",
        default=True,
        help_text="May sign in. Turn this off instead of deleting a person, to keep their work.",
    )
    date_joined = models.DateTimeField(default=timezone.now, editable=False)

    objects = UserManager()

    EMAIL_FIELD = USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ()

    class Meta:
        verbose_name = "person"
        verbose_name_plural = "people"
        ordering = ("email",)
        constraints = (
            models.CheckConstraint(
                condition=models.Q(email=Lower("email")), name="appkit_accounts_email_lower"
            ),
        )

    def __str__(self) -> str:
        return self.get_full_name() or self.email

    def get_full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    def get_short_name(self) -> str:
        return self.first_name

    def clean(self) -> None:
        super().clean()
        self.email = self.email.lower()

    def save(self, *args, **kwargs) -> None:
        self.email = self.email.lower()
        super().save(*args, **kwargs)


class Identity(models.Model):
    """Who a person is at their company's sign-in provider (``ictdesignappkit.accounts.company``).
    The provider's own id for them stays the same when their name or address changes."""

    user = models.ForeignKey(User, models.CASCADE, related_name="identities")
    issuer = models.CharField(max_length=255)
    subject = models.CharField(max_length=255)
    linked_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        verbose_name = "company account"
        constraints = (
            models.UniqueConstraint(
                fields=("issuer", "subject"), name="appkit_accounts_identity_once"
            ),
        )

    def __str__(self) -> str:
        return f"{self.subject} at {self.issuer}"
