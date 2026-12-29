`ictdesignappkit.accounts.company` lets people sign in with their company's own accounts, through an
OpenID Connect provider such as Microsoft Entra, Okta or Keycloak. It needs the new `company` extra and
`ACCOUNTS_COMPANY`; `docs/accounts.md` has the settings. A site that has accounts gets a new table, so
run `migrate` (eronlloyd/ictdesigntools#80).
