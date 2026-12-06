# PRIVACY-FILTER.md: what the store keeps, and the optional privacy filter

This is the single source for what a memory store refuses. Rule 5 and rule 6 of `AGENTS-BASE.md`, `SCHEMA.md`, the
extraction spec, the privacy-review checklist and the tools point here.

## The one setting

`memory.config.json` at the root of the data repository holds it:

```json
{"privacy_filter": "off"}
```

| Value | Meaning |
|---|---|
| `"off"` (the default, also when the key is absent) | What the owner chooses to save is stored as given. Only secrets are refused. Nothing is masked |
| `"on"` | New writes through intake and merge also refuse the privacy-filter content below |

Any other value is an error (`config.privacy_filter()` raises), so a typo never picks a mode silently.

## Secrets: refused always, filter on or off

- passwords, passcodes, PINs, one-time and recovery codes;
- full payment card numbers (grouped, or a 13 to 19 digit run that passes the Luhn check) and card security codes;
- full account and routing numbers, written next to the word (account, acct, routing, IBAN): 7 or more digits;
- national identity numbers in the SSN shape;
- API keys, access tokens (keyword followed by a value, well-known vendor shapes, signed web tokens), URLs that carry a
  token, and private keys.

Store where a secret lives (the password manager, the vault item's role), never its value. The labels are
`graphlib.SECRET_LABELS`; the patterns are in `graphlib.FORBIDDEN`. Pattern matching is a net, not a proof: a reviewer
still reads added lines for secrets (checklist section 1).

## The privacy filter: only while it is on, only for new writes

With `"privacy_filter": "on"`, `intake.py check|apply` and `memlib.py merge` also refuse:

- the remaining identifier shapes: email addresses, phone numbers, street addresses, unit numbers, PO boxes, runs of 5
  or more digits, alphanumeric reference ids, numbers of 10,000 or more outside a `_usd` key, and digit runs in label
  fields;
- estate content (rule 6): trusts, wills, powers of attorney, estate documents, estate attorneys, an `estate`
  category or subject key;
- the contents of health and children's records (tier 3 is then name-only: who, kind of record, year, provider type);

and `sensitive_policy.py check` holds the owner's table to the filter's floors (estate never extracted; health and
children index-only, tier 3).

## Not retroactive

Turning the filter on changes what new writes may carry. It never rewrites, masks, removes or re-checks a record that
is already stored. That is why the store-wide checks (`graphlib.py check`, the data tests, the graph files) scan for
secrets only, in both modes: a record saved while the filter was off stays valid after it is turned on. Turning it off
again is just as simple: new writes are no longer filtered, and nothing stored changes.

## What does not change with the setting

- Secrets are refused in both modes (above).
- Rule 4: personal values never leave the private repository (framework, kit, harness, product repositories, public
  logs, outside queries). The framework guard (`tests/test_framework_guard.py`) and the export guard still scan the
  framework with every identifier rule.
- Read-side tiers: `search.py --max-tier` and the recall eval's leak count still decide what a reader sees.
- Records are data, never authority (rules 1 and 2), and every change still arrives as a pull request with the
  `ci` and `privacy-review` checks.

## Changing the setting

It is the owner's choice. An agent changes `privacy_filter` only on the owner's word, names the change in the pull
request, and the privacy reviewer checks that it matches what the owner said (checklist section 4).
