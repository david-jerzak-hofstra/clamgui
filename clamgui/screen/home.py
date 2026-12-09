# Called when selecting the remove button for each individually selected file/folder
def remove_file_to_scan(app, file):
    pass

# Called when pressing the "Add File" button
def add_file(app):
    pass

# Called when pressing the "Add Folder" button
def add_folder(app):
    pass

# Called when pressing the "Clear All" button
def clear_files_to_scan(app):
    pass

# Called when selecting ClamAV for virus scanning
def clamav_selected(app):
    app.set("clamav_checkbox", True)
    app.set("virustotal_checkbox", False)
    app.set("both_checkbox", False)

# Called when selecting VirusTotal for virus scanning
def virustotal_selected(app):
    app.set("clamav_checkbox", False)
    app.set("virustotal_checkbox", True)
    app.set("both_checkbox", False)

# Called when selecting both ClamAV and VirusTotal for virus scanning
def both_selected(app):
    app.set("clamav_checkbox", False)
    app.set("virustotal_checkbox", False)
    app.set("both_checkbox", True)

# Called when pressing the "Scan" button
def scan_files(app):
    app.show_screen("Threats")

# Called when pressing the "Settings" button
def open_settings(app):
    app.show_screen("Settings")