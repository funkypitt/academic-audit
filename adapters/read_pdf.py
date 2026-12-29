"""Reads one PDF with the engine's document reader; the first time, this fetches its reading models."""
import json
import sys
import warnings

warnings.filterwarnings("ignore")
from docling.document_converter import DocumentConverter  # noqa: E402

text = DocumentConverter().convert(sys.argv[1]).document.export_to_markdown()
print(json.dumps({"characters": len(text), "text": text[:4000]}, ensure_ascii=False))
