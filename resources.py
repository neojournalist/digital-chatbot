import os
import json
from pypdf import PdfReader

# Detect correct data directory
DATA_DIR = "/root/data" if os.path.exists("/root/data") else "./data"

# ----------------------------------------------------
# Load LinkedIn PDF → linkedin (string)
# ----------------------------------------------------
linkedin = ""

pdf_path = os.path.join(DATA_DIR, "linkedin.pdf")
try:
    reader = PdfReader(pdf_path)
    for page in reader.pages:
        text = page.extract_text()
        if text:
            linkedin += text
except FileNotFoundError:
    linkedin = "LinkedIn profile not available"

# ----------------------------------------------------
# Load summary.txt → summary (string)
# ----------------------------------------------------
with open(os.path.join(DATA_DIR, "summary.txt"), "r", encoding="utf-8") as f:
    summary = f.read()

# ----------------------------------------------------
# Load style.txt → style (string)
# ----------------------------------------------------
with open(os.path.join(DATA_DIR, "style.txt"), "r", encoding="utf-8") as f:
    style = f.read()

# ----------------------------------------------------
# Load facts.json → facts (dict)
# ----------------------------------------------------
with open(os.path.join(DATA_DIR, "facts.json"), "r", encoding="utf-8") as f:
    facts = json.load(f)
