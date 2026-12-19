from pathlib import Path

from clamgui.scanner.clamav import ClamAV
from clamgui.scanner.file_report import FileReport
from clamgui.scanner.virustotal import VirusTotal
from clamgui.scanner.scan_type import ScanType


_save_path = Path(".clamgui")
clamav : ClamAV = ClamAV()
virustotal : VirusTotal = VirusTotal()
scan_type : ScanType = ScanType.CLAMAV
threats : dict[FileReport, None] = {}


def save():
    _save_path.write_text(f"{clamav.get_clamscan_path()}\n{virustotal.get_api_key()}", encoding="utf-8")

def load():
    if _save_path.exists():
        data : list[str] = _save_path.read_text(encoding="utf-8").split('\n')[:2]
        if len(data) > 0:
            clamav.set_clamscan_path(data[0])
        if len(data) > 1:
            virustotal.set_api_key(data[1])