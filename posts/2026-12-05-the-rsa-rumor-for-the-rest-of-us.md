---
title: RSA, if you already live in APIs
date: 2026-12-05
tag: security
summary: Two keys, what they do on a JWT, where SSO and token exchange use them, and what last week's rumor did not break.
---

If you build APIs, you already use this. The request comes in over HTTPS. The caller presents a bearer token. When that token is a JWT with `alg` set to `RS256`, the signature was made with RSA, and your service checks it with a public key. The same public key is what single sign-on and token exchange quietly depend on.

RSA is three surnames: Rivest, Shamir, Adleman, the people who published the scheme in the 1970s. RSA Security, the company that sells login products, is a different thing that happens to share the initials. Last week a rumor used those initials to mean "online banking is unlocked." The papers that followed were about a different lock. Both sentences are easier once the picture is clear.

## Two keys, and the two jobs they have

Start with the key you already know from `HS256`. One secret. Whoever has it can mint a token, and whoever has it can check a token. You share that secret with every service that needs to verify. That works inside one box. It gets awkward the moment five APIs all need to trust the same issuer, because every one of them can also forge tokens.

RSA makes a pair instead of a single secret. The two halves are generated together. They are just numbers, very large ones. Publishing one half does not reveal the other, because recovering the private half means factoring a number that is two enormous primes multiplied together. "2048-bit" is the size of that number. Bigger is slower to break and slower to use. You do not write this arithmetic. A library did, and your API calls the library.

The pair has two jobs. They are easy to mix up, and the mix-up is why JWTs feel mysterious.

![Hide a message with a public padlock, or prove who sent a readable letter with a private seal](../assets/rsa-two-jobs.jpg)

**Hide.** You lock a message with someone else's public key. Only their private key opens it. Anyone can close that padlock. One person can open it. APIs almost never encrypt a JSON body this way. RSA is slow, and request bodies are large. HTTPS uses a public key only for a moment, to agree on a fast shared secret, and then the bytes of the request ride on that fast secret.

**Prove.** You stamp a message with your own private key. Anyone who has your public key can check the stamp. The letter stays readable. Editing one character breaks the stamp. This is the job your API does on every authenticated call.

The private key stays with the signer. For most of us that signer is the identity provider, not the API. The API holds the public key and a list of checks.

## A JWT is a signed letter

A JWT is three pieces of text joined by dots: header, payload, signature.

![A JWT split into a header, a readable payload, and a signature](../assets/rsa-jwt-parts.jpg)

The header names the algorithm. `RS256` means "RSA signature, with SHA-256." The payload is the claims: who the caller is, which API the token was minted for, when it expires. It is base64, which looks secret and is not. Anyone who has the string can read it. The signature is the stamp. It is the only part the private key creates, and the only part the public key is asked to judge.

```python
import base64
import json

def read_claims(token):
    payload = token.split(".")[1]
    padding = "=" * (-len(payload) % 4)
    raw = base64.urlsafe_b64decode(payload + padding)
    return json.loads(raw)
```

That function does no security check. It only shows why you must not put a password, a card number, or a raw secret in a JWT. The signature does not hide the payload. It stops a stranger from changing `"role": "reader"` into `"role": "admin"` and still having a token your API will accept.

Checking it is a library call, and the key you pass is the public one:

```python
import jwt

def caller(authorization, public_key):
    scheme, token = authorization.split(" ", 1)
    if scheme.lower() != "bearer":
        raise PermissionError("bearer token required")
    return jwt.decode(
        token,
        public_key,
        algorithms=["RS256"],
        audience="orders-api",
        issuer="https://login.example",
    )
```

Four checks, and they are the whole of "is this caller allowed to reach this route":

- The signature matches the public key. Someone with the private key stamped this exact payload.
- The issuer is the identity provider you trust, not a token from a stranger's auth server.
- The audience is this API. A token minted for the billing API is not a token for the orders API.
- The expiry is still in the future. Libraries check this when you decode.

Pass `algorithms` yourself. A token is allowed to name its own algorithm in the header, and a sloppy verifier will believe it, including the infamous `none`. Your API decides the algorithm. The token does not.

`ES256` is the same shape with different math. E is elliptic curves, another public-key scheme. Private key signs, public key checks, payload still readable. If a design note says "move this API off RSA," the code change is often "also accept `ES256`" and "fetch the new public key," not a new endpoint.

## SSO is a public key you agreed to trust

Single sign-on means the user types a password into the identity provider, once. Your API never sees that password. The identity provider signs a token with its private key. Your API, or the app in front of it, already has the matching public key, or it fetches the key from a URL the provider publishes. That URL is the JWKS endpoint: a small JSON document of public keys. The JWT header carries a `kid`, a key id, so you know which key in the document stamped this token. Providers rotate keys. Your client should follow `kid` instead of pinning one key forever in a config file.

