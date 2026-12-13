# Phase 1 local PDF and OCR providers

Keep the base installation independent of native PDF and imaging libraries. The optional `pdf` extra installs [pypdfium2](https://pypi.org/project/pypdfium2/) and [Pillow](https://pypi.org/project/Pillow/). The lock used on Windows with Python 3.12.16 resolved versions 5.15.2 and 13.0.0. Both imported and ran against synthetic samples.

PDFium provides both text extraction and rasterization, avoiding a second renderer dependency. Serialize PDFium operations in process. Pillow encodes PNGs and decodes PNG/JPEG inputs. The pypdfium2 wheel identifies BSD-3-Clause, Apache-2.0 and bundled dependency licenses. Pillow declares MIT-CMU. Review and retain the complete bundled notices before binary redistribution.

Use the external [Tesseract CLI](https://github.com/tesseract-ocr/tesseract/blob/main/LICENSE) (Apache-2.0) with separately installed language data. TSV output preserves word locations and confidence. The local test used Tesseract 5.5.3.20260724 and [tessdata_fast 4.1.0 English](https://github.com/tesseract-ocr/tessdata_fast/tree/4.1.0). No executable or language data is distributed here.

The workflow selects OCR pages by non-whitespace character count. A threshold of one protects short digital pages. Headers, corrupted text layers and multi-column layouts remain limitations. The adapter uses single-block segmentation and joins words with spaces. Benchmark Python allocation figures exclude native PDFium and the external OCR process.
