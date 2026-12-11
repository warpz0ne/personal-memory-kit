# Account sign-up checklist (generic)

Use whenever an agent opens a new account for the owner. Owner-specific values live in the data layer (see the owner rules file).

1. Read the owner's sign-up standard in the data layer before starting.
2. Email: use the per-account alias the owner supplies; never reuse a shared address.
3. Credentials: the owner saves the login in the owner's own password manager; the agent never invents or stores a password outside the vault.
4. Privacy: opt out of marketing and data sharing, pick the most private profile visibility, prefer no public profile.
5. Second factor: prefer authenticator (TOTP); hand the setup secret to the owner; record which method was enrolled.
6. Record the new account (site, 2FA method, privacy settings applied) in the data layer, never in the framework. Never write a credential into the repository (rule 5). The alias or address may be recorded when the owner chooses to save it, unless the privacy filter is on (docs/PRIVACY-FILTER.md); then note only that an alias exists and where the owner keeps it.
