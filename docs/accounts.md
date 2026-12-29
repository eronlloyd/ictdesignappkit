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
| `accounts/forgot/`, with `ACCOUNTS_PASSWORD_EMAIL` | `accounts:forgot` |

To give a page the site's own look, put a template of the same name, such as
`ictdesignappkit/accounts/login.html`, in one of the site's template `DIRS`.

## A new password by email

Set `ACCOUNTS_PASSWORD_EMAIL = True` once the site can send email. The sign-in page then has a link for
someone who forgot their password, and they get an email with a link to choose a new one.

- **Send in the background.** Give Django a mailer that only puts the email in a queue. Otherwise the page
  takes longer for an address that has an account, which tells a stranger that it does.
- **The page always says the same**, whether or not there is an account.
- **An administrator gets no link**, so that whoever runs the company's email can't take over the site.
  `python manage.py changepassword` on the server does it, or another superuser. Someone who has no
  password here, as they sign in with their company's account, gets none either.
- **One link in five minutes** is sent to an address.
- **A link works once**, and for as long as Django's `PASSWORD_RESET_TIMEOUT` says: three days, unless
  the site sets less.

## A company's own accounts

People can also sign in with the accounts they have at work, through a provider that speaks OpenID
Connect, such as Microsoft Entra, Okta, Google Workspace or Keycloak. Install the kit's `company` extra
as well, `ictdesignappkit[accounts,company]`, and say who the provider is:

```python
ACCOUNTS_COMPANY = {
    "name": "Acme",
    "issuer": "https://id.example.com/acme",
    "client_id": "from the provider",
    "client_secret": "from the provider, and kept out of the code",
}
```

At the provider, register the site as a web application whose redirect address is
`https://` + the site's name + `/accounts/company/done/`. The sign-in page then has a link to it, above
the form for a password.

- **`issuer` is the provider's exact name for itself**, down to a slash at the end. It is `issuer` on
  its page `.well-known/openid-configuration`. With Entra, use the address with your tenant's id, never
  `common` or `organizations`, which would let in every company's people.
- **A person is known by the provider's id for them**, not by an email address, which can be given to
  someone else. The first time someone comes, their address finds the account an administrator made, or
  makes a new one. `"add_people": False` turns making new ones off.
- **The provider has to vouch for the address** with `email_verified`. Entra doesn't send that. If
  only your company's administrators can set the addresses there, `"trust_email": True` goes without.
- **An administrator always signs in with a password.** Otherwise whoever runs the provider could take
  over the site. It is also the way in when the provider is down. That goes for someone who becomes one
  later too, so set a password for them.
- **A session lasts 12 hours**, or `"session_hours"`. Someone taken off at the provider can go on until
  then, so make them inactive here too if it is urgent.
- **Signing out ends the session here**, not the one at the provider.

The pages are `accounts:company` and `accounts:company_done`. A page that says why someone can't come in
is `ictdesignappkit/accounts/refused.html`. The sign-in page gets `company_name` and `company_url`.

## People

- **An email address is one account**, however it is typed: it is kept in lower case, and the database
  refuses one that isn't.
- **An administrator adds people.** There is no sign-up page. `python manage.py createsuperuser` makes the
  first administrator. A site that installs `django.contrib.admin` gets a page to add and change the
  others.
- **What a person may do comes from their groups**, which each site defines.
- **Only a superuser decides that**, and changes or deletes an administrator. Someone else with
  permission to change people can do the rest.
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
- Groups that come from the company's provider, tracked in
  [ictdesigntools#80](https://github.com/eronlloyd/ictdesigntools/issues/80).
