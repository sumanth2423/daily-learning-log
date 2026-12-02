---
title: The OWASP Top 10, each with the bug and the fix
date: 2026-12-02
tag: security
summary: The 2025 list, with a few lines of code for the mistake and the fix you can give in an interview.
---

An interviewer who says "walk me through the OWASP Top 10" wants three things for each item: what it is, an example, and what you would change. This is the 2025 list, which is the current one.

Three changes from 2021 are worth saying first. Server-side request forgery now sits inside Broken Access Control. "Vulnerable and outdated components" grew into Software Supply Chain Failures. Mishandling of Exceptional Conditions is new.

The order, as a sentence: **Anyone missing a supply of crypto injects insecure auth into logs, eventually.**

- Anyone: Broken Access Control
- Missing: Security Misconfiguration
- Supply: Software Supply Chain Failures
- Crypto: Cryptographic Failures
- Injects: Injection
- Insecure: Insecure Design
- Auth: Authentication Failures
- Into: Software or Data Integrity Failures
- Logs: Security Logging and Alerting Failures
- Eventually: Mishandling of Exceptional Conditions

## A01 Broken Access Control

The caller is logged in, and the app still lets them open someone else's object. Authentication asked who they are. Authorization, the missing check, asks what they may touch. This is still number one. SSRF lives here now: the server fetches a URL the user picked, and reaches a host they should never reach.

### The bug

```python
@app.get("/invoices/{invoice_id}")
def get_invoice(invoice_id: int, user=Depends(current_user)):
    return db.get(Invoice, invoice_id)
```

Change `42` to `43` in the URL and you have another customer's invoice. The same shape is `requests.get(request.args["url"])`: the caller chooses the host.

### The fix

```python
@app.get("/invoices/{invoice_id}")
def get_invoice(invoice_id: int, user=Depends(current_user)):
    invoice = db.get(Invoice, invoice_id)
    if invoice is None or invoice.owner_id != user.id:
        raise HTTPException(status_code=404)
    return invoice
```

Deny by default. Check the owner on every read and every write. For server-side fetches, allow only hosts you named, and refuse link-local and cloud metadata addresses.

Logged in is not the same as allowed.

## A02 Security Misconfiguration

The code can be careful and the running system is still wide open. A default password, debug mode, a public storage bucket, an admin port on the internet, a stack trace in the browser, or `Access-Control-Allow-Origin: *`.

### The bug

```yaml
services:
  api:
    environment:
      DEBUG: "true"
      ADMIN_PASSWORD: admin
```

### The fix

```yaml
services:
  api:
    environment:
      DEBUG: "false"
      # ADMIN_PASSWORD is injected from a secret store, not written here
```

Debug stays off in production. Secrets are generated, not copied from the example file. The admin interface is not on a public port. Review the environment the same way you review a pull request.

The unsafe default is the vulnerability.

## A03 Software Supply Chain Failures

You did not write the bug. You shipped it. A dependency, a base image, a build plugin, or a CI action can be outdated, typo-squatted, or changed after you trusted the name. The 2021 category was outdated components. The 2025 category is the whole path code takes to reach production.

### The bug

```yaml
- uses: some-action/checkout@main
```

`@main` moves. The next push to that branch runs inside your pipeline.

### The fix

```yaml
- uses: actions/checkout@<full-commit-sha> # v4.2.2
```

Commit a lockfile. Pin actions and images to a digest or a commit. Review a new package before it lands. Delete dependencies you no longer import. When a maintainer is compromised, treat it as an incident, not a routine bump.

You shipped their code, so you own their bug.

## A04 Cryptographic Failures

Sensitive data is protected badly, or not at all. Passwords stored with a fast hash, traffic sent over plain HTTP, keys committed next to the code, or a cipher someone on the team invented.

### The bug

```python
def store_password(password: str) -> str:
    return hashlib.md5(password.encode()).hexdigest()
```

MD5 is fast. Fast is what you want when you are guessing a million passwords.

### The fix

```python
from argon2 import PasswordHasher

ph = PasswordHasher()

def store_password(password: str) -> str:
    return ph.hash(password)
```

Use TLS. Use argon2 or bcrypt, with a salt, from a library you did not write. Keep keys in a secret store. A fast hash is for lookup tables, not for passwords.

Encryption you invented is a puzzle, not a control.

## A05 Injection

Untrusted input becomes part of a command. SQL is the interview classic. The same shape is cross-site scripting (input becomes HTML), a shell command built from a string, and a file path built from a string.

### The bug

