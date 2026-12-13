"""Pinned PP-OCRv5 files. Network access only via the explicit module command."""

import argparse
from hashlib import sha1, sha256
from pathlib import Path
from urllib.request import urlopen

# The upstream Git tree uses Git blob IDs for config and LFS SHA-256 for weights.
MODELS = {
    "PP-OCRv5_mobile_det": (
        "0d63e78e2b680928f6b1747d76a08db6e645efb7",
        {
            "inference.json": "6cd678f39460a27372f8fe570e4e12e7a383418f",
            "inference.yml": "579d10695d2dd6e85c5ecba02d151ae5c077aa49",
            "inference.pdiparams": "afa1820cb16c1fd0dad589d0f8b389139061c1ef6d68019685fd07be997dda5b",
        },
    ),
    "PP-OCRv5_mobile_rec": (
        "682f20538d8c086cb2128e5cfac775e6c4904e85",
        {
            "inference.json": "90f76a83768033cbd2bc9aa4d10aaa08e7bf25f7",
            "inference.yml": "176f6d552a120e6fa0a812089fb36c1bb983ce28",
            "inference.pdiparams": "2460da90875937c94db97eba74ae3d9e5d4c4c57c42f1f41531c09a26bcc771a",
        },
    ),
}


def _verify(content: bytes, expected: str) -> None:
    if len(expected) == 64:
        actual = sha256(content).hexdigest()
    else:
        actual = sha1(
            f"blob {len(content)}\0".encode() + content, usedforsecurity=False
        ).hexdigest()
    if actual != expected:
        raise ValueError("Unexpected PP-OCRv5 file checksum.")


def verify_models(root: Path, *, download: bool = False) -> None:
    for name, (revision, files) in MODELS.items():
        for filename, digest in files.items():
            path = root / name / filename
            if download and not path.exists():
                url = f"https://huggingface.co/PaddlePaddle/{name}/resolve/{revision}/{filename}"
                with urlopen(url, timeout=120) as response:
                    content = response.read(32 * 1024 * 1024)
                _verify(content, digest)
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("xb") as file:
                    file.write(content)
            else:
                _verify(path.read_bytes(), digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Explicitly fetch or verify the pinned PP-OCRv5 mobile models."
    )
    parser.add_argument("directory", type=Path)
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    verify_models(args.directory, download=args.download)
    print("Verified PP-OCRv5 mobile detection and recognition models.")
