from pathlib import Path

sample_text = """Document Chat Assistant

This is a sample text document.

We are testing TXT extraction.
"""

Path("tests/sample.txt").write_text(
    sample_text,
    encoding="utf-8"
)

print("Sample TXT created successfully!")