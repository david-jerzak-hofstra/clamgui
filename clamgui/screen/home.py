import os

from clamgui.scanner.file_report import FileReport
from clamgui.scanner.scan_type import ScanType
import clamgui.scanner.scanner as scanner
from tkinter import filedialog as fd

from clamgui.screen import threats

files_to_scan : dict[FileReport, None] = {}


# https://www.geeksforgeeks.org/python/python-list-all-files-in-directory-and-subdirectories/
def _get_files_recursive(path : str, files : dict[FileReport, None]):
    for entry in os.listdir(path):
        full_path = os.path.join(path, entry)
        if os.path.isdir(full_path):
            _get_files_recursive(full_path, files)
        else:
            files[FileReport(full_path)] = None

# Called when selecting the remove button for each individually selected file/folder
def remove_file_to_scan(app, file):
    files_to_scan.pop(FileReport(file["path"]))
    file_list = app.element("files_to_scan")
    file_list.set_items([f for f in file_list.items() if f is not file])

# Called when pressing the "Add File" button
def add_file(app):
    file_name = fd.askopenfilename(title="Select File to Scan")
    if not file_name:
        return

    file: FileReport = FileReport(file_name)
    if file.get_path() == "":
        return

    files_to_scan_len: int = len(files_to_scan)
    files_to_scan[file] = None
    if len(files_to_scan) > files_to_scan_len:
        file_list = app.element("files_to_scan")
        file_list.set_items(file_list.items() + [ {"path" : file.get_path()} ])

# Called when pressing the "Add Folder" button
def add_folder(app):
    folder_name = fd.askdirectory(title="Select Folder to Scan")
    if not folder_name:
        return

    folder: FileReport = FileReport(folder_name)
    if folder.get_path() == "":
        return

    files_to_scan_len: int = len(files_to_scan)
    files_to_scan[folder] = None
    if len(files_to_scan) > files_to_scan_len:
        file_list = app.element("files_to_scan")
        file_list.set_items(file_list.items() + [ {"path" : folder.get_path()} ])

# Called when pressing the "Clear All" button
def clear_files_to_scan(app):
    files_to_scan.clear()
    app.element("files_to_scan").set_items([])

# Called when selecting ClamAV for virus scanning
def clamav_selected(app):
    scanner.scan_type = ScanType.CLAMAV
    app.set("clamav_checkbox", True)
    app.set("virustotal_checkbox", False)
    app.set("both_checkbox", False)

# Called when selecting VirusTotal for virus scanning
def virustotal_selected(app):
    scanner.scan_type = ScanType.VIRUSTOTAL
    app.set("clamav_checkbox", False)
    app.set("virustotal_checkbox", True)
    app.set("both_checkbox", False)

# Called when selecting both ClamAV and VirusTotal for virus scanning
def both_selected(app):
    scanner.scan_type = ScanType.BOTH
    app.set("clamav_checkbox", False)
    app.set("virustotal_checkbox", False)
    app.set("both_checkbox", True)

# Called when pressing the "Scan" button
def scan_files(app):
    if len(files_to_scan) == 0:
        return

    # Mark all files to scan as threats
    scanner.threats.clear()
    for file in files_to_scan:
        if file.is_directory():
            _get_files_recursive(file.get_path(), scanner.threats)
        else:
            scanner.threats[file] = None

    files_to_scan.clear()
    app.element("files_to_scan").set_items([])
    app.show_screen("Threats")
    threats.on_show(app)

# Called when pressing the "Settings" button
def open_settings(app):
    app.set("clamscan_path", scanner.clamav.get_clamscan_path())
    app.set("clamav_sigs", scanner.clamav.get_database_stats()[0])
    app.set("clamav_update_dt", scanner.clamav.get_database_stats()[1])
    app.set("virustotal_api_key", scanner.virustotal.get_api_key())
    app.show_screen("Settings")