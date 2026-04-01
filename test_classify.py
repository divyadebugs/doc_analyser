import base64
from classify import classify_document

with open("sample.pdf", "rb") as f:
    base64_doc = base64.b64encode(f.read()).decode()

result = classify_document(base64_doc)

print(result)