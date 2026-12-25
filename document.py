import io
from pathlib import Path

TEXT_EXTENSIONS = {".txt", ".md", ".csv", ".json", ".log", ".py", ".yaml", ".yml"}
MAX_DOC_CHARS = 12000
MAX_TOTAL_DOCS_CHARS = 24000


def extract_text(uploaded_file) -> str:
    """Extract plain text from a Streamlit UploadedFile."""
    name = getattr(uploaded_file, "name", "document")
    ext = Path(name).suffix.lower()
    raw_bytes = uploaded_file.getvalue()

    if ext in TEXT_EXTENSIONS:
        for encoding in ("utf-8", "utf-8-sig", "latin-1"):
            try:
                text = raw_bytes.decode(encoding)
                return _clean_text(text)
            except UnicodeDecodeError:
                continue
        raise ValueError(f"Could not decode text file '{name}'.")

    if ext == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise ImportError(
                "PDF support requires 'pypdf'. Install it with: pip install pypdf"
            ) from exc

        reader = PdfReader(io.BytesIO(raw_bytes))
        pages = [page.extract_text() or "" for page in reader.pages]
        return _clean_text("\n\n".join(pages))

    if ext == ".docx":
        try:
            import docx
        except ImportError as exc:
            raise ImportError(
                "DOCX support requires 'python-docx'. Install it with: pip install python-docx"
            ) from exc

        doc = docx.Document(io.BytesIO(raw_bytes))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return _clean_text("\n".join(paragraphs))

    raise ValueError(
        f"Unsupported file type '{ext or 'unknown'}' for '{name}'. "
        "Supported types: .txt, .md, .csv, .json, .pdf, .docx"
    )


def _clean_text(text: str) -> str:
    lines = [line.strip() for line in text.splitlines()]
    cleaned = "\n".join(line for line in lines if line)
    if len(cleaned) > MAX_DOC_CHARS:
        return cleaned[:MAX_DOC_CHARS] + "\n...[truncated]"
    return cleaned


def format_documents_context(documents: list[dict]) -> str:
    """Format a chat's uploaded documents into a prompt context block."""
    if not documents:
        return ""

    parts = []
    total_chars = 0
    for doc in documents:
        name = doc.get("name", "document")
        text = doc.get("text", "").strip()
        if not text:
            continue
        block = f"--- Document: {name} ---\n{text}"
        remaining = MAX_TOTAL_DOCS_CHARS - total_chars
        if remaining <= 0:
            break
        if len(block) > remaining:
            block = block[:remaining] + "\n...[truncated]"
        parts.append(block)
        total_chars += len(block)

    return "\n\n".join(parts)
