import os.path
import shutil
import subprocess
from pathlib import Path

from clamgui.scanner.file_report import FileReport

# clamscan is expected to be in PATH by default, so just call "clamscan" instead of an absolute path if something fails
_CLAMSCAN_DEFAULT_PATH : str = "clamscan"


class ClamAV:
    _clamscan_path : str
    _database_stats : list[str]

    def __init__(self):
        self.set_clamscan_path("")
        self._database_stats = ["Missing Signatures", "Unable to Update Database"]
        self.update_database()

    def update_database(self):
        path_index : int = self._clamscan_path.rfind('/')
        if path_index == -1:
            path_index = self._clamscan_path.rfind('\\')
            if path_index == -1:
                return

        command : str = self._clamscan_path[ : path_index + 1] + "freshclam"
        try:
            output = subprocess.run(command, capture_output=True, text=True)
        except OSError:
            return

        date_time : str = output.stdout.split('\n')[0].split("ClamAV update process started at ")[1]
        output = output.stdout.split('\n')[1:-1]
        signatures : int = 0
        for i in output:
            signatures += int(i.split("sigs: ", 1)[1].split(',', 1)[0].strip())

        self._database_stats = [str(signatures) + " Signatures", date_time]

    def get_database_stats(self) -> list[str]:
        return self._database_stats

    # Must be multiple files for faster scanning, loading the database takes extra time
    # The file_reports should only contain files, no folders, make sure to recursively look through the folders first
    def scan_files(self, file_reports : dict[FileReport, None]):
        # Make sure that file reports were actually provided to scan or else the whole directory will be scanned
        if len(file_reports) == 0:
            return

        scan_command : list[str] = [ self._clamscan_path,
                                     "--scan-archive=yes",
                                     "--scan-pe=yes",
                                     "--scan-elf=yes",
                                     "--scan-ole2=yes",
                                     "--scan-pdf=yes",
                                     "--scan-swf=yes",
                                     "--scan-html=yes",
                                     "--scan-xmldocs=yes",
                                     "--scan-hwp3=yes",
                                     "--scan-mail=yes",
                                     "--max-filesize=4000M",
                                     "--max-scansize=0",
                                     "--max-files=0",
                                     "--max-scantime=0",
                                     "--alert-exceeds-max=yes" ]

        for report in file_reports:
            # Make sure that each file actually exists
            if report.get_path() == "" or not os.path.exists(report.get_path()):
                print("A file doesn't exist, abort scan.")
                return

            # There should be no directories in the list, we should have already recursively gone through them
            if report.is_directory():
                print("Only files allowed in ClamAV scan, no directories.")
                return

            scan_command.append(report.get_path())

        # If the user is missing clamscan, then there will be an OSError exception thrown
        try:
            scan_result = subprocess.run(scan_command, capture_output=True, text=True)
        except OSError:
            for report in file_reports:
                report.clamav_detected = True
                report.clamav_result = "FAILED"
            return

        # https://linux.die.net/man/1/clamscan -> Scanning failed (exit code = 2)
        if scan_result.returncode == 2:
            for report in file_reports:
                report.clamav_detected = True
                report.clamav_result = "FAILED"
            return

        scan_output = scan_result.stdout.strip().split("\n----------- SCAN SUMMARY -----------")[0].split('\n')[:-1]

        # Some files weren't scanned, this will cause misalignment when looping through them and assigning values;
        # to avoid headaches, imma just mark them all as failed, in a future update it would be more robust to handle
        # this much better
        if len(scan_output) != len(file_reports):
            for report in file_reports:
                report.clamav_detected = True
                report.clamav_result = "FAILED"
            return

        # No viruses were found in any of the files
        if scan_result.returncode == 0:
            for report in file_reports:
                report.clamav_detected = False
                report.clamav_result = "SAFE"
            return

        i : int = 0
        for file_report in file_reports:
            result = scan_output[i].rsplit(": ", 1)
            if result[0] != file_report.get_path():  # The file names should 100% match
                file_report.clamav_detected = True
                file_report.clamav_result = "FAILED"
            else:
                file_report.clamav_detected = "FOUND" in result[1]
                file_report.clamav_result = "UNSAFE" if file_report.clamav_detected else "SAFE"
            i += 1

    def set_clamscan_path(self, path : str):
        cleaned = path.strip()
        if cleaned:
            try:
                abs_path = Path(cleaned).expanduser().resolve()
                if not abs_path.is_file():
                    print(f"Not File!\nClamAV Path: {self._clamscan_path}")
                    return

                output = subprocess.run([str(abs_path), "--help"], capture_output=True, text=True).stdout
                if "Clam AntiVirus: Scanner" not in output or "By The ClamAV Team: https://www.clamav.net/about.html#credits" not in output:
                    print(f"Not ClamScan!\nClamAV Path: {self._clamscan_path}")
                    return

                self._clamscan_path = str(abs_path)
                print(f"ClamAV Path: {self._clamscan_path}")
                return
            except (OSError, RuntimeError):
                print(f"Error!\nClamAV Path: {self._clamscan_path}")
                return

        clamscan_path = shutil.which("clamscan")
        self._clamscan_path = clamscan_path if clamscan_path is not None else _CLAMSCAN_DEFAULT_PATH
        print(f"ClamAV Path: {self._clamscan_path}")

    def get_clamscan_path(self) -> str:
        return self._clamscan_path