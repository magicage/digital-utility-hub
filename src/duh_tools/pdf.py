from collections.abc import Iterator
from contextlib import closing, contextmanager
from io import BytesIO
from math import ceil
from threading import RLock
from time import perf_counter
from typing import Any

from duh_contracts import (
    Document,
    ExecutionContext,
    Paragraph,
    ToolFailure,
    ToolResult,
    ToolSpec,
)
from duh_contracts.documents import FileInput, PageImage, PageImages, RenderInput

from ._results import finish

# PDFium requires serialization even for different documents in one process.
_lock = RLock()


@contextmanager
def _open(content: bytes) -> Iterator[Any]:
    try:
        import pypdfium2 as pdf
    except (ImportError, OSError):
        raise ToolFailure("PROVIDER_UNAVAILABLE", "Install the pdf extra.") from None
    if b"%PDF-" not in content[:1024]:
        raise ToolFailure("INVALID_PDF", "Expected a PDF file.")
    try:
        with _lock, pdf.PdfDocument(content) as doc:
            if pdf.raw.FPDF_GetSecurityHandlerRevision(doc) >= 0:
                raise ToolFailure("ENCRYPTED_PDF", "Encrypted PDFs are unsupported.")
            if not len(doc):
                raise ToolFailure("INVALID_PDF", "PDF contains no pages.")
            if len(doc) > 500:
                raise ToolFailure("LIMIT_EXCEEDED", "PDF exceeds 500 pages.")
            yield doc
    except pdf.PdfiumError as exc:
        if exc.err_code in (pdf.raw.FPDF_ERR_PASSWORD, pdf.raw.FPDF_ERR_SECURITY):
            raise ToolFailure(
                "ENCRYPTED_PDF", "Encrypted PDFs are unsupported."
            ) from None
        raise ToolFailure("INVALID_PDF", "Cannot read this PDF.") from None


class ParsePDF:
    spec = ToolSpec(
        id="pdf.parse",
        version="0.1.0",
        description="Extract text by page without OCR.",
        input_schema="FileInput@1",
        output_schema="Document@1",
        providers=["pdfium"],
    )
    input_model = FileInput
    result_model = ToolResult[Document]

    def run(
        self, request: FileInput, context: ExecutionContext
    ) -> ToolResult[Document]:
        start = perf_counter()
        blocks = []
        warnings = ["Text extraction does not reconstruct complex layout."]
        with _open(context.store.read(request.source)) as doc:
            count = len(doc)
            for n in range(1, count + 1):
                with (
                    closing(doc[n - 1]) as page,
                    closing(page.get_textpage()) as textpage,
                ):
                    text = textpage.get_text_bounded().replace("\r\n", "\n").strip()
                if text:
                    blocks.append(
                        Paragraph(id=f"p{n}", page=n, kind="paragraph", text=text)
                    )
                else:
                    warnings.append(f"Page {n} has no extractable text.")
        data = Document(
            schema_version="1.0",
            source=request.source,
            blocks=blocks,
            metadata={"page_count": count},
            warnings=warnings,
        )
        return finish(self.spec, context, start, data, warnings=warnings)


class RenderPDF:
    spec = ToolSpec(
        id="pdf.render",
        version="0.1.0",
        description="Render selected PDF pages to PNG at 200 dpi.",
        input_schema="RenderInput@1",
        output_schema="PageImages@1",
        providers=["pdfium"],
    )
    input_model = RenderInput
    result_model = ToolResult[PageImages]

    def run(
        self, request: RenderInput, context: ExecutionContext
    ) -> ToolResult[PageImages]:
        start = perf_counter()
        images = []
        scale = 200 / 72
        try:
            import PIL.Image  # noqa: F401
        except ImportError:
            raise ToolFailure(
                "PROVIDER_UNAVAILABLE", "Install the pdf extra."
            ) from None
        with _open(context.store.read(request.source)) as doc:
            numbers = request.pages or list(range(1, len(doc) + 1))
            if len(set(numbers)) != len(numbers) or max(numbers) > len(doc):
                raise ToolFailure(
                    "INVALID_INPUT", "Choose distinct page numbers within the PDF."
                )
            for n in numbers:
                with closing(doc[n - 1]) as page:
                    w, h = page.get_size()
                    if not (
                        0 < w <= 10000
                        and 0 < h <= 10000
                        and ceil(w * scale) * ceil(h * scale) <= 25_000_000
                    ):
                        raise ToolFailure(
                            "LIMIT_EXCEEDED", "Unsupported PDF page size."
                        )
                    with closing(page.render(scale=scale, grayscale=True)) as bitmap:
                        png = BytesIO()
                        with bitmap.to_pil() as image:
                            image.save(png, format="PNG")
                ref = context.store.put(png.getvalue(), "image/png", f"page-{n}.png")
                images.append(PageImage(page=n, image=ref))
        return finish(
            self.spec,
            context,
            start,
            PageImages(pages=images),
            [p.image for p in images],
        )
