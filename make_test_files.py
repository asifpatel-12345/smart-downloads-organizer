import os
import zipfile
from pathlib import Path

# Jis folder me test files chahiye (default: ./test_downloads)
TEST_DIR = Path(__file__).resolve().parent / "test_downloads"
TEST_DIR.mkdir(parents=True, exist_ok=True)


def create_sample_py() -> None:
    content = '''def greet(name: str) -> str:
    return f"Hello, {name}! Testing Smart Downloads Organizer."


if __name__ == "__main__":
    print(greet("Asif"))
'''
    (TEST_DIR / "sample_script.py").write_text(content, encoding="utf-8")


def create_sample_png() -> None:
    # Minimal valid 1x1 red PNG (~67 bytes)
    png_bytes = bytes.fromhex(
        "89504e470d0a1a0a0000000d4948445200000001000000010802000000907753de"
        "0000000c49444154789c63f8cf00000301010018dd8db40000000049454e44ae426082"
    )
    (TEST_DIR / "sample_image.png").write_bytes(png_bytes)


def create_sample_pdf() -> None:
    # Minimal valid 1-page PDF (~300 bytes)
    pdf_content = (
        "%PDF-1.4\n"
        "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
        "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n"
        "3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] /Contents 4 0 R >> endobj\n"
        "4 0 obj << /Length 44 >> stream\n"
        "BT /F1 12 Tf 20 100 Td (Test PDF for Organizer) Tj ET\n"
        "endstream endobj\n"
        "xref\n0 5\n0000000000 65535 f \n0000000009 00000 n \n0000000058 00000 n \n"
        "0000000115 00000 n \n0000000218 00000 n \n"
        "trailer << /Size 5 /Root 1 0 R >>\nstartxref\n312\n%%EOF\n"
    )
    (TEST_DIR / "sample_notes.pdf").write_bytes(pdf_content.encode("latin-1"))


def create_sample_zip() -> None:
    zip_path = TEST_DIR / "sample_archive.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("readme.txt", "Sample archive file (~KB) for testing.\n")
        zf.writestr("notes.md", "# Test Zip Entry\nCreated for hackathon demo.\n")


def create_duplicate_test_file() -> None:
    # Exact copy of sample_notes.pdf with different name to test SHA-256 duplicate detection
    original = TEST_DIR / "sample_notes.pdf"
    duplicate = TEST_DIR / "sample_notes_copy_duplicate.pdf"
    if original.exists():
        duplicate.write_bytes(original.read_bytes())


def main() -> None:
    create_sample_py()
    create_sample_png()
    create_sample_pdf()
    create_sample_zip()
    create_duplicate_test_file()

    print(f"Created test files in: {TEST_DIR}\n")
    for f in sorted(TEST_DIR.iterdir()):
        size_bytes = f.stat().st_size
        print(f"  - {f.name} ({size_bytes} bytes / {size_bytes / 1024:.2f} KB)")


if __name__ == "__main__":
    main()