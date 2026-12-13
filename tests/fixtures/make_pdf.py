"""Generate tiny redistributable PDF samples with an optional raster page."""

from io import BytesIO
from pathlib import Path
from zlib import compress

from PIL import Image, ImageDraw, ImageFont


def scan() -> Image.Image:
    image = Image.new("L", (900, 240), "white")
    ImageDraw.Draw(image).text(
        (60, 65), "SCANNED ORANGE", font=ImageFont.load_default(size=70), fill="black"
    )
    return image


def pdf(*pages: str | None, encrypted: bool = False) -> bytes:
    # Each page owns a content stream. None draws only the bitmap.
    buf = BytesIO()
    buf.write(b"%PDF-1.4\n")
    offsets = []

    def obj(content: bytes) -> None:
        offsets.append(buf.tell())
        buf.write(f"{len(offsets)} 0 obj\n".encode() + content + b"\nendobj\n")

    def stream(content: bytes, props: bytes = b"") -> None:
        obj(
            b"<< "
            + props
            + f" /Length {len(content)} >>\nstream\n".encode()
            + content
            + b"\nendstream"
        )

    obj(b"<< /Type /Catalog /Pages 2 0 R >>")
    kids = " ".join(f"{5 + 2 * i} 0 R" for i in range(len(pages)))
    obj(f"<< /Type /Pages /Count {len(pages)} /Kids [{kids}] >>".encode())
    obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    stream(
        compress(scan().tobytes()),
        b"/Type /XObject /Subtype /Image /Width 900 /Height 240 /ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /FlateDecode",
    )
    for i, text in enumerate(pages):
        obj(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 450 120] /Resources << /Font << /F 3 0 R >> /XObject << /Im 4 0 R >> >> /Contents {6 + 2 * i} 0 R >>".encode()
        )
        stream(
            b"q 450 0 0 120 0 0 cm /Im Do Q"
            if text is None
            else f"BT /F 22 Tf 32 60 Td ({text}) Tj ET".encode()
        )
    extra = ""
    if encrypted:
        # A synthetic password challenge with no valid owner/user password.
        obj(
            b"<< /Filter /Standard /V 1 /R 2 /P -4 /O <"
            + b"00" * 32
            + b"> /U <"
            + b"00" * 32
            + b"> >>"
        )
        extra = f"/Encrypt {len(offsets)} 0 R /ID [<abcd><abcd>]"
    start = buf.tell()
    count = len(offsets) + 1
    buf.write(f"xref\n0 {count}\n0000000000 65535 f \n".encode())
    for offset in offsets:
        buf.write(f"{offset:010d} 00000 n \n".encode())
    buf.write(
        f"trailer\n<< /Size {count} /Root 1 0 R {extra} >>\nstartxref\n{start}\n%%EOF\n".encode()
    )
    return buf.getvalue()


if __name__ == "__main__":
    folder = Path("run-output/samples")
    folder.mkdir(parents=True, exist_ok=True)
    for name, payload in {
        "digital": pdf("First page", "Last page"),
        "mixed": pdf("First page", None, "Last page"),
        "scan": pdf(None),
        "damaged": b"%PDF-1.4\ninvalid",
        "encrypted": pdf("Private", encrypted=True),
    }.items():
        with (folder / f"{name}.pdf").open("xb") as file:
            file.write(payload)
    scan().save(folder / "scan.png")
