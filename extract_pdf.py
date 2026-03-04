import sys

def try_extract():
    try:
        import fitz
        print("Using PyMuPDF")
        doc = fitz.open("SuitCombinations.pdf")
        text = ""
        for page in doc:
            text += page.get_text()
        with open("pdf_text.txt", "w", encoding="utf-8") as f:
            f.write(text)
        print("Extracted text.")
        return
    except ImportError:
        pass

    try:
        import PyPDF2
        print("Using PyPDF2")
        with open("SuitCombinations.pdf", "rb") as f:
            reader = PyPDF2.PdfReader(f)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
        with open("pdf_text.txt", "w", encoding="utf-8") as f:
            f.write(text)
        print("Extracted text.")
        return
    except ImportError:
        pass
        
    print("No PDF library found. Installing pypdf...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pypdf"])
    import pypdf
    print("Using pypdf")
    with open("SuitCombinations.pdf", "rb") as f:
        reader = pypdf.PdfReader(f)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
    with open("pdf_text.txt", "w", encoding="utf-8") as f:
        f.write(text)
    print("Extracted text.")

if __name__ == "__main__":
    try_extract()
