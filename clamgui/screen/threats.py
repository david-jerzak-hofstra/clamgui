from clamgui.minui_patches import set_text_color
from clamgui.scanner import scanner
from clamgui.scanner.file_report import FileReport
from clamgui.scanner.scan_type import ScanType
from clamgui.scanner.scanner import clamav, virustotal, threats

from pathlib import Path
import subprocess
import sys

_file_count : int = 0


def _remove_threat(app, threat, delete : bool):
    global _file_count

    threat_report : FileReport = FileReport(threat["path"])
    if delete:
        threat_report.delete()

    threats.pop(threat_report)
    threats_list = app.element("threats_detected_list")
    threats_list.set_items([t for t in threats_list.items() if t is not threat])

    if len(threats) > 0:
        app.set("scan_counter", f"THREATS FOUND: {len(threats)} / {_file_count}")
    else:
        app.set("scan_counter", "ALL THREATS HANDLED")
        set_text_color(app, "scan_counter", "#00aa00")

def _reveal_in_file_manager(path: str | Path) -> None:
    target = Path(path).expanduser().resolve()
    if not target.exists():
        return

    if sys.platform == "win32":
        subprocess.Popen(f'explorer /select,"{target}"')
    elif sys.platform == "darwin":
        subprocess.Popen(["open", "-R", str(target)])
    else:
        uri = target.as_uri().replace(",", "%2C")
        try:
            subprocess.run(
                [
                    "dbus-send",
                    "--session",
                    "--print-reply",
                    "--dest=org.freedesktop.FileManager1",
                    "--type=method_call",
                    "/org/freedesktop/FileManager1",
                    "org.freedesktop.FileManager1.ShowItems",
                    f"array:string:{uri}",
                    "string:",
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except (FileNotFoundError, subprocess.CalledProcessError):
            # Fallback: open the containing folder without selecting the file.
            folder = target if target.is_dir() else target.parent
            subprocess.Popen(["xdg-open", str(folder)])

# Called when the threats screen is shown
def on_show(app):
    global _file_count

    threats_list = app.element("threats_detected_list")
    threats_list.set_items([])

    app.set("scan_counter", "SCANNING FILES...")
    set_text_color(app, "scan_counter", "#0000aa")

    # Scan with ClamAV
    if scanner.scan_type != ScanType.VIRUSTOTAL:
        clamav.scan_files(threats)

    # Scan with VirusTotal
    _file_count = len(threats)
    if scanner.scan_type != ScanType.CLAMAV:
        for file in threats:
            virustotal.scan_file(file)

    # Remove safe files and display threats
    for file in list(threats):
        if not file.clamav_detected and not file.vt_detected:
            del threats[file]
        else:
            threats_list.set_items(threats_list.items() + [{"path": file.get_path(), "clamav_detected": (file.clamav_result if scanner.scan_type != ScanType.VIRUSTOTAL else "IGNORED"), "virustotal_score": (file.vt_result if scanner.scan_type != ScanType.CLAMAV else "IGNORED") }])

    if len(threats) > 0:
        app.set("scan_counter", f"THREATS FOUND: {len(threats)} / {_file_count}")
        set_text_color(app, "scan_counter", "#aa0000")
    else:
        app.set("scan_counter", "NO THREATS FOUND")
        set_text_color(app, "scan_counter", "#00aa00")

# Called when an individual threat is marked as safe/accepted; file is kept
def accept_threat(app, threat):
    _remove_threat(app, threat, False)

# Called when an individual threat should be deleted off the system
def remove_threat(app, threat):
    _remove_threat(app, threat, True)

# Called when the location to an individual threat should be opened via the file explorer
def locate_threat(app, threat):
    _reveal_in_file_manager(threat["path"])