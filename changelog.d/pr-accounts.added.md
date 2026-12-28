`ictdesignappkit.accounts` has a user model, `appkit_accounts.User`: people sign in with their
email address, and can have a name, job title, organization, credentials, phone number, time zone
and preferred units. It comes with pages to sign in, sign out and change a password, and an
administration page for people. A site that installs it now needs a database and
`AUTH_USER_MODEL`; `docs/accounts.md` has the settings (eronlloyd/ictdesigntools#80).
