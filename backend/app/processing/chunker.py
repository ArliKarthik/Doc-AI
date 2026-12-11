
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import settings


class Chunker:

    def __init__(self):
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            separators=["\n\n", "\n", ". ", " "],
        )

    def chunk_pdf(self, pages):
        chunks = []
        chunk_index = 0

        for page in pages:
            page_chunks = self.splitter.split_text(page["text"])

            for text in page_chunks:
                if len(text.strip()) < 30:
                    continue

                chunks.append({
                    "chunk_index": chunk_index,
                    "page_number": page["page_number"],
                    "section": None,
                    "content": text
                })

                chunk_index += 1

        return chunks

    def chunk_docx(self, paragraphs):
        sections = {}

        for paragraph in paragraphs:
            section = paragraph["section"]

            if section not in sections:
                sections[section] = []

            sections[section].append(paragraph["text"])

        chunks = []
        chunk_index = 0

        for section, texts in sections.items():
            section_text = "\n".join(texts)

            section_chunks = self.splitter.split_text(section_text)

            for text in section_chunks:
                if len(text.strip()) < 30:
                    continue

                chunks.append({
                    "chunk_index": chunk_index,
                    "page_number": None,
                    "section": section,
                    "content": text
                })

                chunk_index += 1

        return chunks

    def chunk_txt(self, pages):
        text = pages[0]["text"]

        text_chunks = self.splitter.split_text(text)

        chunks = []
        chunk_index = 0

        for part_number, text in enumerate(text_chunks, start=1):
            if len(text.strip()) < 30:
                continue

            chunks.append({
                "chunk_index": chunk_index,
                "page_number": None,
                "section": f"Part {part_number}",
                "content": text
            })

            chunk_index += 1

        return chunks
