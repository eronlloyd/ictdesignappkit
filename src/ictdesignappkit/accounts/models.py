"""The user model. Django can't change it cleanly once a site has a database, so it holds only
what every site needs; a site keeps anything more in a model of its own that points here."""

import uuid

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone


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

    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    email = models.EmailField("email address", unique=True)
    name = models.CharField(max_length=150, blank=True)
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
        return self.name or self.email

    def clean(self) -> None:
        super().clean()
        self.email = self.email.lower()

    def save(self, *args, **kwargs) -> None:
        self.email = self.email.lower()
        super().save(*args, **kwargs)
