
import fitz


def read_pdf_bill(file):
    """
    Extract text from an electricity bill PDF.
    """

    try:
        pdf_document = fitz.open(stream=file.read(), filetype="pdf")

        extracted_text = ""

        for page in pdf_document:
            extracted_text += page.get_text()

        pdf_document.close()

        if not extracted_text.strip():
            return "No readable text found in this PDF."

        return extracted_text

    except Exception as error:
        return f"Error reading PDF: {error}"
