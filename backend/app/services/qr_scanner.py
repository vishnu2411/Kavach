"""In-memory Screenshot QR Decoder (OpenCV QRCodeDetector + optional pyzbar) & UPI parser."""

from __future__ import annotations

from urllib.parse import parse_qs, urlparse

import cv2
import numpy as np

from app.schemas.pipeline import DecodedQR

try:
    from pyzbar.pyzbar import decode as _pyzbar_decode  # type: ignore[import-not-found]
except Exception:
    _pyzbar_decode = None


def parse_qr_payload(raw_payload: str) -> DecodedQR:
    """Parse a decoded QR string, extracting `upi://pay` fields (`pa`, `pn`, `am`, `cu`, `tn`)."""
    cleaned = raw_payload.strip()[:1000]
    if cleaned.lower().startswith("upi://pay"):
        parsed = urlparse(cleaned)
        qs = parse_qs(parsed.query)
        return DecodedQR(
            raw_payload=cleaned,
            is_upi_pay=True,
            payee_vpa=(qs.get("pa", [""])[0] or "").strip()[:128],
            payee_name=(qs.get("pn", [""])[0] or "").strip()[:140],
            amount=(qs.get("am", [""])[0] or "").strip()[:32],
            currency=(qs.get("cu", ["INR"])[0] or "INR").strip()[:12],
            note=(qs.get("tn", [""])[0] or "").strip()[:200],
        )
    return DecodedQR(raw_payload=cleaned, is_upi_pay=False)


def _decode_opencv_variants(img: np.ndarray) -> list[str]:
    detector = cv2.QRCodeDetector()
    found: list[str] = []

    def _try(mat: np.ndarray) -> None:
        try:
            ok, decoded_info, _, _ = detector.detectAndDecodeMulti(mat)
            if ok and decoded_info:
                for item in decoded_info:
                    if item and item.strip() and item.strip() not in found:
                        found.append(item.strip())
                return
        except Exception:
            pass
        try:
            val, _, _ = detector.detectAndDecode(mat)
            if val and val.strip() and val.strip() not in found:
                found.append(val.strip())
        except Exception:
            pass

    # 1. Original image + grayscale
    _try(img)
    if found:
        return found

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    _try(gray)
    if found:
        return found

    # 2. Upscale small / low-res WhatsApp crops
    h, w = gray.shape[:2]
    if min(h, w) < 400:
        scaled = cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
        _try(scaled)
        if found:
            return found

    # 3. Rotated variants (90, 180, 270 deg) for tilted/rotated screenshots
    for rot_code in (cv2.ROTATE_90_CLOCKWISE, cv2.ROTATE_180, cv2.ROTATE_90_COUNTERCLOCKWISE):
        _try(cv2.rotate(gray, rot_code))
        if found:
            return found

    # 4. Adaptive threshold fallback for compressed screenshots
    thresh = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 5
    )
    _try(thresh)
    return found


def scan_bytes(image_bytes: bytes) -> list[DecodedQR]:
    """Decode all QR codes from raw image bytes strictly in memory (zero disk writes)."""
    if not image_bytes:
        return []

    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return []

    raw_payloads = _decode_opencv_variants(img)

    # Optional pyzbar fallback when libzbar is available
    if not raw_payloads and _pyzbar_decode is not None:
        try:
            for obj in _pyzbar_decode(img):
                text = obj.data.decode("utf-8", errors="ignore").strip()
                if text and text not in raw_payloads:
                    raw_payloads.append(text)
        except Exception:
            pass

    return [parse_qr_payload(p) for p in raw_payloads[:5]]
