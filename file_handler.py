# file_handler.py
# ─────────────────────────────────────────────────────────────
# PURPOSE: Accept ANY file type the student uploads and convert
#          it into clean plain text that the RAG pipeline can use.
#
# SUPPORTED:
#   • PDF  — text-based (NCERT, HC Verma) or scanned (photos of books)
#   • Image — JPG, PNG, WEBP (handwritten notes, whiteboard photos)
#   • DOCX  — Word documents (teacher notes, assignments)
#   • TXT   — plain text
#
# HOW SCANNED FILES WORK:
#   PyMuPDF tries to extract text first. If a page has < 100 characters
#   (meaning it's probably a scan/image), we send that page as an image
#   to Groq Vision (LLaMA 3.2 Vision) which reads it like a human would.
# ─────────────────────────────────────────────────────────────

import io
import base64
import fitz          # PyMuPDF — reads PDFs
import docx          # python-docx — reads Word files
from PIL import Image
from groq import Groq
import streamlit as st

# ── Groq client (vision model for images/scans) ──────────────
# We use llama-3.2-11b-vision-preview — free on Groq, handles
# diagrams, equations, and handwritten notes well.

def get_groq_client():
    return Groq(api_key=st.secrets["GROQ_API_KEY"])


# ── HELPER: Convert raw image bytes → base64 string ──────────
# The Groq Vision API expects images in base64 format embedded
# in the message payload (like sending an email with attachment).

def image_to_base64(image_bytes: bytes) -> str:
    return base64.b64encode(image_bytes).decode("utf-8")


# ── CORE: Extract text from any image using Groq Vision ──────
def extract_from_image(image_bytes: bytes, context: str = "JEE Physics") -> str:
    """
    Send an image to Groq Vision and get structured text back.
    Works for: photos of textbook pages, handwritten notes, diagrams.
    
    The prompt is very specific — we tell the model exactly what
    kind of content to look for (formulas, examples, definitions).
    """
    client = get_groq_client()
    b64 = image_to_base64(image_bytes)

    response = client.chat.completions.create(
        model="meta-llama/llama-4-scout-17b-16e-instruct",
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{b64}"}
                    },
                    {
                        "type": "text",
                        "text": f"""You are extracting content from a {context} study material image.

Extract ALL of the following completely and accurately:
1. All text content — headings, definitions, paragraphs, rules
2. All formulas and equations — write in plain text form
   Example: F = ma, E = (1/2)mv^2, PV = nRT
3. Descriptions of any diagrams, graphs, or figures
4. All numerical examples and solved problems with steps
5. Any tables or lists

Format:
- Use ## for main headings
- Use ### for subheadings  
- Write each formula on its own line starting with "Formula:"
- Write each example starting with "Example:"

Be thorough. Do not skip anything. Missing a formula = student misses marks."""
                    }
                ]
            }
        ],
        max_tokens=3000
    )
    return response.choices[0].message.content


# ── CORE: Extract from PDF (handles both text and scanned) ────
def extract_from_pdf(file_bytes: bytes) -> str:
    """
    Smart PDF extractor:
    - Opens each page with PyMuPDF
    - If page has good text → extract directly (fast, accurate)
    - If page is a scan/image → send to Groq Vision (slower but works)
    
    Why 100 chars as threshold?
    A real text page of a textbook will have 500-2000+ chars.
    If we get < 100, the page is almost certainly a scanned image.
    """
    doc = fitz.open(stream=file_bytes, filetype="pdf")
    full_text = []
    total_pages = len(doc)

    progress = st.progress(0, text="Reading your file...")

    for page_num, page in enumerate(doc):
        progress.progress(
            (page_num + 1) / total_pages,
            text=f"Processing page {page_num + 1} of {total_pages}..."
        )

        # Attempt 1: Direct text extraction
        text = page.get_text("text").strip()

        if len(text) >= 100:
            # ✅ Text-based page — clean and fast
            full_text.append(f"\n--- Page {page_num + 1} ---\n{text}")
        else:
            # 🔍 Scanned page — render as image and use Vision
            # dpi=200 gives a good balance of quality vs speed
            pix = page.get_pixmap(dpi=200)
            img_bytes = pix.tobytes("jpeg")
            extracted = extract_from_image(img_bytes)
            full_text.append(f"\n--- Page {page_num + 1} [Scanned] ---\n{extracted}")

    progress.empty()
    doc.close()
    return "\n\n".join(full_text)


# ── CORE: Extract from Word (.docx) ──────────────────────────
def extract_from_docx(file_bytes: bytes) -> str:
    """
    Reads Word documents paragraph by paragraph.
    Preserves heading structure (important for chapter organization).
    Also reads tables — useful for formula comparison tables.
    """
    doc = docx.Document(io.BytesIO(file_bytes))
    content = []

    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue

        # Preserve heading hierarchy — helps RAG understand structure
        if para.style.name.startswith("Heading 1"):
            content.append(f"\n# {text}")
        elif para.style.name.startswith("Heading 2"):
            content.append(f"\n## {text}")
        elif para.style.name.startswith("Heading 3"):
            content.append(f"\n### {text}")
        else:
            content.append(text)

    # Extract tables (formula sheets, comparison tables etc.)
    for table in doc.tables:
        content.append("\n[TABLE]")
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                content.append(row_text)
        content.append("[/TABLE]")

    return "\n".join(content)


# ── MAIN ENTRY POINT ──────────────────────────────────────────
def universal_extract(uploaded_file) -> str:
    """
    The single function you call from app.py.
    Pass any Streamlit uploaded file → get clean text back.
    
    Usage:
        text = universal_extract(st.file_uploader(...))
    """
    file_bytes = uploaded_file.read()
    filename = uploaded_file.name.lower()

    if filename.endswith(".pdf"):
        return extract_from_pdf(file_bytes)

    elif filename.endswith((".jpg", ".jpeg", ".png", ".webp")):
        # For direct image uploads, resize if too large (saves tokens)
        img = Image.open(io.BytesIO(file_bytes))
        if max(img.size) > 2000:
            img.thumbnail((2000, 2000))
            buffer = io.BytesIO()
            img.save(buffer, format="JPEG", quality=85)
            file_bytes = buffer.getvalue()
        return extract_from_image(file_bytes)

    elif filename.endswith(".docx"):
        return extract_from_docx(file_bytes)

    elif filename.endswith(".txt"):
        return file_bytes.decode("utf-8", errors="ignore")

    else:
        raise ValueError(f"Unsupported file: {filename}. Use PDF, JPG, PNG, DOCX, or TXT.")