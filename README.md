# Digital Utility Hub

Convert PDF, PNG, JPEG or structured Document JSON to UTF-8 Markdown locally. Digital PDFs use their text layer. Only pages with insufficient text require local OCR.

## PDF to Markdown

Install [uv](https://docs.astral.sh/uv/) and run from the project root. Replace `input.pdf` with your own file.

```sh
uv sync --locked --extra pdf
uv run --extra pdf duh doctor
uv run --extra pdf duh workflow anything-to-markdown --input input.pdf --output run-output
```

The first printed path is the Markdown file. The next is the merged Document JSON, followed by OCR JSON for each recognized page. The run directory also retains the input, rendered PNGs and a `result.json` manifest. Match artifacts by ID and extension. Keep the directory private. Failed runs can leave input and intermediate files behind.

For scans and images, choose local PaddleOCR below or install [Tesseract](https://tesseract-ocr.github.io/tessdoc/Installation.html) on PATH with the required [language data](https://github.com/tesseract-ocr/tessdata_fast). Tesseract defaults to English (`eng`). For simplified Chinese and English use `--language chi_sim+eng` with both languages installed. Recognition never downloads models or falls back to cloud OCR.

The default `--min-text-chars 1` sends pages with no non-whitespace characters to OCR. Raise it for scans with incidental page numbers. OCR replaces a selected page's text only when it finds words. A missing OCR provider stops conversion. Empty recognition produces a warning. A poor existing text layer can bypass OCR. Review the output for reading order, tables and word spacing. PDF text is emitted as paragraphs without heading inference.

Limits include 500 pages per PDF, 25 megapixels per rendered page or input image, 200 dpi grayscale rendering and a 60-second timeout per Tesseract call. PaddleOCR runs in process without a hard timeout. Encrypted PDFs are unsupported. Processing is in memory and local disk usage grows with rendered pages.

### PaddleOCR on CPU

The optional `paddle` extra includes PDF support. Run the download command once to fetch pinned, checksum-verified PP-OCRv5 mobile models. Set `DUH_PADDLE_MODELS` to use a different model directory and pass the same directory to the download command. See the [Mac mini M2 deployment guide](docs/MAC_MINI_M2.md) for native arm64 setup and offline verification.

```sh
uv sync --locked --extra paddle
uv run --extra paddle python -m duh_tools.paddle_models "$HOME/.cache/duh/paddle" --download
uv run --extra paddle duh doctor --json
uv run --extra paddle duh run image.ocr --provider paddleocr --language chi_sim+eng --input page.png --output run-output
uv run --extra paddle duh workflow anything-to-markdown --ocr-provider paddleocr --language chi_sim+eng --input input.pdf --output run-output
```

For real PaddleOCR tests, set `DUH_TEST_CJK_FONT` to a local Chinese font and run `uv run --extra paddle pytest -m paddle`. The real Tesseract suite uses a separate marker.

### Switch OCR providers

The default `tesseract` profile treats the page as a single text block (PSM 6). Choose `tesseract_auto` for automatic layout analysis (PSM 3). Both use the same local Tesseract installation. Selection applies to one run. A missing provider or language returns `PROVIDER_UNAVAILABLE` without fallback. A digital page with sufficient text skips recognition.

```sh
uv run --extra pdf duh tools describe image.ocr --json
uv run --extra pdf duh doctor --json
uv run --extra pdf duh run image.ocr --input page.png --output run-output --provider tesseract_auto
uv run --extra pdf duh workflow anything-to-markdown --input input.pdf --output run-output --ocr-provider tesseract_auto
uv run --extra pdf python benchmarks/documents.py input.pdf --ocr-provider tesseract_auto
```

Check `provenance.provider` and `provider_version` in the standalone result or the merged Document's `metadata.steps` for each OCR call. See [adding a local OCR provider](docs/OCR_PROVIDERS.md) for Python experiments and CLI registration.

### Try the synthetic samples

Generate once in a fresh `run-output/samples` directory. The last three commands use Tesseract by default.

```sh
uv run --extra pdf python tests/fixtures/make_pdf.py
uv run --extra pdf duh workflow anything-to-markdown --input run-output/samples/digital.pdf --output run-output
uv run --extra pdf duh run pdf.parse --input run-output/samples/digital.pdf --output run-output
uv run --extra pdf duh run pdf.render --input run-output/samples/mixed.pdf --pages 2 --output run-output
uv run --extra pdf duh run image.ocr --input run-output/samples/scan.png --output run-output
uv run --extra pdf duh workflow anything-to-markdown --input run-output/samples/mixed.pdf --output run-output
uv run --extra pdf python benchmarks/documents.py run-output/samples/mixed.pdf
```

To run the adapter independently, pass a workflow's OCR JSON file to `uv run --extra pdf duh run ocr.to_document --input ocr.json --output run-output`. For standalone `image.ocr --json`, use the result's `data` object as adapter input.

For Python, start `uv run --extra pdf python` and use the same workflow.

```python
from pathlib import Path
from duh_workflows import anything_to_markdown
from duh_runtime import LocalArtifactStore

out = Path("run-output")
result = anything_to_markdown(Path("input.pdf").read_bytes(), out)
print(LocalArtifactStore(out / result.provenance.run_id).resolve(result.data))
```

## Document JSON quick start

Install [uv](https://docs.astral.sh/uv/) (tested with 0.13.15) and run these commands from the repository root. The initial sync may download Python 3.12 and packages.

```sh
uv sync --locked
uv run duh tools list
uv run duh tools describe document.render_markdown --json
uv run duh run document.render_markdown --input tests/fixtures/document.json --output run-output
```

The last command prints the Markdown path. Compare it with [the expected output](tests/fixtures/document.md). Each run creates `run-output/<run_id>/` containing the original `input.json`, `<artifact_id>.md` and `result.json` with the checksum, size, warnings, provenance and timing. Keep the directory private and remove it when finished.

Append `--json` for machine-readable results and tool errors. Exit codes are 0 for success, 1 for input, tool or storage errors and 2 for command syntax errors.

## Python

Start `uv run python` and enter the following.

```python
from pathlib import Path
from duh_runtime import LocalArtifactStore, execute

output = Path("run-output")
payload = Path("tests/fixtures/document.json").read_bytes()
result = execute("document.render_markdown", payload, output)
store = LocalArtifactStore(output / result.provenance.run_id)
print(store.resolve(result.data).read_text(encoding="utf-8"))
```

See [the direct renderer test](tests/unit/test_render.py) for standalone use with an injected execution context.

## Scope and checks

[Document 1.0](tests/fixtures/document.json) accepts headings (levels 1–6, default 1) and paragraphs. Text passes through verbatim, including Markdown and HTML. Use a safe viewer for untrusted content. Documents are processed in memory.

```sh
uv run ruff check
uv run ruff format --check
uv run pytest
uv run --locked --extra pdf pytest
# Optional real OCR check with Tesseract and eng installed
uv run --locked --extra pdf pytest -m provider
```

See [the layout decision](docs/decisions/0001-local-layout.md), [development rules](AGENTS.md) and [roadmap](PROJECT.md). Licensed under [MIT](LICENSE).
