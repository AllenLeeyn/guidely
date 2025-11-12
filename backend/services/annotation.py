from pathlib import Path
from bs4 import BeautifulSoup
import pdfplumber
from docx import Document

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
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    
    annotated_lines = [f"[FILE: {file_path.name}]\n", "[PG: 1]\n"]

    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.rstrip()
            if not line:
                continue  # skip empty lines

            # Detect headings
            if line.startswith("# "):   # H1
                header = line[2:].strip()
                annotated_lines.append(f"[H1: {header}]\n")
            elif line.startswith("## "):  # H2
                header = line[3:].strip()
                annotated_lines.append(f"[H2: {header}]\n")
            else:
                annotated_lines.append(line + "\n")

    # End the last page
    annotated_lines.append("[PG_END]\n")

    # Save annotated file
    annotated_file_path = ANNOTATED_DIR / f"{file_path.stem}_annotated.txt"
    with open(annotated_file_path, "w", encoding="utf-8") as f:
        f.writelines(annotated_lines)

    return annotated_file_path

def annotate_html_file(file_path: str) -> Path:
    """
    Annotate an HTML file with file start, page, and heading markers.
    Saves the annotated file to backend/data/annotated and returns its path.
    """
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    annotated_lines = [f"[FILE: {file_path.name}]\n", "[PG: 1]\n"]

    # Read HTML content
    with open(file_path, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f, "html.parser")

    # Iterate through headings and paragraphs
    for element in soup.find_all(["h1", "h2", "p"]):
        text = element.get_text(strip=True)
        if not text:
            continue

        if element.name == "h1":
            annotated_lines.append(f"[H1: {text}]\n")
        elif element.name == "h2":
            annotated_lines.append(f"[H2: {text}]\n")
        elif element.name == "p":
            annotated_lines.append(text + "\n")

    annotated_lines.append("[PG_END]\n")

    # Save annotated file
    annotated_file_path = ANNOTATED_DIR / f"{file_path.stem}_annotated.txt"
    annotated_file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(annotated_file_path, "w", encoding="utf-8") as f:
        f.writelines(annotated_lines)

    return annotated_file_path

def annotate_pdf_file(file_path: str) -> Path:
    """
    Annotate a PDF with file, page, and heading markers.
    Saves the annotated text file and returns its path.
    """
    file_path = Path(file_path)
    annotated_lines = [f"[FILE: {file_path.name}]\n"]
    with pdfplumber.open(file_path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            annotated_lines.append(f"[PG: {i}]\n")
            text = page.extract_text() or ""
            for line in text.splitlines():
                line = line.strip()
                if not line:
                    continue
                # optional: detect headings heuristically
                annotated_lines.append(line + "\n")
            annotated_lines.append("[PG_END]\n")

    annotated_file_path = ANNOTATED_DIR / f"{file_path.stem}_annotated.txt"
    with open(annotated_file_path, "w", encoding="utf-8") as f:
        f.writelines(annotated_lines)

    return annotated_file_path


def annotate_docx_file(file_path: str) -> Path:
    """
    Annotate a DOCX file with file start, page, and heading markers.
    Saves the annotated file to backend/data/annotated and returns its path.
    """
    file_path = Path(file_path)
    annotated_lines = [f"[FILE: {file_path.name}]\n"]

    doc = Document(file_path)
    page_num = 1
    annotated_lines.append(f"[PG: {page_num}]\n")

    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue

        # Detect headings by style
        if para.style.name.startswith("Heading 1"):
            annotated_lines.append(f"[H1: {text}]\n")
        elif para.style.name.startswith("Heading 2"):
            annotated_lines.append(f"[H2: {text}]\n")
        else:
            annotated_lines.append(text + "\n")

        # Optional: handle custom page breaks
        if "PAGEBREAK" in text.upper():
            annotated_lines.append("[PG_END]\n")
            page_num += 1
            annotated_lines.append(f"[PG: {page_num}]\n")

    annotated_lines.append("[PG_END]\n")

    annotated_file_path = ANNOTATED_DIR / f"{file_path.stem}_annotated.txt"
    with open(annotated_file_path, "w", encoding="utf-8") as f:
        f.writelines(annotated_lines)

    return annotated_file_path