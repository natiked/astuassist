
import fitz


class PDFProcessingError(Exception):
    pass


def extract_pdf_pages(file_bytes):
    try:
        with fitz.open(stream=file_bytes, filetype="pdf") as pdf:

            if pdf.is_encrypted:
                raise PDFProcessingError(
                    "Password-protected PDFs are not supported."
                )

            if len(pdf) == 0:
                raise PDFProcessingError("The PDF contains no pages.")

            pages = []

            for page_number, page in enumerate(pdf, start=1):
                text = page.get_text("text").strip()

                if text:
                    pages.append({
                        "page_number": page_number,
                        "content": text
                    })

            if not pages:
                raise PDFProcessingError(
                    "No readable text found. This may be a scanned PDF."
                )

            return {
                "page_count": len(pdf),
                "pages": pages
            }

    except PDFProcessingError:
        raise

    except Exception as error:
        raise PDFProcessingError(
            "Could not read this PDF. It may be damaged or invalid."
        ) from error
