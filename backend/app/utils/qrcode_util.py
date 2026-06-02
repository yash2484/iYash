"""QR-code PNG generation (pure util — no DB or business logic)."""
import io

import qrcode


def build_qr_png(url: str) -> bytes:
    """Return PNG bytes encoding `url` as a QR code."""
    img = qrcode.make(url)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
