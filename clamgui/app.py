from pathlib import Path
from minui import App
from clamgui.minui_patches import apply_minui_patches

UI_FILE = Path(__file__).with_name("ui.xml")


def remove_file_to_scan(app, file):
    pass

def add_file(app):
    pass

def add_folder(app):
    pass

def clear_files_to_scan(app):
    pass

def clamav_selected(app):
    app.set("clamav_checkbox", True)
    app.set("virustotal_checkbox", False)
    app.set("both_checkbox", False)

def virustotal_selected(app):
    app.set("clamav_checkbox", False)
    app.set("virustotal_checkbox", True)
    app.set("both_checkbox", False)

def both_selected(app):
    app.set("clamav_checkbox", False)
    app.set("virustotal_checkbox", False)
    app.set("both_checkbox", True)

def scan_files(app):
    app.show_screen("Threats")

def open_settings(app):
    app.show_screen("Settings")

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
            "remove_file_to_scan": remove_file_to_scan,
            "add_file": add_file,
            "add_folder": add_folder,
            "clear_files_to_scan": clear_files_to_scan,
            "clamav_selected": clamav_selected,
            "virustotal_selected": virustotal_selected,
            "both_selected": both_selected,
            "scan_files": scan_files,
            "open_settings": open_settings,
            "on_clamscan_path_typed": on_clamscan_path_typed,
            "update_clamav_database": update_clamav_database,
            "on_virustotal_api_key_typed": on_virustotal_api_key_typed,
            "home_selected": home_selected,
            "accept_threat": accept_threat,
            "remove_threat": remove_threat,
            "locate_threat": locate_threat
        },
        data={
            "files_to_scan": [
                {"path": "/home/user/Downloads/virus.pdf"},
                {"path": "/home/user/My-Personal-Directory/"}
            ],
            "threats_detected_list": [
                {"path": "/home/user/Downloads/virus.pdf", "clamav_detected": "Unsafe", "virustotal_score": "44/63"},
                {"path": "/home/user/My-Personal-Directory/another-virus.pdf", "clamav_detected": "Unsafe", "virustotal_score": "55/63"}
            ]
        }
    )
    app.show_screen("Home")
    app.run()
