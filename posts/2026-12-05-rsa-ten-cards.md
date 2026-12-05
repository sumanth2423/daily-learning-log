---
title: RSA, in ten cards
date: 2026-12-05
tag: security
summary: Ten pictures for people who build APIs. Each one shows the idea, and what breaks if that idea fails.
---

These sit next to the longer note, [RSA, if you already live in APIs](2026-12-05-the-rsa-rumor-for-the-rest-of-us.html). Each card is one idea. The band at the bottom is the failure mode.

![A bearer token whose algorithm is RS256, which is an RSA signature](../assets/card-01-you-already-use-rsa.png)

![The private key stays at the identity provider. APIs receive only the public key.](../assets/card-02-two-keys.png)

![Hiding a message with a public padlock, versus proving a readable letter with a private-key stamp](../assets/card-03-hide-or-prove.png)

![The identity provider creates a 256-byte signature. The API only checks it.](../assets/card-04-signature-is-bytes.png)

![Hash the bytes, sign with the private key, and reject the token if one character changed](../assets/card-05-how-the-check-works.png)

![A readable JWT payload changed from reader to admin, which breaks the old signature](../assets/card-06-payload-is-readable.png)

![Check signature, issuer, audience, and expiry before you look at scope](../assets/card-07-four-checks.png)

![TLS, then authenticate, then authorize, and only then the handler](../assets/card-08-request-path.png)

![SSO signs in at the identity provider. Token exchange mints a new audience.](../assets/card-09-sso-and-exchange.png)

![RSA-2048 was not broken. Do not turn off TLS verification because of the rumor.](../assets/card-10-the-rumor.png)
