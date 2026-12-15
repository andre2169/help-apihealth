from io import BytesIO

import dns.rdata
import dns.resolver
from email_validator import EmailUndeliverableError, validate_email
from PIL import Image
import pytest
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas


def test_pillow_png_in_memory_renders_through_reportlab_canvas():
    png = BytesIO()
    with Image.new("RGB", (8, 8), color=(27, 153, 82)) as source:
        source.save(png, format="PNG")
    png.seek(0)
    image = ImageReader(png)
    assert image.getSize() == (8, 8)
    assert len(image.getRGBData()) == 8 * 8 * 3
    output = BytesIO()
    document = canvas.Canvas(output, pagesize=(100, 100))
    document.drawImage(image, 10, 10, width=32, height=32)
    document.showPage()
    document.save()
    pdf = output.getvalue()
    assert pdf.startswith(b"%PDF-") and pdf.rstrip().endswith(b"%%EOF")
    assert b"/Subtype /Image" in pdf and len(pdf) > 800


@pytest.mark.parametrize("domain_exists", [True, False])
def test_email_validator_with_dnspython_records_and_offline_resolver(domain_exists):
    queries = []

    class OfflineResolver:
        def resolve(self, domain, record_type):
            queries.append((domain, record_type))
            assert (domain, record_type) == ("helphealth.com", "MX")
            if not domain_exists:
                raise dns.resolver.NXDOMAIN()
            return [dns.rdata.from_text("IN", "MX", "10 mail.helphealth.com.")]

    if domain_exists:
        result = validate_email(
            "person@helphealth.com", check_deliverability=True, dns_resolver=OfflineResolver(),
        )
        assert result.normalized == "person@helphealth.com"
        assert result.mx == [(10, "mail.helphealth.com")]
    else:
        with pytest.raises(EmailUndeliverableError):
            validate_email(
                "person@helphealth.com", check_deliverability=True, dns_resolver=OfflineResolver(),
            )
    assert queries == [("helphealth.com", "MX")]
