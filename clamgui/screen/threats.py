from clamgui.scanner.scanner import clamav, virustotal
from clamgui.scanner.scan_type import ScanType
from clamgui.scanner.scanner import threats, scan_type


# Called when the threats screen is shown
def on_show(app):
    # Scan with ClamAV
    if scan_type != ScanType.VIRUSTOTAL:
        app.set("scan_counter", "SCANNING WITH CLAMAV")
        app.window.update()
        clamav.scan_files(threats)

    # Scan with VirusTotal
    if scan_type != ScanType.CLAMAV:
        scan_count : int = 0
        file_count : int = len(threats)

        app.set("scan_counter", f"SCANNED: {scan_count} / {file_count}")
        app.window.update()

        for file in threats:
            virustotal.scan_file(file)
            scan_count += 1
            app.set("scan_counter", f"SCANNED: {scan_count} / {file_count}")
            app.window.update()

    # Remove safe files
    for file in list(threats):
        if not file.clamav_detected and not file.vt_detected:
            del threats[file]

# Called when an individual threat is marked as safe/accepted; file is kept
def accept_threat(app, threat):
    pass

# Called when an individual threat should be deleted off the system
def remove_threat(app, threat):
    pass

# Called when the location to an individual threat should be opened via the file explorer
def locate_threat(app, threat):
    pass