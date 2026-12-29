"""3 focused offline unit tests for Multimodal Phase A: QR decoding & RULE_QR_PAYMENT_TRAP (0 API credits)."""

import io
import qrcode

from app.services.check_rules import run_check_rules
from app.services.qr_scanner import scan_bytes
from app.services.read_service import run_read_step


def _make_qr_png(payload: str, rotate_deg: int = 0) -> bytes:
    qr = qrcode.QRCode(box_size=8, border=4)
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    if rotate_deg:
        img = img.rotate(rotate_deg, expand=True, fillcolor="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


async def test_olx_upi_pay_qr_triggers_deterministic_scam():
    png = _make_qr_png("upi://pay?pa=scammer@okicici&pn=ArmyBuyer&am=15000&cu=INR&tn=OLXPayment")
    read_res, used_llm = await run_read_step(
        text="मैं QR कोड भेज रहा हूँ, स्कैन करके OLX पेमेंट ले लीजिए।",
        file_bytes=png,
        mime_type="image/png",
        modality="image",
    )
    assert used_llm is False
    assert read_res.contains_qr_code is True
    assert len(read_res.decoded_qrs) == 1
    assert read_res.decoded_qrs[0].payee_vpa == "scammer@okicici"
    assert read_res.decoded_qrs[0].amount == "15000"
    assert "scammer@okicici" in read_res.upi_ids

    check_res = run_check_rules(read_res)
    assert check_res.minimum_verdict_floor == "SCAM"
    flag = next(f for f in check_res.flags if f.code == "RULE_QR_PAYMENT_TRAP")
    assert "sends money; it never receives money" in flag.detail
    assert "scammer@okicici" in flag.detail
    assert "15000" in flag.detail


def test_rotated_qr_screenshot_decodes_in_memory():
    png = _make_qr_png("upi://pay?pa=refundtrap@ybl&am=4999", rotate_deg=90)
    decoded = scan_bytes(png)
    assert len(decoded) == 1
    assert decoded[0].is_upi_pay is True
    assert decoded[0].payee_vpa == "refundtrap@ybl"
    assert decoded[0].amount == "4999"


async def test_non_upi_qr_apk_url_scanned_by_step2_rules():
    png = _make_qr_png("hxxps://quickcash-loan[.]in/app[.]apk")
    read_res, _ = await run_read_step(
        text="Scan QR for instant zero CIBIL loan",
        file_bytes=png,
        mime_type="image/png",
        modality="image",
    )
    check_res = run_check_rules(read_res)
    assert check_res.minimum_verdict_floor == "SCAM"
    assert any(f.code == "APK_DOWNLOAD_PAYLOAD" for f in check_res.flags)
