"""Genera i QR code per Zatarra.

Per ogni capitolo crea un PNG che punta a `<base_url>#capitolo-NN`,
così la pagina apre ed espande automaticamente la sezione corrispondente.
Crea inoltre un QR riassuntivo che punta all'indice completo.

Uso:
    pip install qrcode[pil]
    python generate_qr.py --base-url https://tuo-sito.example/zatarra/

Opzioni utili:
    --links links.json        percorso al file JSON (default: links.json)
    --out qr/                 cartella di output (default: qr)
    --box-size 12             dimensione moduli QR
    --border 2                bordo bianco intorno al QR
    --label                   stampa il numero del capitolo sotto al QR
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

import qrcode
from qrcode.constants import ERROR_CORRECT_M


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^\w\s-]", "", text).strip().lower()
    text = re.sub(r"[\s,_-]+", "-", text)
    return text or "luogo"


def chapter_anchor(index: int) -> str:
    return f"capitolo-{index:02d}"


def join_url(base: str, fragment: str) -> str:
    base = base.rstrip("/")
    if fragment.startswith("#"):
        return f"{base}{fragment}"
    return f"{base}/{fragment}"


def build_qr(data: str, box_size: int, border: int):
    qr = qrcode.QRCode(
        version=None,
        error_correction=ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(data)
    qr.make(fit=True)
    return qr.make_image(fill_color="black", back_color="white").convert("RGB")


def add_label(img, text: str):
    from PIL import Image, ImageDraw, ImageFont

    pad = 24
    label_h = 56
    new = Image.new("RGB", (img.width, img.height + label_h + pad), "white")
    new.paste(img, (0, 0))
    draw = ImageDraw.Draw(new)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Georgia.ttf", 28)
    except OSError:
        font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), text, font=font)
    w = bbox[2] - bbox[0]
    draw.text(((new.width - w) / 2, img.height + pad / 2), text, fill="black", font=font)
    return new


def main() -> int:
    parser = argparse.ArgumentParser(description="Genera QR code per i capitoli di Zatarra")
    parser.add_argument("--base-url", required=True, help="URL pubblico della pagina (es. https://example.com/zatarra/)")
    parser.add_argument("--links", default="links.json", help="Percorso al file JSON dei link")
    parser.add_argument("--out", default="qr", help="Cartella di output")
    parser.add_argument("--box-size", type=int, default=12, help="Dimensione modulo QR")
    parser.add_argument("--border", type=int, default=2, help="Bordo bianco intorno al QR (in moduli)")
    parser.add_argument("--label", action="store_true", help="Aggiungi etichetta testuale sotto al QR")
    args = parser.parse_args()

    links_path = Path(args.links)
    if not links_path.exists():
        print(f"Errore: file non trovato: {links_path}", file=sys.stderr)
        return 1

    with links_path.open(encoding="utf-8") as f:
        items = json.load(f)

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Base URL: {args.base_url}")
    print(f"Capitoli da generare: {len(items)}")
    print(f"Output: {out_dir.resolve()}\n")

    for i, item in enumerate(items, start=1):
        anchor = chapter_anchor(i)
        url = join_url(args.base_url, f"#{anchor}")
        slug = slugify(item.get("Location", ""))
        filename = f"{i:02d}_{slug}.png"
        img = build_qr(url, args.box_size, args.border)
        if args.label:
            img = add_label(img, f"Cap. {i:02d} — {item.get('Location', '')}")
        img.save(out_dir / filename)
        print(f"  [{i:02d}] {item.get('Location', '?'):<30} -> {filename}")

    summary_url = args.base_url.rstrip("/") + "/"
    summary = build_qr(summary_url, args.box_size, args.border)
    if args.label:
        summary = add_label(summary, "Indice completo — Zatarra")
    summary_path = out_dir / "00_indice_completo.png"
    summary.save(summary_path)
    print(f"\nIndice generale -> {summary_path.name} ({summary_url})")
    print(f"\nFatto. {len(items) + 1} QR code in {out_dir}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
