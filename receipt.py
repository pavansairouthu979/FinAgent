from PIL import Image
from io import BytesIO
import fitz, subprocess, re
from decimal import Decimal
from fastapi import HTTPException


def ocr(img):
    out = BytesIO()
    img.convert("RGB").save(out, format="PNG")
    return subprocess.run(
        ["tesseract", "stdin", "stdout", "--psm", "6"],
        input=out.getvalue(),
        capture_output=True,
        timeout=12,
        check=True,
    ).stdout.decode()


def read(raw, mime, p):
    if len(raw) > 4 * 1024 * 1024:
        raise HTTPException(413, "Maximum upload is 4 MB")
    try:
        if raw.startswith(b"%PDF-") and mime == "application/pdf":
            with fitz.open(stream=raw, filetype="pdf") as doc:
                if not 1 <= len(doc) <= 3 or doc.needs_pass:
                    raise ValueError()
                texts = []
                for page in doc:
                    text = page.get_text()
                    if not text.strip():
                        if page.rect.width * page.rect.height > 2000000:
                            raise ValueError()
                        text = ocr(
                            Image.open(
                                BytesIO(
                                    page.get_pixmap(matrix=fitz.Matrix(2, 2)).tobytes()
                                )
                            )
                        )
                    texts.append(text)
                text = "\n".join(texts)
        else:
            img = Image.open(BytesIO(raw))
            if {"JPEG": "image/jpeg", "PNG": "image/png"}.get(
                img.format
            ) != mime or img.width * img.height > 10000000:
                raise ValueError()
            text = ocr(img)
    except Exception:
        raise HTTPException(422, "Use a readable PNG, JPEG or PDF up to three pages")
    values = {}
    expected = {
        "transaction": p.id,
        "amount": p.amount,
        "merchant": p.merchant,
        "date": p.date[:10],
        "status": p.status,
    }
    for k, v in expected.items():
        found = re.findall(
            r"(?im)^\s*" + k + r"(?: id)?\s*[:#-]\s*([^\n]{1,80})$", text[:20000]
        )
        if not found:
            values[k] = "Missing"
            continue
        item = found[0].strip().lower()
        if k == "amount":
            try:
                item = (
                    Decimal(re.sub(r"^(?:inr|rs\.?|₹)\s*", "", item).replace(",", ""))
                    * 100
                )
            except Exception:
                item = None
        values[k] = (
            "Match"
            if len(found) == 1 and item == (v if k == "amount" else v.lower())
            else "Conflict"
        )
    return values
