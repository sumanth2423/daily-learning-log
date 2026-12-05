---
title: RSA, if you already live in APIs
date: 2026-12-05
tag: security
summary: What a signature is, who creates it, how an API checks it before the handler runs, and what last week's rumor did not break.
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

## What a signature is

It is not a person signing paper, and it is not a picture of your name. A signature is a short block of bytes, computed from the message. For an RSA key of 2048 bits, that block is 256 bytes. In a JWT those bytes are then written as base64 text and stuck on the end.

Nobody holds a pen. At the moment a token is issued, a program at the identity provider calls the private key. The user has already proved who they are, with a password, a second factor, or an existing SSO session. The identity provider believes that proof, writes the claims, and creates the signature. Your API is not in that room. On each request it only checks a signature someone else already made.

The creation has two steps, and the check repeats the first one.

![The identity provider hashes the message and signs the digest. The API hashes the same message and checks the signature with the public key.](../assets/rsa-what-a-signature-is.svg)

First, hash the exact bytes. SHA-256 takes any message and returns 32 bytes, the digest. The same bytes always give the same digest. Change one character and the digest is unrecognizable. That is the whole point of the hash: the API does not have to compare the original message against a stored copy. It can recompute.

```python
import hashlib

original = hashlib.sha256(b"header.payload").hexdigest()
edited = hashlib.sha256(b"header.payloae").hexdigest()
```

Those two hex strings share nothing useful. A signature made over the first digest will fail against the second, because the API hashes whatever message arrived, not the message the signer remembers.

Second, the private key transforms that digest into the signature bytes. RSA does this with the private half of the key pair. The matching public half can test the result. It answers yes or no. It cannot produce a fresh signature. That one-way door is why every API can be given the public key, and why losing the private key is a different kind of incident from leaking the public one.

In Python, the call the identity provider's library makes looks like this. `RS256` is this operation with SHA-256, in the padding scheme named PKCS#1 v1.5. You will rarely write it yourself. You should be able to recognize it.

```python
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding

def sign(private_key, message: bytes) -> bytes:
    return private_key.sign(message, padding.PKCS1v15(), hashes.SHA256())

def verify(public_key, message: bytes, signature: bytes) -> None:
    public_key.verify(signature, message, padding.PKCS1v15(), hashes.SHA256())
```

`verify` throws when the signature was made by a different private key, or when `message` is not the same bytes that were signed. That exception is a 401. A missing scope, later, is a 403. They are different failures, and the signature only covers the first.

One direction is worth keeping straight, because senior API work has both. On the way in, the identity provider created the signature and your API verifies it. On the way out, if your service signs webhooks, your service holds a private key and creates the signature, and the receiver verifies it with your public key. Same math. Opposite desk.

## A JWT is that signature, on one exact string

A JWT is three pieces of text joined by dots: header, payload, signature.

![A JWT split into a header, a readable payload, and a signature](../assets/rsa-jwt-parts.jpg)

The header names the algorithm. `RS256` means "RSA signature, with SHA-256." The payload is the claims: who the caller is, which API the token was minted for, when it expires. It is base64, which looks secret and is not. Anyone who has the string can read it.

The bytes that were actually signed are not the decoded JSON. They are the ASCII of the first two pieces, including the dot between them: `base64url(header) + "." + base64url(payload)`. The signature is the third piece. Libraries get this right. Hand-rolled verifiers often hash the decoded payload instead, and then every genuine token fails, or, worse, they compare the wrong thing and a forged one passes.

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

A valid signature means the identity provider stamped these exact claims. It does not yet mean this route is allowed. These are the checks that belong with the signature:

- The signature matches the public key for this `kid`. The private key that stamps your tokens produced it, over these exact bytes.
- The issuer is the identity provider you trust, not a token from a stranger's auth server.
- The audience is this API. A token minted for the billing API is not a token for the orders API.
- The expiry, and `nbf` if it is present, still make sense. Allow a small clock skew, on the order of a minute, or you will 401 clients whose clocks are slightly ahead.

Pass `algorithms` yourself. A token is allowed to name its own algorithm in the header, and a sloppy verifier will believe it, including the infamous `none`. Your API decides the algorithm. The token does not.

`ES256` is the same shape with different math. E is elliptic curves, another public-key scheme. Private key signs, public key checks, payload still readable. If a design note says "move this API off RSA," the code change is often "also accept `ES256`" and "fetch the new public key," not a new endpoint.

## What runs before your handler

The signature check is one step in the path a request takes. It sits in front of the business code, and it is not the only step.

![A request passes TLS, then authentication, then authorization, and only then your handler](../assets/rsa-request-path.jpg)

TLS has already finished before your handler thinks about the token. The pipe is encrypted. The certificate check happened in the library or at the load balancer. The bearer token is a second question, asked inside that pipe: who is calling, and did the identity provider say so.

A service that keeps those steps in order looks like this. `authenticate` can fail before `authorize` runs, and `authorize` can fail before `create_order` sees the body.

```python
def handle(request, keys):
    claims = authenticate(request, keys)
    authorize(claims, request.method)
    return create_order(claims["sub"], request.json)

def authenticate(request, keys):
    token = bearer_token(request.headers["Authorization"])
    signing_input, signature = split_signed_bytes(token)
    header = decode_part(token, 0)
    if header.get("alg") != "RS256":
        raise PermissionError("unexpected algorithm")
    public_key = keys.by_kid(header["kid"])
    verify(public_key, signing_input, signature)
    claims = decode_part(token, 1)
    if claims["iss"] != "https://login.example":
        raise PermissionError("issuer")
    if "orders-api" not in as_list(claims["aud"]):
        raise PermissionError("audience")
    if claims["exp"] < now() - 60:
        raise PermissionError("expired")
    return claims

def authorize(claims, method):
    scopes = set(claims.get("scope", "").split())
    needed = "orders.write" if method == "POST" else "orders.read"
    if needed not in scopes:
        raise PermissionError(needed)
```

`verify` is the signature. Everything after it is the API being picky about claims the signature has already bound to those bytes. Decode the payload for real decisions only after `verify` returns. Reading `role` out of an unchecked token is how a forged body becomes a privileged call.

In production this is one library call, the `jwt.decode` above, plus a scope check you still write yourself. The expanded form is the list to brush up against when a 401 is hard to explain: algorithm, `kid`, signature, issuer, audience, expiry. Then scopes. Then, for a read of one customer's order, whether `claims["sub"]` owns that order. A perfect signature on user A's token does not make user B's order theirs. That last check is authorization against your data, and no identity provider can do it for you.

Two layouts show up on real platforms.

The service verifies the JWT itself. It caches the JWKS document, refreshes when it sees an unknown `kid`, and refuses to serve if the cache is empty and the fetch fails. Failing open here means accepting tokens you could not check.

Or the gateway verifies the JWT, and forwards the claims as headers. That is a sound design only if the service cannot be reached except through the gateway. A client who can hit the pod and set `X-User-Id` has skipped the signature entirely. Either verify again in the service, or make the network such that the gateway is the only door.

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
