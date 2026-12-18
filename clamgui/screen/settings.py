import clamgui.scanner.scanner as scanner


# Called when typing a path for ClamScan into the textbox
def on_clamscan_path_typed(app):
    # FIXME: This will allow any file to be put in, doesn't have to be clamav, so I might have to look into that
    scanner.clamav.set_clamscan_path(app.get("clamscan_path"))

# Called when the "Update" button is pressed
def update_clamav_database(app):
    scanner.clamav.update_database()
    app.set("clamav_sigs", scanner.clamav.get_database_stats()[0])
    app.set("clamav_update_dt", scanner.clamav.get_database_stats()[1])

# Called when typing an API key for VirusTotal into the textbox
def on_virustotal_api_key_typed(app):
    # All API keys are 64 chars, check for that first
    api_key : str = app.get("virustotal_api_key")
    if len(api_key) == 64:
        scanner.virustotal.set_api_key(api_key)