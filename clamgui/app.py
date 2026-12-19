from pathlib import Path

from clamgui.scanner import scanner
from clamgui.screen import home, settings, threats
from minui import App
from clamgui.minui_patches import apply_minui_patches

UI_FILE = Path(__file__).with_name("ui.xml")


# Called when the "Home" button is pressed; utilized by multiple screens
def home_selected(app):
    app.show_screen("Home")
    app.element("threats_detected_list").set_items([])

def create_app():
    apply_minui_patches()
    app = App.from_file(
        UI_FILE,
        handlers={
            # Home Screen
            "remove_file_to_scan": home.remove_file_to_scan,
            "add_file": home.add_file,
            "add_folder": home.add_folder,
            "clear_files_to_scan": home.clear_files_to_scan,
            "clamav_selected": home.clamav_selected,
            "virustotal_selected": home.virustotal_selected,
            "both_selected": home.both_selected,
            "scan_files": home.scan_files,
            "open_settings": home.open_settings,

            # Settings Screen
            "on_clamscan_path_typed": settings.on_clamscan_path_typed,
            "update_clamav_database": settings.update_clamav_database,
            "on_virustotal_api_key_typed": settings.on_virustotal_api_key_typed,

            # Threats Screen
            "accept_threat": threats.accept_threat,
            "remove_threat": threats.remove_threat,
            "locate_threat": threats.locate_threat,

            # Global
            "home_selected": home_selected
        },
        data={
            # Home Screen
            "files_to_scan": [],

            # Threats Screen
            "threats_detected_list": []
        }
    )
    app.show_screen("Home")
    return app

def main():
    app = create_app()
    scanner.load()
    scanner.clamav.update_database()
    app.run()
    scanner.save()
    scanner.virustotal.close()
