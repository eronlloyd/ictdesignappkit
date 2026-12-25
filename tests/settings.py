"""The smallest site that installs both apps, for the tests."""

from pathlib import Path

SECRET_KEY = "test-only-secret-key-not-used-anywhere-else-0123456789-abcdefghij"  # noqa: S105 (tests only)
DEBUG = False
ALLOWED_HOSTS = ["testserver"]
INSTALLED_APPS = [
    "django.contrib.staticfiles",
    "ictdesignappkit.ui",
    "ictdesignappkit.accounts",
]
MIDDLEWARE = ["ictdesignappkit.ui.middleware.PermissionsPolicyMiddleware"]
ROOT_URLCONF = "tests.urls"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [Path(__file__).parent / "templates"],
        "APP_DIRS": True,
    }
]
STATIC_URL = "/static/"
USE_TZ = True
