import json
import shutil
from pathlib import Path

from app.config import settings


class FileStore:

    def __init__(self):
        self.temp_dir = Path(settings.TEMP_DIR)

    def save_original(self, session_id, document_id, filename, content):
        document_dir = self.temp_dir / session_id / document_id

        document_dir.mkdir(parents=True, exist_ok=True)

        file_path = document_dir / f"original{Path(filename).suffix}"

        file_path.write_bytes(content)

        return file_path

    def save_text(self, session_id, document_id, text):
        document_dir = self.temp_dir / session_id / document_id

        document_dir.mkdir(parents=True, exist_ok=True)

        text_path = document_dir / "text.json"

        text_path.write_text(
            json.dumps(text),  #converts python data into JSON text
            encoding="utf-8"
        )   

        return text_path

    # save_text converts Python data to JSON.
    # load_text converts JSON back to Python data.
    def load_text(self, session_id, document_id):
        text_path = self.temp_dir / session_id / document_id / "text.json"

        if not text_path.exists():
            return None

        return json.loads(text_path.read_text(encoding="utf-8"))

    #json.dumps() -> Python data → JSON text  && json.loads() -> JSON text → Python data

    def delete_document(self, session_id, document_id):
        document_dir = self.temp_dir / session_id / document_id

        if document_dir.exists():
            shutil.rmtree(document_dir)  # Deletes the folder and its contents.

    def delete_session(self, session_id):
        session_dir = self.temp_dir / session_id

        if session_dir.exists():
            shutil.rmtree(session_dir)
    