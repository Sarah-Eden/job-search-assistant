from pypdf import PdfReader
from typing import BinaryIO
import mammoth
from markdownify import markdownify


def extract_pdf(file: BinaryIO) -> str:
    reader = PdfReader(file)
    text_list = [page.extract_text() for page in reader.pages]
    return "\n".join(text_list)


def extract_docx(file: BinaryIO) -> str:
    result = mammoth.convert_to_html(file)
    html = result.value
    return markdownify(
        html, strip=["strong", "b", "em", "i", "a", "img"], heading_style="ATX"
    )
