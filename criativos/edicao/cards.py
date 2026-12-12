"""Renderiza conversas (Direct do Instagram / WhatsApp) e cartões como PNG transparentes."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math

IF = "/usr/share/fonts/opentype/inter/"
def F(name, size): return ImageFont.truetype(IF + name, size)

def wrap(draw, text, font, maxw):
    out = []
    for para in text.split("\n"):
        line = ""
        for w in para.split():
            t = (line + " " + w).strip()
            if draw.textlength(t, font=font) <= maxw: line = t
            else:
                out.append(line); line = w
        out.append(line)
    return out

def shadowed(img, radius=28, off=10, alpha=110, pad=40):
    """coloca sombra suave atrás do cartão"""
    W, H = img.size
    base = Image.new("RGBA", (W + 2 * pad, H + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
    m = img.split()[3].point(lambda a: alpha if a > 0 else 0)
    sh.paste((0, 0, 0, 255), (pad, pad + off), m)
    sh = sh.filter(ImageFilter.GaussianBlur(radius))
    base = Image.alpha_composite(base, sh)
    base.alpha_composite(img, (pad, pad))
    return base

import random
def avatar(size, seed=0):
    """foto de perfil borrada (parece uma foto real desfocada)"""
    rnd = random.Random(seed)
    s = size * 3
    bgs = [(120, 140, 160), (190, 170, 140), (90, 110, 90), (200, 190, 185), (60, 70, 90), (170, 120, 110)]
    skins = [(232, 190, 160), (205, 160, 125), (160, 115, 85), (240, 205, 180)]
    hairs = [(60, 40, 30), (110, 80, 50), (200, 170, 110), (30, 25, 25)]
    im = Image.new("RGB", (s, s), rnd.choice(bgs))
    d = ImageDraw.Draw(im)
    hc, sc = rnd.choice(hairs), rnd.choice(skins)
    ox = rnd.uniform(-0.08, 0.08) * s
    d.ellipse((s*0.22+ox, s*0.12, s*0.78+ox, s*0.80), fill=hc)
    d.ellipse((s*0.33+ox, s*0.24, s*0.67+ox, s*0.68), fill=sc)
    d.ellipse((s*0.10+ox, s*0.72, s*0.90+ox, s*1.40), fill=rnd.choice(bgs[::-1]))
    im = im.filter(ImageFilter.GaussianBlur(s * 0.09)).resize((size, size), Image.LANCZOS).convert("RGBA")
    m = Image.new("L", (size, size), 0); ImageDraw.Draw(m).ellipse((0, 0, size - 1, size - 1), fill=255)
    im.putalpha(m)
    return im

def blurname(d, x, y, w, h, cor):
    d.rounded_rectangle((x, y, x + w, y + h), radius=h // 2, fill=cor)

def chat(tipo, msgs, path, hora="09:14", seed=0):
    rnd = random.Random(seed + 7)
    nw = rnd.randint(150, 260)
    W = 900
    insta = tipo == "insta"
    ft = F("Inter-Regular.otf", 40)
    fs = F("Inter-Medium.otf", 26)
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    maxw = 600
    bubbles = []
    for m in msgs:
        lines = wrap(tmp, m, ft, maxw)
        lw = max(tmp.textlength(l, font=ft) for l in lines)
        bubbles.append((lines, lw))
    head = 130
    body_h = 90 + sum(len(l) * 54 + 52 + (24 if not insta else 0) for l, _ in bubbles) + 30
    H = head + body_h
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    R = 44
    if insta:
        d.rounded_rectangle((0, 0, W - 1, H - 1), radius=R, fill=(0, 0, 0, 245))
        d.line((0, head, W, head), fill=(38, 38, 38), width=2)
        d.text((38, 36), "‹", font=F("Inter-Light.otf", 64), fill=(245, 245, 245))
        img.alpha_composite(avatar(72, seed), (100, 30))
        blurname(d, 192, 40, nw, 26, (70, 70, 70))
        blurname(d, 192, 80, 130, 18, (48, 48, 48))
        # ícones
        d.ellipse((W - 170, 46, W - 132, 84), outline=(245, 245, 245), width=4)
        d.rounded_rectangle((W - 100, 48, W - 62, 82), radius=8, outline=(245, 245, 245), width=4)
        y = head + 34
        t = f"Hoje {hora}"
        d.text(((W - tmp.textlength(t, font=fs)) / 2, y), t, font=fs, fill=(140, 140, 140))
        y += 56
        av = avatar(52, seed)
        for k, (lines, lw) in enumerate(bubbles):
            bh = len(lines) * 54 + 34
            x0 = 96
            d.rounded_rectangle((x0, y, x0 + lw + 56, y + bh), radius=40 if len(lines) == 1 else 34, fill=(38, 38, 38))
            for j, l in enumerate(lines):
                d.text((x0 + 28, y + 14 + j * 54), l, font=ft, fill=(250, 250, 250))
            if k == len(bubbles) - 1:
                img.alpha_composite(av, (30, int(y + bh - 52)))
            y += bh + 18
    else:
        d.rounded_rectangle((0, 0, W - 1, H - 1), radius=R, fill=(239, 234, 226, 255))
        hd = Image.new("RGBA", (W, head + R), (0, 0, 0, 0))
        ImageDraw.Draw(hd).rounded_rectangle((0, 0, W - 1, head + R), radius=R, fill=(0, 128, 105, 255))
        img.alpha_composite(hd.crop((0, 0, W, head)), (0, 0))
        d.text((32, 30), "‹", font=F("Inter-Light.otf", 64), fill=(255, 255, 255))
        img.alpha_composite(avatar(72, seed), (88, 29))
        blurname(d, 180, 40, nw, 26, (110, 190, 175))
        d.text((180, 76), "online", font=F("Inter-Regular.otf", 26), fill=(220, 240, 235))
        # padrão discreto do fundo
        for yy in range(head + 20, H - 20, 70):
            for xx in range(20 + (yy // 70 % 2) * 35, W - 20, 70):
                d.ellipse((xx, yy, xx + 6, yy + 6), fill=(226, 219, 208))
        y = head + 30
        t = "HOJE"
        tw = tmp.textlength(t, font=fs)
        d.rounded_rectangle(((W - tw) / 2 - 22, y - 6, (W + tw) / 2 + 22, y + 38), radius=12, fill=(255, 255, 255))
        d.text(((W - tw) / 2, y), t, font=fs, fill=(90, 100, 105))
        y += 66
        fh = F("Inter-Regular.otf", 24)
        for k, (lines, lw) in enumerate(bubbles):
            bh = len(lines) * 54 + 52
            x0 = 40
            bw = max(lw, tmp.textlength(lines[-1], font=ft) + 90) + 48
            d.rounded_rectangle((x0, y, x0 + bw, y + bh), radius=18, fill=(255, 255, 255))
            if k == 0:
                d.polygon([(x0 - 14, y), (x0 + 20, y), (x0 + 20, y + 22)], fill=(255, 255, 255))
            for j, l in enumerate(lines):
                d.text((x0 + 24, y + 14 + j * 54), l, font=ft, fill=(17, 27, 33))
            hh = f"{hora[:3]}{int(hora[3:]) + k:02d}"
            d.text((x0 + bw - 20 - tmp.textlength(hh, font=fh), y + bh - 36), hh, font=fh, fill=(102, 119, 129))
            y += bh + 16
    img = img.crop((0, 0, W, int(y + 26)))
    # recorta cantos de baixo arredondados de novo
    m = Image.new("L", img.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, img.size[0] - 1, img.size[1] - 1), radius=R, fill=255)
    a = img.split()[3]; img.putalpha(Image.composite(a, Image.new("L", img.size, 0), m))
    shadowed(img).save(path)

def card(tipo, texto, path, n=None):
    """tipo: x (exemplo errado), ok (exemplo certo), num (item numerado)"""
    W = 900
    ft = F("Inter-SemiBold.otf" if tipo == "num" else "Inter-Medium.otf", 44)
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    lines = wrap(tmp, texto, ft, W - 210)
    H = max(150, len(lines) * 60 + 70)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, W - 1, H - 1), radius=36, fill=(255, 255, 255, 250))
    cx, cy, r = 80, H / 2, 40
    if tipo == "x":
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(229, 72, 77))
        k = 15; d.line((cx - k, cy - k, cx + k, cy + k), fill="white", width=8); d.line((cx - k, cy + k, cx + k, cy - k), fill="white", width=8)
    elif tipo == "ok":
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(48, 164, 108))
        d.line((cx - 17, cy + 1, cx - 5, cy + 14, cx + 18, cy - 13), fill="white", width=8, joint="curve")
    else:
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(200, 162, 82))
        fn = F("Inter-Bold.otf", 46); s = str(n)
        d.text((cx - tmp.textlength(s, font=fn) / 2, cy - 28), s, font=fn, fill="white")
    y = (H - len(lines) * 60) / 2 + 2
    for j, l in enumerate(lines):
        d.text((150, y + j * 60), l, font=ft, fill=(20, 20, 20))
    shadowed(img).save(path)

if __name__ == "__main__":
    for k, m in enumerate(["Sirlei, eu sei o que falar, mas na reunião eu travo.", "Tenho vergonha de falar porque acho que falo errado."]):
        chat("insta", [m], f"teste/insta{k}.png", seed=k); chat("whats", [m], f"teste/whats{k}.png", seed=k + 5)
    raise SystemExit
    msgs = ["Sirlei, eu sei o que falar, mas na reunião eu travo.", "Tenho vergonha de falar porque acho que falo errado.", "Já fiz curso de oratória e continuo travando."]
    chat("insta", msgs, "teste/insta.png")
    chat("whats", msgs[:2], "teste/whats.png")
    card("x", "“Eu acho que… talvez vocês não concordem, mas eu queria dar uma sugestão.”", "teste/cx.png")
    card("num", "O pedido de desculpas desnecessário", "teste/cn.png", 1)
