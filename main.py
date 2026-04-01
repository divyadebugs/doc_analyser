import sys
import os
import base64
import fitz  # PyMuPDF
from typing import Dict, List, Tuple

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QFileDialog,
    QPushButton, QVBoxLayout, QWidget, QListWidget
)

# -------------------------------
# MIME TYPE MAPPING
# -------------------------------
MIME_TYPE_MAPPING = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".txt": "text/plain"
}

# -------------------------------
# IMAGE → PDF (BASE64)
# -------------------------------
def convert_image_to_pdf_base64(base64_image: str) -> str:
    try:
        image_bytes = base64.b64decode(base64_image)

        doc = fitz.open()
        img = fitz.open(stream=image_bytes, filetype="")

        pdf_bytes = img.convert_to_pdf()
        img.close()

        img_pdf = fitz.open("pdf", pdf_bytes)
        doc.insert_pdf(img_pdf)

        pdf_buffer = doc.write()
        doc.close()

        return base64.b64encode(pdf_buffer).decode("utf-8")

    except Exception as e:
        print(f"Error converting image to PDF: {e}")
        return ""


# -------------------------------
# CREATE GEMINI PARTS
# -------------------------------
def create_gemini_parts(documents_by_ext: Dict[str, List[Tuple[str, str]]]):
    import google.generativeai as genai
    from google.generativeai.types import Part

    input_data_list = []
    seen_content = set()

    for ext, files in documents_by_ext.items():
        mime_type = MIME_TYPE_MAPPING.get(ext)

        if not mime_type:
            print(f"Unsupported file extension: {ext}")
            continue

        for filename, encoded_str in files:
            if encoded_str in seen_content:
                continue

            seen_content.add(encoded_str)

            file_bytes = base64.b64decode(encoded_str)

            part = Part.from_bytes(
                data=file_bytes,
                mime_type=mime_type
            )

            input_data_list.append({
                "filename": filename,
                "part": part
            })

    return input_data_list


# -------------------------------
# READ FILE → BASE64
# -------------------------------
def file_to_base64(filepath: str) -> str:
    with open(filepath, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


# -------------------------------
# MAIN UI CLASS
# -------------------------------
class FileViewerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Validator Studio")
        self.setGeometry(200, 200, 600, 400)

        self.folder_path = ""
        self.file_pairs = []

        layout = QVBoxLayout()

        self.btn_select = QPushButton("Select Folder")
        self.btn_select.clicked.connect(self.select_folder)

        self.file_list = QListWidget()

        layout.addWidget(self.btn_select)
        layout.addWidget(self.file_list)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

    # -------------------------------
    # SELECT FOLDER
    # -------------------------------
    def select_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Folder")
        if folder:
            self.folder_path = folder
            self.load_file_pairs()

    # -------------------------------
    # LOAD FILES
    # -------------------------------
    def load_file_pairs(self):
        self.file_list.clear()

        files = os.listdir(self.folder_path)
        file_groups = {}

        for f in files:
            full_path = os.path.join(self.folder_path, f)

            if not os.path.isfile(full_path):
                continue

            base_name = os.path.splitext(f)[0].lower()
            ext = os.path.splitext(f)[1].lower()

            if base_name not in file_groups:
                file_groups[base_name] = {}

            file_groups[base_name][ext] = full_path

        documents_by_ext = {}

        for base_name, exts in file_groups.items():
            for ext, path in exts.items():

                encoded = file_to_base64(path)

                # 🔥 Auto convert image → PDF
                if ext in [".png", ".jpg", ".jpeg"]:
                    encoded = convert_image_to_pdf_base64(encoded)
                    ext = ".pdf"

                if ext not in documents_by_ext:
                    documents_by_ext[ext] = []

                documents_by_ext[ext].append((path, encoded))

                self.file_list.addItem(f"{base_name} ({ext})")

        # 🔥 Create Gemini parts
        gemini_parts = create_gemini_parts(documents_by_ext)

        print(f"\n✅ Prepared {len(gemini_parts)} Gemini parts")


# -------------------------------
# RUN APP
# -------------------------------
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = FileViewerApp()
    window.show()
    sys.exit(app.exec_())