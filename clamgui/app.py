from pathlib import Path

from clamgui.screen import home
from minui import App
from clamgui.minui_patches import apply_minui_patches

UI_FILE = Path(__file__).with_name("ui.xml")


def on_clamscan_path_typed(app):
    pass

def update_clamav_database(app):
    pass

def on_virustotal_api_key_typed(app):
    pass

def home_selected(app):
    app.show_screen("Home")

def accept_threat(app, threat):
    pass

def remove_threat(app, threat):
    pass

def locate_threat(app, threat):
    pass

def main():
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

            "on_clamscan_path_typed": on_clamscan_path_typed,
            "update_clamav_database": update_clamav_database,
            "on_virustotal_api_key_typed": on_virustotal_api_key_typed,
            "home_selected": home_selected,
            "accept_threat": accept_threat,
            "remove_threat": remove_threat,
            "locate_threat": locate_threat
        },
        data={
            # Home Screen
            "files_to_scan": [
                {"path": "/home/user/Downloads/virus.pdf"},
                {"path": "/home/user/My-Personal-Directory/"}
            ],

            # Threats Screen
            "threats_detected_list": [
                {"path": "/home/user/Downloads/virus.pdf", "clamav_detected": "Unsafe", "virustotal_score": "44/63"},
                {"path": "/home/user/My-Personal-Directory/another-virus.pdf", "clamav_detected": "Unsafe", "virustotal_score": "55/63"}
            ]
        }
    )
    app.show_screen("Home")
    app.run()
