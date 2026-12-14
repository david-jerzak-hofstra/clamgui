from clamgui.scanner.clamav import ClamAV
from clamgui.scanner.virustotal import VirusTotal
from clamgui.scanner.scan_type import ScanType


clamav : ClamAV = ClamAV()
virustotal : VirusTotal = VirusTotal()
scan_type : ScanType = ScanType.CLAMAV