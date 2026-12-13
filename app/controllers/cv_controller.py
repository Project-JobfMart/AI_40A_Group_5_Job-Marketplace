import os
import uuid


class CVController:
    # First bytes each file type must start with
    SIGNATURES = {".pdf": b"%PDF-", ".docx": b"PK\x03\x04"}
    MAX_BYTES = 2 * 1024 * 1024

    def __init__(self, model, upload_folder):
        self.model = model
        self.upload_folder = upload_folder

    def upload(self, user_id, file):
        if file is None or not file.filename:
            return {"error": "No file selected"}, 400

        extension = os.path.splitext(file.filename)[1].lower()
        if extension not in self.SIGNATURES:
            return {"error": "Only PDF or DOCX files are allowed"}, 400

        data = file.read(self.MAX_BYTES + 1)
        if len(data) > self.MAX_BYTES:
            return {"error": "File must be 2 MB or smaller"}, 413
        if not data.startswith(self.SIGNATURES[extension]):
            return {"error": "File content does not match its type"}, 400

        stored_name = uuid.uuid4().hex + extension
        path = os.path.join(self.upload_folder, stored_name)
        os.makedirs(self.upload_folder, exist_ok=True)
        with open(path, "wb") as target:
            target.write(data)

        try:
            cv_id = self.model.save(user_id, file.filename[:255], stored_name)
        except Exception:
            os.remove(path)  # no orphan files if the insert fails
            raise
        return {"id": cv_id, "filename": file.filename}, 201
