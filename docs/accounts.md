# Accounts

`ictdesignappkit.accounts` lets people sign in to a site with their email address and a password. It
holds the user model, the sign-in and password pages, and the administration page for people. A site
without accounts leaves it out and needs no database.

Install the kit with its `accounts` extra, `ictdesignappkit[accounts]`, for Argon2 password hashing.

## Settings

**Set `AUTH_USER_MODEL` before the site's first migration.** Django can't change it cleanly once a
database exists. This is a whole site that has only accounts:

```python
import django
from django.conf import settings

settings.configure(
    SECRET_KEY="only-for-this-example",
    INSTALLED_APPS=[
        "django.contrib.auth",
        "django.contrib.contenttypes",
        "django.contrib.sessions",
        "django.contrib.staticfiles",
        "ictdesignappkit.ui",
        "ictdesignappkit.accounts",
    ],
    MIDDLEWARE=[
        "django.middleware.security.SecurityMiddleware",
        "django.contrib.sessions.middleware.SessionMiddleware",
        "django.middleware.csrf.CsrfViewMiddleware",
        "django.contrib.auth.middleware.AuthenticationMiddleware",
    ],
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
    AUTH_USER_MODEL="appkit_accounts.User",
    PASSWORD_HASHERS=["django.contrib.auth.hashers.Argon2PasswordHasher"],
    AUTH_PASSWORD_VALIDATORS=[
        {
            "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
            "OPTIONS": {"min_length": 12},
        },
        {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    ],
    LOGIN_URL="accounts:login",
    LOGIN_REDIRECT_URL="/",
    LOGOUT_REDIRECT_URL="/",
)
django.setup()

from django.contrib.auth import authenticate, get_user_model
from django.core.management import call_command

call_command("migrate", verbosity=0)
people = get_user_model().objects
people.create_user("Sam@Example.com", "a long enough password", first_name="Sam", last_name="Reed")

print(authenticate(username="sam@example.com", password="a long enough password"))
print(authenticate(username="sam@example.com", password="a wrong one"))
```

```text
Sam Reed
None
```

Then include the pages in the `urlpatterns` of the site's `urls.py`, as
`path("accounts/", include("ictdesignappkit.accounts.urls"))`:

| Page | Name |
| --- | --- |
| `accounts/login/` | `accounts:login` |
| `accounts/logout/`, by POST only | `accounts:logout` |
| `accounts/password/` | `accounts:password` |
| `accounts/password/done/` | `accounts:password_done` |

To give a page the site's own look, put a template of the same name, such as
`ictdesignappkit/accounts/login.html`, in one of the site's template `DIRS`.

## People

- **An email address is one account**, however it is typed: it is kept in lower case, and the database
  refuses one that isn't.
- **An administrator adds people.** There is no sign-up page. `python manage.py createsuperuser` makes the
  first administrator. A site that installs `django.contrib.admin` gets a page to add and change the
  others.
- **What a person may do comes from their groups**, which each site defines.
- **Turn a person off instead of deleting them** (*Active*), so what they made keeps its owner.
- **Only the email address is required.** A person can also have a first and last name, job title,
  organization, credentials (such as RCDD), phone number, time zone and preferred units (metric or
  imperial). For now an administrator fills these in, and the kit's pages don't use the time zone or
  the units yet.
- **Keep what only one site needs in that site.** Its own model can point to a person with
  `settings.AUTH_USER_MODEL`.

## Not here yet

- **Nothing slows down someone who guesses passwords.** Until the kit does, put a rate limit on
  `accounts/login/` in the proxy in front of the site.
- Password reset by email, and sign-in through a company's own identity provider. Both are tracked in
  [ictdesigntools#80](https://github.com/eronlloyd/ictdesigntools/issues/80).
