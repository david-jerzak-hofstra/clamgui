import hashlib
import os.path

import vt.client as vt

from clamgui.scanner.file_report import FileReport

_EICAR_TEST_FILE_HASH : str = "275a021bbfb6489e54d471899f7db9d1663fc695ec2fe2a2c4538aabf651fd0f"


def _sha256_file(file_path : str) -> str:
    with open(file_path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _file_scan_result_to_str(file_results) -> str:
    file_results = dict(file_results)
    virus_count = int(file_results.get("malicious", 0)) + int(file_results.get("suspicious", 0))
    total_count = virus_count + int(file_results.get("harmless", 0)) + int(file_results.get("undetected", 0))
    return f"{virus_count}/{total_count}"


class VirusTotal:
    _api_key : str
    _client : vt.Client

    def __init__(self):
        self._api_key = ""
        self._client = None

    def close(self):
        if self._client is not None:
            self._client.close()
        self._client = None

    def set_api_key(self, key : str):
        self.close()

        # Set and test the API key using the EICAR test file hash
        try:
            self._client = vt.Client(key)
            self._client.get_object(f"/files/{_EICAR_TEST_FILE_HASH}")
            self._api_key = key
            print("Successfully set VirusTotal API key.")
        except (ValueError, vt.APIError) as e:
            if (isinstance(e, vt.APIError)
                    and e.code not in ("WrongCredentialsError", "AuthenticationRequiredError", "UserNotActiveError")):
                return

            self._api_key = ""
            print("Unable to create VirusTotal client using the provided API key.")
            self.close()

    def scan_file(self, file_report : FileReport):
        if self._client is None:
            file_report.vt_detected = True
            file_report.vt_result = "Invalid API key"
            return

        file_path = file_report.get_path()
        if file_path == "" or file_report.is_directory() or not os.path.exists(file_path):
            file_report.vt_detected = False
            file_report.vt_result = "No file"
            return

        file_hash = _sha256_file(file_path)

        try:
            # If the file was found in the VirusTotal database
            file_report.vt_result = _file_scan_result_to_str(self._client.get_object(f"/files/{file_hash}")
                                                             .get("last_analysis_stats"))
            file_report.vt_detected = int(file_report.vt_result.split("/")[0]) > 0
        except vt.APIError as e:
            # Something went wrong while searching the database
            if e.code != "NotFoundError":
                file_report.vt_detected = True
                file_report.vt_result = "Error in database"
                return

            # If the file was not found in the VirusTotal Database, scan it
            try:
                with open(file_path, "rb") as f:
                    analysis = self._client.scan_file(f, wait_for_completion=True)
                file_report.vt_result = _file_scan_result_to_str(analysis.get("stats"))
                file_report.vt_detected = int(file_report.vt_result.split("/")[0]) > 0
            except vt.APIError:
                # Something went wrong while scanning the file
                file_report.vt_detected = True
                file_report.vt_result = "Error in scan"

    def get_api_key(self) -> str:
        return self._api_key