#!/usr/bin/env python3
"""Draw the ten RSA cards. All words are set here, not by an image model."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
FONT = Path("/System/Library/Fonts/Supplemental")

W, H = 1080, 1350
BG = (243, 239, 230)
PAPER = (251, 250, 246)
INK = (34, 28, 22)
MUTED = (107, 98, 88)
ACCENT = (141, 59, 42)
RULE = (221, 212, 198)
RISK_BG = (246, 236, 228)

SERIF = ImageFont.truetype(str(FONT / "Georgia Bold.ttf"), 58)
SERIF_SM = ImageFont.truetype(str(FONT / "Georgia Bold.ttf"), 36)
SANS = ImageFont.truetype(str(FONT / "Arial.ttf"), 30)
SANS_SM = ImageFont.truetype(str(FONT / "Arial.ttf"), 24)
SANS_XS = ImageFont.truetype(str(FONT / "Arial.ttf"), 20)
KICKER = ImageFont.truetype(str(FONT / "Arial.ttf"), 22)
MONO = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 22)


def wrap(draw, text, font, width):
    lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split()
        if not words:
            lines.append("")
            continue
        current = words[0]
        for word in words[1:]:
            trial = f"{current} {word}"
            if draw.textlength(trial, font=font) <= width:
                current = trial
            else:
                lines.append(current)
                current = word
        lines.append(current)
    return lines


def text(draw, xy, string, font, fill=INK, anchor="lt"):
    draw.text(xy, string, font=font, fill=fill, anchor=anchor)


def center(draw, box, string, font, fill=INK):
    x1, y1, x2, y2 = box
    draw.text(((x1 + x2) / 2, (y1 + y2) / 2), string, font=font, fill=fill, anchor="mm")


def round_box(draw, box, fill=PAPER, outline=INK, width=3, radius=16):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def arrow(draw, start, end):
    draw.line([start, end], fill=ACCENT, width=4)
    x1, y1 = start
    x2, y2 = end
    if abs(x2 - x1) >= abs(y2 - y1):
        sign = 1 if x2 > x1 else -1
        tip = (x2, y2)
        draw.polygon(
            [tip, (x2 - 14 * sign, y2 - 8), (x2 - 14 * sign, y2 + 8)],
            fill=ACCENT,
        )
    else:
        sign = 1 if y2 > y1 else -1
        tip = (x2, y2)
        draw.polygon(
            [tip, (x2 - 8, y2 - 14 * sign), (x2 + 8, y2 - 14 * sign)],
            fill=ACCENT,
        )


def card_base(number, title):
    image = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(image)
    text(draw, (64, 48), f"{number}  /  10", KICKER, MUTED)
    text(draw, (W - 64, 48), "DAILY LEARNING LOG", KICKER, MUTED, anchor="rt")
    lines = wrap(draw, title, SERIF, W - 128)
    y = 100
    for line in lines:
        text(draw, (64, y), line, SERIF)
        y += 68
    return image, draw, y + 16


def risk_panel(draw, body):
    top = 1040
    round_box(draw, (48, top, W - 48, H - 48), fill=RISK_BG, outline=ACCENT, width=3, radius=18)
    text(draw, (76, top + 22), "IF THIS FAILS", KICKER, ACCENT)
    y = top + 62
    for line in wrap(draw, body, SANS, W - 160):
        text(draw, (76, y), line, SANS)
        y += 38


def save(image, name):
    path = OUT / name
    image.save(path, "PNG")
    print(path.name)


def card_01():
    image, draw, y = card_base("01", "You already use RSA")
    boxes = [
        (80, 430, 340, 620, "HEADER", "alg: RS256"),
        (390, 430, 690, 620, "PAYLOAD", '{"sub": "sam"}'),
        (740, 430, 1000, 620, "SIGNATURE", "256 bytes"),
    ]
    for box in boxes:
        round_box(draw, box[:4])
        center(draw, (box[0], box[1] + 16, box[2], box[1] + 70), box[4], SANS_SM, MUTED)
        center(draw, (box[0], box[1] + 70, box[2], box[3] - 10), box[5], SERIF_SM)
    text(draw, (540, 360), "A bearer token on your API", SANS, MUTED, anchor="mt")
    round_box(draw, (80, 680, 1000, 820), fill=PAPER, outline=ACCENT, width=3)
    center(draw, (80, 680, 1000, 820), "RS256  =  an RSA signature", SERIF_SM)
    draw.rectangle((64, 860, 1016, 1020), fill=BG)
    yy = 860
    for line in wrap(
        draw,
        "The identity provider stamps the token. Your API checks that stamp with the public key.",
        SANS,
        900,
    ):
        text(draw, (540, yy), line, SANS, anchor="mt")
        yy += 40
    risk_panel(
        draw,
        "Treat RS256 like a shared password and every API that can check a token can also mint one.",
    )
    save(image, "card-01-you-already-use-rsa.png")


def card_02():
    image, draw, _ = card_base("02", "Two keys, two desks")
    round_box(draw, (70, 340, 430, 700), outline=ACCENT, width=4)
    center(draw, (70, 380, 430, 460), "PRIVATE KEY", SERIF_SM, ACCENT)
    center(draw, (70, 480, 430, 560), "Identity provider", SANS)
    center(draw, (70, 560, 430, 640), "one copy", SANS_SM, MUTED)
    for i, name in enumerate(("orders API", "billing API", "mobile app")):
        top = 320 + i * 150
        round_box(draw, (520, top, 1000, top + 120))
        center(draw, (520, top, 1000, top + 70), name, SANS)
        center(draw, (520, top + 50, 1000, top + 110), "public key", SANS_SM, MUTED)
    risk_panel(
        draw,
        "If the private key leaves the identity provider, forged tokens pass every API that trusts it.",
    )
    save(image, "card-02-two-keys.png")


def card_03():
    image, draw, _ = card_base("03", "Hide a message, or prove it")
    round_box(draw, (64, 320, 508, 900))
    text(draw, (286, 350), "HIDE", SERIF_SM, anchor="mt")
    center(draw, (90, 430, 482, 520), "Public padlock", SANS)
    center(draw, (90, 530, 482, 640), "Anyone can close it.", SANS_SM)
    center(draw, (90, 650, 482, 760), "Only the private key opens it.", SANS_SM)
    center(draw, (90, 780, 482, 860), "Rare for a JSON body.", SANS_SM, MUTED)
    round_box(draw, (572, 320, 1016, 900), outline=ACCENT, width=4)
    text(draw, (794, 350), "PROVE", SERIF_SM, ACCENT, anchor="mt")
    center(draw, (598, 430, 990, 520), "Private-key stamp", SANS)
    center(draw, (598, 530, 990, 640), "The letter stays readable.", SANS_SM)
    center(draw, (598, 650, 990, 760), "The public key checks the stamp.", SANS_SM)
    center(draw, (598, 780, 990, 860), "This is the JWT.", SANS_SM, ACCENT)
    risk_panel(
        draw,
        "A JWT does not hide its claims. A password written into the payload is already public.",
    )
    save(image, "card-03-hide-or-prove.png")


def card_04():
    image, draw, _ = card_base("04", "A signature is not a pen")
    round_box(draw, (80, 340, 480, 700))
    center(draw, (80, 380, 480, 470), "WHO CREATES IT", SANS_XS, MUTED)
    center(draw, (80, 470, 480, 560), "Identity provider", SERIF_SM)
    center(draw, (80, 560, 480, 650), "when it issues the token", SANS_SM)
    arrow(draw, (500, 520), (580, 520))
    round_box(draw, (600, 340, 1000, 700), outline=ACCENT, width=4)
    center(draw, (600, 380, 1000, 470), "WHAT IT IS", SANS_XS, MUTED)
    center(draw, (600, 470, 1000, 570), "256 bytes", SERIF_SM, ACCENT)
    center(draw, (600, 570, 1000, 660), "then base64, on the token", SANS_SM)
    round_box(draw, (140, 760, 940, 960))
    center(draw, (140, 790, 940, 870), "YOUR API ONLY CHECKS", SERIF_SM)
    center(draw, (140, 870, 940, 940), "It cannot mint a new signature.", SANS)
    risk_panel(
        draw,
        "If the API skips that byte check, the claims are just a story anyone can edit.",
    )
    save(image, "card-04-signature-is-bytes.png")


def card_05():
    image, draw, _ = card_base("05", "How the check works")
    steps = ["Message", "SHA-256", "Digest", "Private key", "Signature"]
    x = 48
    for i, label in enumerate(steps):
        round_box(draw, (x, 340, x + 170, 460))
        center(draw, (x, 340, x + 170, 460), label, SANS_XS)
        if i < len(steps) - 1:
            arrow(draw, (x + 174, 400), (x + 206, 400))
        x += 206
    text(draw, (64, 500), "The API repeats the hash on the bytes that arrived.", SANS)
    round_box(draw, (64, 580, 500, 900))
    center(draw, (64, 610, 500, 690), "Same bytes", SERIF_SM)
    center(draw, (64, 700, 500, 790), "Public key says yes", SANS)
    center(draw, (64, 800, 500, 870), "Token stands", SANS_SM, MUTED)
    round_box(draw, (540, 580, 1016, 900), outline=ACCENT, width=4)
    center(draw, (540, 610, 1016, 690), "One character changed", SERIF_SM, ACCENT)
    center(draw, (540, 700, 1016, 790), "Public key says no", SANS)
    center(draw, (540, 800, 1016, 870), "401", SERIF_SM, ACCENT)
    risk_panel(
        draw,
        "Skip the check and the edited payload still looks like a real token.",
    )
    save(image, "card-05-how-the-check-works.png")


def card_06():
    image, draw, _ = card_base("06", "The payload is readable")
    round_box(draw, (70, 340, 480, 640))
    center(draw, (70, 370, 480, 440), "AS ISSUED", SANS_XS, MUTED)
    center(draw, (70, 450, 480, 540), '{"role": "reader"}', MONO)
    center(draw, (70, 540, 480, 610), "signature matches", SANS_SM)
    arrow(draw, (510, 490), (590, 490))
    round_box(draw, (610, 340, 1010, 640), outline=ACCENT, width=4)
    center(draw, (610, 370, 1010, 440), "EDITED IN FLIGHT", SANS_XS, ACCENT)
    center(draw, (610, 450, 1010, 540), '{"role": "admin"}', MONO, ACCENT)
    center(draw, (610, 540, 1010, 610), "old signature fails", SANS_SM)
    text(draw, (540, 720), "Anyone can read the middle.", SANS, anchor="mt")
    text(draw, (540, 770), "The signature does not conceal it.", SANS, anchor="mt")
    text(draw, (540, 860), "It only rejects an edit", SANS, anchor="mt")
    text(draw, (540, 904), "that was not signed again.", SANS, anchor="mt")
    risk_panel(
        draw,
        "Put a password in the payload and it is public. Accept an edited role and the caller is an admin.",
    )
    save(image, "card-06-payload-is-readable.png")


def card_07():
    image, draw, _ = card_base("07", "Signature first, then scope")
    gates = [
        ("signature", "this kid, these bytes"),
        ("issuer", "your identity provider"),
        ("audience", "this API, not another"),
        ("expiry", "still in the future"),
    ]
    y = 320
    for title, detail in gates:
        round_box(draw, (80, y, 1000, y + 110))
        text(draw, (110, y + 22), title, SERIF_SM)
        text(draw, (110, y + 68), detail, SANS_SM, MUTED)
        y += 130
    round_box(draw, (80, 860, 1000, 980), outline=ACCENT, width=4)
    text(draw, (110, 882), "then scope", SERIF_SM, ACCENT)
    text(draw, (110, 930), "a real signature can still be forbidden", SANS_SM)
    risk_panel(
        draw,
        "Skip audience and a token minted for billing-api is accepted by orders-api.",
    )
    save(image, "card-07-four-checks.png")


def card_08():
    image, draw, _ = card_base("08", "Before your handler runs")
    steps = [
        ("TLS", "the pipe"),
        ("Authenticate", "signature, iss, aud, exp"),
        ("Authorize", "scope"),
        ("Handler", "your code"),
    ]
    x = 48
    for i, (title, detail) in enumerate(steps):
        round_box(draw, (x, 400, x + 220, 640), outline=ACCENT if i == 1 else INK, width=4 if i == 1 else 3)
        center(draw, (x, 430, x + 220, 520), title, SANS_SM)
        # detail may be long
        dlines = wrap(ImageDraw.Draw(image), detail, SANS_XS, 190)
        dy = 540
        for line in dlines:
            text(draw, (x + 110, dy), line, SANS_XS, MUTED, anchor="mt")
            dy += 26
        if i < len(steps) - 1:
            arrow(draw, (x + 224, 520), (x + 252, 520))
        x += 258
    text(draw, (540, 760), "401  the token was not genuine", SANS, anchor="mt")
    text(draw, (540, 820), "403  the token was genuine,", SANS, anchor="mt")
    text(draw, (540, 864), "and this route is still not allowed", SANS, anchor="mt")
    risk_panel(
        draw,
        "A valid signature with the wrong scope still creates the order if authorize never runs.",
    )
    save(image, "card-08-request-path.png")


def card_09():
    image, draw, _ = card_base("09", "SSO, then a new audience")
    flow = ["You", "Identity provider", "Signed token", "Your API"]
    x = 40
    for i, label in enumerate(flow):
        round_box(draw, (x, 330, x + 230, 470))
        center(draw, (x, 330, x + 230, 470), label, SANS_XS)
        if i < len(flow) - 1:
            arrow(draw, (x + 234, 400), (x + 262, 400))
        x += 260
    text(draw, (64, 510), "The password is typed at the identity provider. Your API never sees it.", SANS_SM)
    round_box(draw, (64, 590, 1016, 980), outline=ACCENT, width=3)
    text(draw, (96, 620), "TOKEN EXCHANGE", KICKER, ACCENT)
    text(draw, (96, 670), "Your API holds a token for itself.", SANS)
    text(draw, (96, 720), "It asks the identity provider for a new one", SANS)
    text(draw, (96, 770), "whose audience is billing-api.", SANS)
    text(draw, (96, 840), "Same private key. New stamp. New audience.", SERIF_SM)
    risk_panel(
        draw,
        "Send the user's token to an API it was not minted for, or share one HS256 secret with every service.",
    )
    save(image, "card-09-sso-and-exchange.png")


def card_10():
    image, draw, _ = card_base("10", "The rumor, and the pipe")
    round_box(draw, (70, 330, 1010, 500), outline=ACCENT, width=4)
    center(draw, (70, 330, 1010, 500), "RSA-2048 was not broken", SERIF_SM, ACCENT)
    round_box(draw, (70, 540, 1010, 760))
    center(draw, (70, 560, 1010, 640), "The papers were about lattices,", SANS)
    center(draw, (70, 640, 1010, 720), "the next lock, not this one.", SANS)
    round_box(draw, (70, 800, 1010, 980), fill=RISK_BG, outline=ACCENT, width=3)
    center(draw, (70, 820, 1010, 900), "verify = False", MONO, ACCENT)
    center(draw, (70, 900, 1010, 970), "Do not ship this because of a headline.", SANS)
    risk_panel(
        draw,
        "Turning off TLS checks opens the pipe the token travels through. The signature cannot save a token that was stolen on the way.",
    )
    save(image, "card-10-the-rumor.png")


def main():
    card_01()
    card_02()
    card_03()
    card_04()
    card_05()
    card_06()
    card_07()
    card_08()
    card_09()
    card_10()


if __name__ == "__main__":
    main()
