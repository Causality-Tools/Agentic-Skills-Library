# Runbook: rotate the token signing key

**Status:** ready. **Owner:** platform engineer. **Written:** 2027-01-28, by platform engineer. **Tried:** 2027-02-02.
**Environment:** production. **Takes about:** 20 minutes.

## When to use

The signing key is 80 days old (alert "signing key age"), or a key may have leaked.

## Before you start

- Access: the ops vault role `signing-admin`.
- Tools: `keyctl` 3.x on the bastion.
- Tell: on-call engineer, through #ops, that you are starting.
- Check: `keyctl list --active` shows exactly one active key.

## Steps

### 1. Make a new key

```sh
keyctl create --kind signing --label <NEW_LABEL>
```

Expect: `created <NEW_LABEL> state=pending`.
If not: stop and escalate.

### 2. Publish the new key's public half

```sh
keyctl publish <NEW_LABEL>
```

Expect: `published <NEW_LABEL>`, and the key list page shows two keys.
If not: stop and escalate.

### 3. Switch signing to the new key

```sh
keyctl activate <NEW_LABEL>
```

If not: run step 3 again once.

### 4. Wait for old tokens to expire

Manual: wait 60 minutes, the longest token lifetime.

Expect: `keyctl stats <OLD_LABEL>` shows `verifications_last_10m=0`.
If not: wait 10 more minutes and look again.

### 5. Remove the old key

```sh
rm -rf /srv/signing/keys/previous
keyctl retire <OLD_LABEL>
```

Expect: `retired <OLD_LABEL>`.
If not: stop and escalate.

## Check it worked

- `keyctl list --active` shows one active key, labelled <NEW_LABEL>, and the login error rate stays under 0.5%.

## Stop and escalate

- Stop if the login error rate goes above 2% at any step. Escalate to: Orrin Vale, through the phone.
