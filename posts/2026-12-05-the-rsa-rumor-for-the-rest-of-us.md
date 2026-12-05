---
title: The RSA rumor, for the rest of us
date: 2026-12-05
tag: security
summary: RSA-2048 was not broken. The papers were about the next lock, and a working engineer still has a Monday list.
---

On Sunday, a post on X said a frontier AI lab may have cracked 2048-bit RSA, the encryption under a lot of online banking. Elon Musk replied, "I've heard this from a few people." By Monday's close the market had treated that as news. Palo Alto Networks was up about 10%, Cloudflare about 12%, and Anthropic, the lab the rumor pointed at, about 16%.

That night Anthropic published the papers. They were not about RSA.

I don't design cryptosystems. I ship services. This is the version of the week I want on hand the next time a Slack thread starts with "are we exposed?"

## Two different locks

RSA is a public-key scheme from the 1970s. Everyone can hold the public key. Only you hold the private one. The hard part, stated loosely, is factoring a number that is two enormous primes multiplied together. "2048-bit" is the size of that number. Bigger is slower to break and slower to use.

You meet it without noticing. An HTTPS call has a handshake, and RSA or its cousin, elliptic curves, is often inside that handshake. A token signed with `RS256` is RSA with a hash. Some SSH keys are RSA. The code you wrote is usually one line that trusts a library.

```python
import requests
import jwt

def call_bank():
    return requests.get("https://bank.example")

def issue_token(user_id, private_key):
    return jwt.encode({"sub": user_id}, private_key, algorithm="RS256")
```

`RS256` is the whole briefing. Those five characters mean the signature is RSA.

RSA Security, the company, is a different noun. They sell identity products. On December 3 they had to publish a note that says, in plainer words: we are not the algorithm, and the algorithm was not broken. A week in which a company has to explain its own initials is a messy week.

## What the papers were about

The four papers, which Anthropic says unreleased Claude models helped find, are about lattice cryptography. Lattices are the math under ML-KEM and ML-DSA, two standards NIST finished in 2024 so the world would have locks a future quantum computer cannot kick in. People have been moving toward those locks because a big enough quantum computer is expected to break RSA and elliptic curves. NIST's transition plan, published in October, deprecates those older algorithms after 2030 and disallows them after 2035.

So the rumor and the research pointed at opposite generations. The rumor said today's lock is open. The research poked at tomorrow's lock.

One paper describes a quantum algorithm that attacks the problems behind both standards faster than the previous best ideas, and only at key sizes much larger than the ones anyone deploys. Anthropic wrote that for real-world sizes the method is still dramatically slower than attacks that already exist, that they tried to stretch it into a practical break, and that they could not. Their line was that the results do not have practical consequences for today's security systems.

The Cryptography Incident Review Group, a set of outside cryptographers who saw the work starting November 16, said on November 30 that the attack falls far short of compromising the NIST standards. They called the scale galactic. It also needs a large quantum computer, which is a different and much more expensive machine than the one the papers were written on.

They added the sentence that keeps the story alive: it is reasonable to expect the attack to be improved, and the open question is whether those improvements ever reach the key sizes people actually use. Scott Aaronson called it a major development in cryptanalysis, and not an imminent danger to current encryption.

Anthropic also said the results lower their long-term confidence in structured lattices, the efficient kind NIST picked. The sturdier-looking alternatives need bigger keys, which is why the practical people hesitated. If lattices ever did fail, there is no obvious next drawer to open. That is why the sober advice is to keep more than one kind of math in the plan, and to build systems that can swap a scheme without a rewrite.

## What I am not going to pretend

Later in the week the NSA told owners of national security systems to speed up the move to post-quantum cryptography, and a long list of companies, Amazon through Oracle, said the same in public. Some of what frontier labs briefed to the government has not been published. I have seen guesses about what that briefing contains. A guess is not a finding. Until there is a paper, the honest sentence is that the public result does not break RSA-2048 and does not break the lattice standards at the sizes we use.

There is an older fact that was true before any of this, and is still the reason the calendar matters. Someone can record encrypted traffic today and wait. That is called harvest now, decrypt later. The recording is useless until a future machine can open it. The 2030 and 2035 dates are about finishing the move before that wait pays off. A rumor does not move those dates onto this Friday. A real, published break would. We do not have one.

## Monday, if you own a service

The useful move is not a heroic patch. A rushed change to cryptographic settings is how you take down clients who were fine on Sunday. Turning certificate checks off because the internet feels scary is the actual bug:

```python
requests.get(url, verify=False)
```

Leave verification on. If a handshake fails, fix the certificate, not the check.

The work that fits a rising engineer is an inventory of the service you already own. Four places cover most of a normal backend.

- The TLS certificate in front of the app, and the library that speaks HTTPS.
- Tokens you sign or accept, and the algorithm string. `RS256` and `ES256` are the ones to notice. `ES256` is elliptic curves, which sit on the same long-term clock as RSA.
- SSH keys on the boxes that deploy, and any webhook you sign.
- Fields you encrypt yourself, which should already be a library call and not a function you wrote from a blog.

Write that list down. It is the thing security teams mean by a cryptographic inventory, scoped to one service. Showing up with it is a real contribution. Waiting to become a cryptographer first is how the list stays blank.

When you add a new signature, put the algorithm in one named place, with a comment a teammate can find during the next scare.

```python
SIGNING_ALGORITHM = "RS256"

def issue_token(user_id, private_key):
    return jwt.encode(
        {"sub": user_id},
        private_key,
        algorithm=SIGNING_ALGORITHM,
    )
```

That constant will not survive a migration unchanged. It will survive a search. Forty copies of the string `"RS256"` hidden in handlers will not.

Keep the TLS library and the JWT library on their updates. If a practical attack ever lands, it will arrive as a release note, and the engineer who can bump a dependency and roll a service will matter more than the one who re-derived the math.

If a teammate asks whether to panic, this is the whole answer. The locks on today's internet were not picked this week. The rumor was about RSA. The papers were about the lock people are moving to, and even that lock held at the sizes we use. The job, if you ship software, is to know which lock you installed and to leave yourself a way to change it.

The Fortune account of the rumor and the papers is [here](https://fortune.com/2026/12/01/elon-musk-rsa-encryption-rumor-anthropic-claude-post-quantum-lattice-cryptography/). RSA Security's own note is [here](https://www.rsa.com/resources/blog/products-and-solutions/rsa-security-lattice-cryptography-and-rsa-2048/).