```python
def find_user(email: str):
    query = f"SELECT * FROM users WHERE email = '{email}'"
    return db.execute(query)
```

The quotes are the query. The caller is writing SQL, not filling in a value.

### The fix

```python
def find_user(email: str):
    return db.execute(
        "SELECT * FROM users WHERE email = ?",
        (email,),
    )
```

Parameters for queries. An encoder for HTML, so a name is text and not markup. Do not pass user input to a shell. Validate on the server even when the form already did.

Data stays data. It never becomes the program.

## A06 Insecure Design

The code matches the spec, and the spec is unsafe. A checkout that trusts the price from the browser. A password reset with no limit. A "forgot password" flow that emails the current password. A library will not patch this. The design has to change.

### The bug

```python
@app.post("/checkout")
def checkout(body: Checkout):
    charge(body.user_id, body.price_cents)
```

The browser chose the price. The server believed it.

### The fix

```python
@app.post("/checkout")
def checkout(body: Checkout, user=Depends(current_user)):
    product = db.get(Product, body.product_id)
    charge(user.id, product.price_cents)
```

Before writing the handler, ask what happens if it is called a thousand times, with someone else's id, or with a price of zero. That conversation is the prevention.

A perfect implementation of a bad idea is still a bad idea.

## A07 Authentication Failures

The app is not sure who is calling, or a guess is allowed to succeed. Weak passwords, unlimited attempts, a session id in the URL, a cookie missing `HttpOnly` and `Secure`, or a password compared as plain text.

### The bug

```python
if user.password == supplied_password:
    session["user_id"] = user.id
```

The password is stored. The cookie flags are whatever the default happened to be.

### The fix

```python
if ph.verify(user.password_hash, supplied_password):
    response.set_cookie(
        "session",
        new_session_id(),
        httponly=True,
        secure=True,
        samesite="lax",
    )
```

Use the framework's login. Add a second factor for anything valuable. Limit attempts. Issue a new session id after login. Store a hash of the password, never the password.

If you wrote the login yourself, you missed a cookie flag.

## A08 Software or Data Integrity Failures

Something the app trusts can be swapped on the way in. An unsigned update. A build artifact nobody verified. An object graph deserialized from bytes the user uploaded.

### The bug

```python
import pickle

def load_profile(blob: bytes):
    return pickle.loads(blob)
```

Unpickling runs code while it rebuilds the object. The caller chose the bytes.

### The fix

```python
import json

def load_profile(blob: bytes):
    data = json.loads(blob)
    return Profile(name=str(data["name"]))
```

Accept a data format, not a live object. Sign updates and artifacts, and check the signature before they run. Protect the pipeline the same way you protect production.

If it deserializes into a live object, it can be a program.

## A09 Security Logging and Alerting Failures

The important event happened, and nobody can see it. Login failures are discarded. The log line has no user and no address. The alert goes to an inbox nobody reads. Or the log itself is the leak, because it contains the password or the card number.

### The bug

```python
try:
    login(email, password)
except AuthError:
    pass
```

The failure is gone. There is nothing to count and nothing to alert on.

### The fix

```python
try:
    login(email, password)
except AuthError:
    log.warning("login_failed", extra={"email": email, "ip": client_ip})
    raise
```

Log authentication, denied access, and permission changes. Alert when failures spike. Leave secrets and full payment numbers out of the message. A log you never look at is not a control.

If it is not logged, it did not happen, including the attack.

## A10 Mishandling of Exceptional Conditions

New in 2025. Something unusual happens and the program does the unsafe thing. A stack trace reaches the user. A half-finished transfer is left in place. A missing permission is treated as permission. Failing open means an error was treated as a yes.

### The bug

```python
def is_allowed(user, doc) -> bool:
    try:
        return authz.check(user, doc)
    except AuthzServiceDown:
        return True
```

The service that says no is down, so the code says yes.

### The fix

```python
def is_allowed(user, doc) -> bool:
    try:
        return authz.check(user, doc)
    except AuthzServiceDown:
        log.error("authz_unavailable", extra={"user_id": user.id})
        return False
```

Fail closed. Roll back a transaction that stopped halfway. Show a generic error, and keep the detail in the log. Handle the error where it happens, and keep one global handler for what you still miss.

An exception is not a yes.

## If the interview stops here

Say 2025. Recite the sentence. For the item they pick, give the one-line definition, the small piece of code, and the fix. Then name the three changes since 2021: SSRF moved under access control, outdated components became the supply chain, and failing open is its own category.

The official list is the [OWASP Top 10:2025](https://owasp.org/Top10/2025/).
