from pathlib import Path
from bs4 import BeautifulSoup
import pdfplumber
from docx import Document
from docx.enum.text import WD_BREAK

ANNOTATED_DIR = Path(__file__).parent.parent / "data"
ANNOTATED_DIR.mkdir(exist_ok=True, parents=True)

def annotate_file(file_path: str):
    ext = Path(file_path).suffix.lower()
    
    if ext in {".txt", ".md"}:
        return annotate_text_file(file_path)
    elif ext == ".html":
        return annotate_html_file(file_path)
    elif ext == ".pdf":
        return annotate_pdf_file(file_path)
    elif ext == ".docx":
        return annotate_docx_file(file_path)
    else:
        raise ValueError(f"Unsupported file type for annotation: {ext}")

def annotate_text_file(file_path: str) -> Path:
    """
    Annotate a text file with file start, page, and heading markers.
    Saves the annotated file to backend/data/annotated and returns its path.
    """
    file_path: Path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(file_path)

    annotated = [f"[FILE: {file_path.name}]\n", "[PG: 1]\n"]

    with file_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue

            if line.startswith("# "):
                annotated.append(f"[H1: {line[2:].strip()}]\n")
            elif line.startswith("## "):
                annotated.append(f"[H2: {line[3:].strip()}]\n")
            else:
                annotated.append(line + "\n")

    annotated.append("[PG_END]\n")

    out_path = ANNOTATED_DIR / f"{file_path.stem}_annotated.txt"
    out_path.write_text("".join(annotated), encoding="utf-8")
    return out_path

def annotate_html_file(file_path: str) -> Path:
    """
    Annotate an HTML file with file start, page, and heading markers.
    Saves the annotated file to backend/data/annotated and returns its path.
    """
    file_path: Path = Path(file_path)
    annotated = [f"[FILE: {file_path.name}]\n", "[PG: 1]\n"]

    soup = BeautifulSoup(file_path.read_text(encoding="utf-8"), "html.parser")

    for el in soup.find_all(["h1", "h2", "p"]):
        text = el.get_text(strip=True)
        if not text:
            continue

        if el.name == "h1":
            annotated.append(f"[H1: {text}]\n")
        elif el.name == "h2":
            annotated.append(f"[H2: {text}]\n")
        else:
            annotated.append(text + "\n")

    annotated.append("[PG_END]\n")

    out_path = ANNOTATED_DIR / f"{file_path.stem}_annotated.txt"
    out_path.write_text("".join(annotated), encoding="utf-8")
    return out_path

def annotate_pdf_file(file_path: str) -> Path:
    """
    Annotate a PDF with file, page, and heading markers.
    Saves the annotated text file and returns its path.
    """
    file_path: Path = Path(file_path)
    annotated = [f"[FILE: {file_path.name}]\n"]

    with pdfplumber.open(file_path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            annotated.append(f"[PG: {i}]\n")

            text = page.extract_text() or ""
            for line in text.splitlines():
                line = line.strip()
                if not line:
                    continue

                # Simple heading heuristic:
                if line.isupper() and len(line.split()) <= 10:
                    annotated.append(f"[H1: {line}]\n")
                else:
                    annotated.append(line + "\n")

            annotated.append("[PG_END]\n")

    out_path = ANNOTATED_DIR / f"{file_path.stem}_annotated.txt"
    out_path.write_text("".join(annotated), encoding="utf-8")
    return out_path


def annotate_docx_file(file_path: str) -> Path:
    """
    Annotate a DOCX file with file start, page, and heading markers.
    Saves the annotated file to backend/data/annotated and returns its path.
    """
    file_path: Path = Path(file_path)
    annotated = [f"[FILE: {file_path.name}]\n"]

    doc = Document(file_path)

    page = 1
    annotated.append(f"[PG: {page}]\n")

    for para in doc.paragraphs:
        text = para.text.strip()

        # --- Detect explicit PAGE BREAKS inside the runs ---
        for run in para.runs:
            if run.break_type == WD_BREAK.PAGE:
                annotated.append("[PG_END]\n")
                page += 1
                annotated.append(f"[PG: {page}]\n")

        if not text:
            continue

        # --- Heading detection via style ---
        style = para.style.name
        if style.startswith("Heading 1"):
            annotated.append(f"[H1: {text}]\n")
        elif style.startswith("Heading 2"):
            annotated.append(f"[H2: {text}]\n")
        else:
            annotated.append(text + "\n")

    annotated.append("[PG_END]\n")

    out_path = ANNOTATED_DIR / f"{file_path.stem}_annotated.txt"
    out_path.write_text("".join(annotated), encoding="utf-8")
    return out_path