import subprocess
from dataclasses import dataclass

from duh_contracts import ProviderStatus, ToolFailure
from duh_contracts.documents import Region


@dataclass(frozen=True)
class TesseractProvider:
    id: str = "tesseract"
    psm: int = 6

    def check(self) -> ProviderStatus:
        try:
            version = _query("--version")[0]
            languages = _query("--list-langs")[1:]
        except (OSError, subprocess.SubprocessError, IndexError):
            return ProviderStatus(
                available=False,
                reason="Install Tesseract on PATH and its language data.",
            )
        return ProviderStatus(
            available=bool(languages),
            version=version,
            languages=languages,
            reason=None if languages else "Install Tesseract language data.",
        )

    def recognize(self, png: bytes, language: str) -> list[Region]:
        return _regions(_recognize(png, language, self.psm))


def _query(option: str) -> list[str]:
    proc = subprocess.run(
        ["tesseract", option], capture_output=True, timeout=10, check=True
    )
    return proc.stdout.decode(errors="replace").splitlines()


def _recognize(png: bytes, language: str, psm: int) -> bytes:
    try:
        proc = subprocess.run(
            ["tesseract", "stdin", "stdout", "-l", language, "--psm", str(psm), "tsv"],
            input=png,
            capture_output=True,
            timeout=60,
            check=False,
        )
    except OSError:
        raise ToolFailure(
            "PROVIDER_UNAVAILABLE", "Install Tesseract on PATH and its language data."
        ) from None
    except subprocess.TimeoutExpired:
        raise ToolFailure("TIMEOUT", "OCR exceeded 60 seconds.") from None
    if (
        b"Failed loading language" in proc.stderr
        or b"Error opening data file" in proc.stderr
    ):
        raise ToolFailure(
            "PROVIDER_UNAVAILABLE", "Install the requested Tesseract language data."
        )
    if proc.returncode:
        raise ToolFailure("OCR_FAILED", "Tesseract failed to process the image.")
    return proc.stdout


def _regions(tsv: bytes) -> list[Region]:
    lines = tsv.decode().splitlines()
    if not lines or not lines[0].startswith("level\tpage_num"):
        raise ValueError("Missing TSV header")
    regions = []
    previous = None
    number = 0
    for row in lines[1:]:
        fields = row.split("\t", 11)
        if fields[0] != "5" or not fields[11].strip():
            continue
        if previous != fields[1:5]:
            previous = fields[1:5]
            number += 1
        x, y, w, h = map(int, fields[6:10])
        confidence = float(fields[10])
        regions.append(
            Region(
                text=fields[11].strip(),
                line=number,
                bbox=(x, y, x + w, y + h),
                confidence=None if confidence < 0 else confidence / 100,
            )
        )
    return regions
