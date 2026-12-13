import os
from pathlib import Path


class FileReport:
    # File Info
    _path : str
    _is_directory : bool

    # ClamAV Info
    clamav_detected : bool
    clamav_result : str

    # VirusTotal Info
    vt_detected : bool
    vt_result : str

    def __init__(self, path : str):
        cleaned = path.strip()
        abs_path = str(Path(cleaned).expanduser().resolve()) if cleaned else ""
        self._path = abs_path if os.path.exists(abs_path) else ""
        self._is_directory = os.path.isdir(self._path) if self._path != "" else False

        self.clamav_detected = False
        self.clamav_result = ""

        self.vt_detected = False
        self.vt_result = ""

    def __hash__(self) -> int:
        return hash(self._path)

    def __eq__(self, other: object, /) -> bool:
        if isinstance(other, FileReport):
            return self._path == other._path
        return False

    def delete(self):
        if (not self._is_directory) and os.path.exists(self._path):
            os.remove(self._path)

    def get_path(self) -> str:
        return self._path

    def is_directory(self) -> bool:
        return self._is_directory