![Login at the identity provider, a signed token, and your API checking it with the public key](../assets/rsa-sso-api.jpg)

Some older SSO still uses SAML. The idea does not change. The identity provider signs an XML assertion with its private key. Your side checks that signature with the public key from the provider's metadata. The user still typed the password somewhere else.

This is why five product teams can trust one login. They do not share a secret. They share a published key, and each of them can check a stamp without being able to make one.

## Token exchange is the same stamp, a new audience

A user token arrives at your API, and your API has to call another API on that user's behalf. The downstream API will reject the token, because the audience is you, not them. Token exchange is the fix. You hand the token you have to the authorization server. It checks that stamp, then mints a new token for the downstream audience, signed with the same private key.

```python
import requests

def exchange(user_token, client_id, client_secret):
    response = requests.post(
        "https://login.example/oauth/token",
        data={
            "grant_type": "urn:ietf:params:oauth:grant-type:token-exchange",
            "subject_token": user_token,
            "subject_token_type": "urn:ietf:params:oauth:token-type:access_token",
            "audience": "billing-api",
            "client_id": client_id,
            "client_secret": client_secret,
        },
        timeout=5,
    )
    response.raise_for_status()
    return response.json()["access_token"]
```

The new token is readable too. What changed is the audience, and sometimes the scopes. The downstream API runs the same four checks against its own name. Service-to-service calls, the client-credentials grant, are the version with no user: your service authenticates, the authorization server signs an access token, the other API verifies `RS256`. Same public key. Same habit.

Two rules sit on top of the snippet. Send the user's token only to the authorization server, over HTTPS. And the private key that signs these tokens does not belong in your repo, your container env as a pasted PEM you copied into Slack, or your logs. If you can mint tokens, you are the identity provider. Most APIs are not.

## What last week was about

On Sunday, November 29, a post on X said a frontier AI lab may have cracked 2048-bit RSA. Elon Musk replied, "I've heard this from a few people." Markets treated the initials as the story. By Monday's close Palo Alto Networks was up about 10%, Cloudflare about 12%, and Anthropic, the lab the rumor pointed at, about 16%.

That night Anthropic published four papers. They were not about RSA. They were about lattice cryptography, the math under ML-KEM and ML-DSA, two standards NIST finished in 2024 as the locks a future quantum computer should not be able to break. One paper gives a quantum algorithm that beats older attacks on those problems, at key sizes much larger than the ones anyone deploys. Anthropic wrote that at real sizes the method is still dramatically slower than attacks that already exist, that they tried to turn it into a practical break, and that they could not.

A group of outside cryptographers, the Cryptography Incident Review Group, had seen the work since November 16. On November 30 they said the attack falls far short of compromising those NIST standards. They called the scale galactic. It also needs a large quantum computer. They added that the attack will probably be improved, and that nobody yet knows whether a later version reaches the key sizes products use. Scott Aaronson called it a major piece of cryptanalysis, and not an imminent danger to current encryption.

So the rumor and the papers pointed at opposite generations. The rumor said today's stamp can be forged. The papers poked at the stamp the industry is moving toward, and did not forge that one either.

There is a slower clock underneath, and it was running before any of this. A big enough quantum computer is expected, someday, to break RSA and elliptic curves. NIST's plan deprecates those algorithms after 2030 and disallows them after 2035. Someone can record encrypted traffic now and hope to read it then. People call that harvest now, decrypt later. It is why the dates exist. It does not let anyone edit a JWT this afternoon.

Later that week the NSA told operators of national security systems to speed the move, and a long list of companies said the same in public. Some of what labs briefed to the government is still unpublished. A guess about that briefing is not a finding. The published result does not break RSA-2048, and it does not break the lattice standards at the sizes in products.

## What you change in an API, and what you leave alone

Leave TLS verification on. A scary headline is a bad reason to ship `verify=False`, and a bad reason to accept whatever `alg` a token announces. A rushed rotation of signing keys, done because Slack is loud, is how you log every client out and learn who cached the old JWKS too long.

Look at the service you own and answer four questions.

- Are the tokens you accept `HS256`, `RS256`, or `ES256`? If they are `HS256`, every verifier holds the minting secret. That is worth a design conversation even in a quiet week.
- Which JWKS URL do you fetch, and do you select the key by `kid`?
- Which issuer and which audience do you require?
- If you exchange tokens, which audience do you ask for, and which API do you send the result to?

Keep the JWT library and the TLS stack on their updates. If a practical break ever shows up, it will show up as a release note. The private key stays with the identity provider. The public key is the one your API is allowed to know.

The Fortune account of the rumor and the papers is [here](https://fortune.com/2026/12/01/elon-musk-rsa-encryption-rumor-anthropic-claude-post-quantum-lattice-cryptography/). RSA Security's note, including the "this was not RSA-2048" answer, is [here](https://www.rsa.com/resources/blog/products-and-solutions/rsa-security-lattice-cryptography-and-rsa-2048/).
