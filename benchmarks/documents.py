"""Time local conversions, including storage. No input text is printed."""

import argparse
import json
import platform
import tracemalloc
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from duh_contracts import ToolFailure
from duh_runtime.diagnostics import doctor
from duh_workflows import anything_to_markdown


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("--language", default="eng")
    parser.add_argument("--ocr-provider")
    args = parser.parse_args()
    payload = args.input.read_bytes()
    info = {
        **doctor(),
        "system": platform.platform(),
        "cpu": platform.machine(),
        "sample_type": args.input.suffix,
        "size_bytes": len(payload),
        "language": args.language,
        "ocr_provider": args.ocr_provider or "tesseract",
    }
    times = []
    with TemporaryDirectory() as directory:
        tracemalloc.start()
        for _ in range(4):
            start = perf_counter()
            try:
                result = anything_to_markdown(
                    payload,
                    Path(directory),
                    language=args.language,
                    ocr_provider=args.ocr_provider,
                )
            except ToolFailure as failure:
                print(json.dumps({**info, "error": failure.error.model_dump()}))
                raise SystemExit(1) from None
            times.append(round((perf_counter() - start) * 1000, 2))
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
    print(
        json.dumps(
            {
                **info,
                "first_ms": times[0],
                "warm_median_ms": median(times[1:]),
                "runs": len(times),
                "peak_python_bytes": peak,
                "pages": result.metrics["pages"],
                "ocr_pages": result.metrics["ocr_pages"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
