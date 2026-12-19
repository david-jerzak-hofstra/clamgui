"""Functional UI tests for clamgui, following the minui testing style.

Run it with:  uv run test_clamgui.py

It runs slowly on purpose so you can watch the window and see each action:

    uv run test_clamgui.py              # watch it, ~0.4s per step
    uv run test_clamgui.py --delay 1    # slower still
    uv run test_clamgui.py --fast       # no pauses, for CI

A window opens while this runs. That is normal - tkinter needs a real window to
lay widgets out. Do not touch it; it closes itself at the end.
"""

import atexit
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

# Prevent ClamAV() from invoking freshclam while the scanner module is imported.
from clamgui.scanner.clamav import ClamAV

with patch.object(ClamAV, "update_database", lambda self: None):
    from clamgui.app import create_app
    from clamgui.scanner import scanner
    from clamgui.scanner.scan_type import ScanType
    from clamgui.screen import home

from minui.testing import (
    click,
    click_in_row,
    launch,
    rows_of,
    run_tests,
    set_text,
    text_of,
    toggle,
    visible,
)

# Isolated temporary workspace used by all tests (never touches real user files).
_tmp = tempfile.TemporaryDirectory()
atexit.register(_tmp.cleanup)
TMP_DIR = Path(_tmp.name).resolve()

CLEAN_FILE = TMP_DIR / "clean.txt"
CLEAN_FILE.write_text("safe content", encoding="utf-8")

INFECTED_FILE = TMP_DIR / "infected.txt"
INFECTED_FILE.write_text("mock threat content", encoding="utf-8")

SECOND_THREAT = TMP_DIR / "infected_two.txt"
SECOND_THREAT.write_text("second mock threat content", encoding="utf-8")

FAKE_CLAMSCAN = TMP_DIR / "fake_clamscan"
FAKE_CLAMSCAN.write_text("", encoding="utf-8")

SCROLL_FILES = [TMP_DIR / f"scroll_{i}.txt" for i in range(8)]
for _scroll_file in SCROLL_FILES:
    _scroll_file.write_text("scroll test content", encoding="utf-8")

SCAN_FOLDER = TMP_DIR / "folder"
NESTED_FOLDER = SCAN_FOLDER / "nested"
NESTED_FOLDER.mkdir(parents=True, exist_ok=True)
NESTED_THREAT = NESTED_FOLDER / "nested_bad.txt"
NESTED_THREAT.write_text("mock nested threat", encoding="utf-8")


def start():
    """Open the real clamgui app with isolated state."""
    home.files_to_scan.clear()
    scanner.threats.clear()
    scanner.scan_type = ScanType.CLAMAV
    return launch(create_app())


def test_initial_home_screen(app):
    """Requirement: Display the Home screen on launch with an empty scan list and ClamAV selected."""
    assert app.current_screen == "Home"
    assert rows_of(app, "files_to_scan") == 0
    assert app.get("clamav_checkbox") is True
    assert app.get("virustotal_checkbox") is False
    assert app.get("both_checkbox") is False


def test_add_file(app):
    """Requirement: Add a file to the scan list."""
    with patch("clamgui.screen.home.fd.askopenfilename", return_value=str(CLEAN_FILE)):
        click(app, "add_file_btn")

    assert rows_of(app, "files_to_scan") == 1
    assert text_of(app, "files_to_scan[0].label") == str(CLEAN_FILE)


def test_add_duplicate_file_ignored(app):
    """Requirement: Prevent adding a duplicate file to the scan list."""
    before = rows_of(app, "files_to_scan")
    with patch("clamgui.screen.home.fd.askopenfilename", return_value=str(CLEAN_FILE)):
        click(app, "add_file_btn")

    assert rows_of(app, "files_to_scan") == before


def test_add_folder(app):
    """Requirement: Add a folder to the scan list."""
    with patch("clamgui.screen.home.fd.askdirectory", return_value=str(SCAN_FOLDER)):
        click(app, "add_folder_btn")

    assert rows_of(app, "files_to_scan") == 2
    assert text_of(app, "files_to_scan[1].label") == str(SCAN_FOLDER)


def test_cancel_file_and_folder_dialogs(app):
    """Requirement: Leave the scan list unchanged when file or folder dialogs are cancelled."""
    before = rows_of(app, "files_to_scan")
    with patch("clamgui.screen.home.fd.askopenfilename", return_value=""):
        click(app, "add_file_btn")
    with patch("clamgui.screen.home.fd.askdirectory", return_value=""):
        click(app, "add_folder_btn")

    assert rows_of(app, "files_to_scan") == before


def test_remove_single_file(app):
    """Requirement: Remove an individual file or folder from the scan list."""
    click_in_row(app, "files_to_scan", 0, "remove_file")

    assert rows_of(app, "files_to_scan") == 1
    assert text_of(app, "files_to_scan[0].label") == str(SCAN_FOLDER)


def test_clear_all_files(app):
    """Requirement: Clear all selected files and folders from the scan list."""
    click(app, "clear_all_btn")

    assert rows_of(app, "files_to_scan") == 0
    assert len(home.files_to_scan) == 0


def test_select_scanner_mode(app):
    """Requirement: Switch exclusively between ClamAV, VirusTotal, and Both scan modes."""
    toggle(app, "virustotal_checkbox")
    assert scanner.scan_type == ScanType.VIRUSTOTAL
    assert app.get("clamav_checkbox") is False
    assert app.get("virustotal_checkbox") is True
    assert app.get("both_checkbox") is False

    toggle(app, "both_checkbox")
    assert scanner.scan_type == ScanType.BOTH
    assert app.get("clamav_checkbox") is False
    assert app.get("virustotal_checkbox") is False
    assert app.get("both_checkbox") is True

    toggle(app, "clamav_checkbox")
    assert scanner.scan_type == ScanType.CLAMAV
    assert app.get("clamav_checkbox") is True
    assert app.get("virustotal_checkbox") is False
    assert app.get("both_checkbox") is False


def test_scan_empty_list_ignored(app):
    """Requirement: Do not start a scan when no files or folders are selected."""
    click(app, "scan_btn")

    assert app.current_screen == "Home"


def test_open_and_close_settings(app):
    """Requirement: Open the Settings screen with current values and return to the Home screen."""
    expected_path = Path(scanner.clamav.get_clamscan_path()).resolve()
    click(app, "settings_btn")

    assert app.current_screen == "Settings"
    assert Path(text_of(app, "clamscan_path")).resolve() == expected_path
    assert text_of(app, "clamav_sigs") == scanner.clamav.get_database_stats()[0]
    assert text_of(app, "clamav_update_dt") == scanner.clamav.get_database_stats()[1]

    click(app, "settings_home_btn")
    assert app.current_screen == "Home"


def test_update_clamav_database(app):
    """Requirement: Update the ClamAV database from Settings and refresh displayed stats."""
    click(app, "settings_btn")

    def fake_update():
        scanner.clamav._database_stats = ["3500000 Signatures", "Fri Dec 18 22:00:00 2026"]

    with patch.object(scanner.clamav, "update_database", side_effect=fake_update):
        click(app, "update_db_btn")

    assert text_of(app, "clamav_sigs") == "3500000 Signatures"
    assert text_of(app, "clamav_update_dt") == "Fri Dec 18 22:00:00 2026"


def test_set_virustotal_api_key_length_check(app):
    """Requirement: Only validate a VirusTotal API key once it is exactly 64 characters long."""
    with patch.object(scanner.virustotal, "set_api_key") as mock_set_key:
        set_text(app, "virustotal_api_key", "too-short-key")
        mock_set_key.assert_not_called()

        # Simulate pasting an over-length key directly so typing does not pass through length 64.
        app.set("virustotal_api_key", "a" * 65)
        mock_set_key.assert_not_called()

        valid_length_key = "a" * 64
        set_text(app, "virustotal_api_key", valid_length_key)
        mock_set_key.assert_called_once_with(valid_length_key)


def test_set_clamscan_path_accepts_valid(app):
    """Requirement: Accept a valid clamscan executable path in Settings."""
    original_path = scanner.clamav.get_clamscan_path()
    fake_help = SimpleNamespace(
        stdout=(
            "Clam AntiVirus: Scanner\n"
            "By The ClamAV Team: https://www.clamav.net/about.html#credits"
        )
    )
    with patch("clamgui.scanner.clamav.subprocess.run", return_value=fake_help):
        set_text(app, "clamscan_path", str(FAKE_CLAMSCAN))

    assert scanner.clamav.get_clamscan_path() == str(FAKE_CLAMSCAN)
    scanner.clamav._clamscan_path = original_path


def test_set_clamscan_path_rejects_invalid(app):
    """Requirement: Reject an invalid or non-existent clamscan executable path."""
    original_path = scanner.clamav.get_clamscan_path()
    set_text(app, "clamscan_path", str(TMP_DIR / "does_not_exist_clamscan"))

    assert scanner.clamav.get_clamscan_path() == original_path

    click(app, "settings_home_btn")
    assert app.current_screen == "Home"


def test_scan_clean_files_no_threats(app):
    """Requirement: Scan clean files and report 'NO THREATS FOUND' on the Threats screen."""
    with patch("clamgui.screen.home.fd.askopenfilename", return_value=str(CLEAN_FILE)):
        click(app, "add_file_btn")

    def fake_clean_scan(file_reports):
        for report in file_reports:
            report.clamav_detected = False
            report.clamav_result = "SAFE"

    with patch.object(scanner.clamav, "scan_files", side_effect=fake_clean_scan):
        click(app, "scan_btn")

    assert app.current_screen == "Threats"
    assert rows_of(app, "threats_detected_list") == 0
    assert text_of(app, "scan_counter") == "NO THREATS FOUND"

    click(app, "threats_home_btn")
    assert app.current_screen == "Home"


def test_scan_detects_threats_and_keep(app):
    """Requirement: Display detected threats and allow keeping a flagged file on disk."""
    with patch("clamgui.screen.home.fd.askopenfilename", return_value=str(INFECTED_FILE)):
        click(app, "add_file_btn")

    def fake_threat_scan(file_reports):
        for report in file_reports:
            report.clamav_detected = True
            report.clamav_result = "UNSAFE"

    with patch.object(scanner.clamav, "scan_files", side_effect=fake_threat_scan):
        click(app, "scan_btn")

    assert app.current_screen == "Threats"
    assert rows_of(app, "threats_detected_list") == 1
    assert text_of(app, "scan_counter") == "THREATS FOUND: 1 / 1"
    assert text_of(app, "threats_detected_list[0].path_label") == str(INFECTED_FILE)
    assert text_of(app, "threats_detected_list[0].clamav_score") == "ClamAV: UNSAFE"

    click_in_row(app, "threats_detected_list", 0, "keep_threat")

    assert rows_of(app, "threats_detected_list") == 0
    assert text_of(app, "scan_counter") == "ALL THREATS HANDLED"
    assert INFECTED_FILE.exists(), "Keep should leave the file on disk"

    click(app, "threats_home_btn")
    assert app.current_screen == "Home"


def test_scan_folder_recursively_and_remove_threat(app):
    """Requirement: Scan files inside a folder recursively and allow deleting a detected threat."""
    with patch("clamgui.screen.home.fd.askdirectory", return_value=str(SCAN_FOLDER)):
        click(app, "add_folder_btn")

    def fake_folder_scan(file_reports):
        for report in file_reports:
            report.clamav_detected = True
            report.clamav_result = "UNSAFE"

    with patch.object(scanner.clamav, "scan_files", side_effect=fake_folder_scan):
        click(app, "scan_btn")

    assert app.current_screen == "Threats"
    assert rows_of(app, "threats_detected_list") == 1
    assert text_of(app, "threats_detected_list[0].path_label") == str(NESTED_THREAT)

    click_in_row(app, "threats_detected_list", 0, "remove_threat")

    assert rows_of(app, "threats_detected_list") == 0
    assert text_of(app, "scan_counter") == "ALL THREATS HANDLED"
    assert not NESTED_THREAT.exists(), "Remove should delete the threat file from disk"

    click(app, "threats_home_btn")
    assert app.current_screen == "Home"


def test_locate_threat_and_return_home_clears_list(app):
    """Requirement: Reveal a threat in the file manager and clear the threats list when returning Home."""
    with patch("clamgui.screen.home.fd.askopenfilename", return_value=str(INFECTED_FILE)):
        click(app, "add_file_btn")

    def fake_threat_scan(file_reports):
        for report in file_reports:
            report.clamav_detected = True
            report.clamav_result = "UNSAFE"

    with patch.object(scanner.clamav, "scan_files", side_effect=fake_threat_scan):
        click(app, "scan_btn")

    with (
        patch("clamgui.screen.threats.subprocess.Popen") as mock_popen,
        patch("clamgui.screen.threats.subprocess.run") as mock_run,
    ):
        click_in_row(app, "threats_detected_list", 0, "locate_threat")
        assert mock_popen.called or mock_run.called, "Locate should invoke the OS file manager"

    click(app, "threats_home_btn")
    assert app.current_screen == "Home"
    assert rows_of(app, "threats_detected_list") == 0
    assert not visible(app, "scan_counter")


def test_scan_with_virustotal_only(app):
    """Requirement: Scan files using only VirusTotal and mark ClamAV results as IGNORED."""
    toggle(app, "virustotal_checkbox")
    with patch("clamgui.screen.home.fd.askopenfilename", return_value=str(INFECTED_FILE)):
        click(app, "add_file_btn")

    def fake_vt_scan(file_report):
        file_report.vt_detected = True
        file_report.vt_result = "5/70"

    with (
        patch.object(scanner.clamav, "scan_files") as mock_clamav_scan,
        patch.object(scanner.virustotal, "scan_file", side_effect=fake_vt_scan) as mock_vt_scan,
    ):
        click(app, "scan_btn")
        mock_clamav_scan.assert_not_called()
        mock_vt_scan.assert_called_once()

    assert app.current_screen == "Threats"
    assert rows_of(app, "threats_detected_list") == 1
    assert text_of(app, "scan_counter") == "THREATS FOUND: 1 / 1"
    assert text_of(app, "threats_detected_list[0].clamav_score") == "ClamAV: IGNORED"
    assert text_of(app, "threats_detected_list[0].virustotal_score") == "VirusTotal: 5/70"

    click(app, "threats_home_btn")
    assert app.current_screen == "Home"


def test_scan_with_both_scanners(app):
    """Requirement: Scan files using both ClamAV and VirusTotal and report combined results."""
    toggle(app, "both_checkbox")
    with patch("clamgui.screen.home.fd.askopenfilename", return_value=str(INFECTED_FILE)):
        click(app, "add_file_btn")

    def fake_clamav_scan(file_reports):
        for report in file_reports:
            report.clamav_detected = False
            report.clamav_result = "SAFE"

    def fake_vt_scan(file_report):
        file_report.vt_detected = True
        file_report.vt_result = "3/70"

    with (
        patch.object(scanner.clamav, "scan_files", side_effect=fake_clamav_scan) as mock_clamav_scan,
        patch.object(scanner.virustotal, "scan_file", side_effect=fake_vt_scan) as mock_vt_scan,
    ):
        click(app, "scan_btn")
        mock_clamav_scan.assert_called_once()
        mock_vt_scan.assert_called_once()

    assert app.current_screen == "Threats"
    assert rows_of(app, "threats_detected_list") == 1
    assert text_of(app, "scan_counter") == "THREATS FOUND: 1 / 1"
    assert text_of(app, "threats_detected_list[0].clamav_score") == "ClamAV: SAFE"
    assert text_of(app, "threats_detected_list[0].virustotal_score") == "VirusTotal: 3/70"

    click(app, "threats_home_btn")
    assert app.current_screen == "Home"


def test_scan_multiple_files_mixed_and_partial_handling(app):
    """Requirement: Report accurate threat counts across mixed results and update the count as threats are handled."""
    toggle(app, "clamav_checkbox")
    for path in (CLEAN_FILE, INFECTED_FILE, SECOND_THREAT):
        with patch("clamgui.screen.home.fd.askopenfilename", return_value=str(path)):
            click(app, "add_file_btn")

    def fake_mixed_scan(file_reports):
        for report in file_reports:
            if report.get_path() == str(CLEAN_FILE):
                report.clamav_detected = False
                report.clamav_result = "SAFE"
            else:
                report.clamav_detected = True
                report.clamav_result = "UNSAFE"

    with patch.object(scanner.clamav, "scan_files", side_effect=fake_mixed_scan):
        click(app, "scan_btn")

    assert app.current_screen == "Threats"
    assert rows_of(app, "threats_detected_list") == 2
    assert text_of(app, "scan_counter") == "THREATS FOUND: 2 / 3"

    click_in_row(app, "threats_detected_list", 0, "keep_threat")
    assert rows_of(app, "threats_detected_list") == 1
    assert text_of(app, "scan_counter") == "THREATS FOUND: 1 / 3"

    click_in_row(app, "threats_detected_list", 0, "keep_threat")
    assert rows_of(app, "threats_detected_list") == 0
    assert text_of(app, "scan_counter") == "ALL THREATS HANDLED"

    click(app, "threats_home_btn")
    assert app.current_screen == "Home"


def test_failed_scan_reported_as_threat(app):
    """Requirement: Display files that fail to scan as threats with a FAILED result."""
    with patch("clamgui.screen.home.fd.askopenfilename", return_value=str(CLEAN_FILE)):
        click(app, "add_file_btn")

    with patch("clamgui.scanner.clamav.subprocess.run", side_effect=OSError("clamscan missing")):
        click(app, "scan_btn")

    assert app.current_screen == "Threats"
    assert rows_of(app, "threats_detected_list") == 1
    assert text_of(app, "scan_counter") == "THREATS FOUND: 1 / 1"
    assert text_of(app, "threats_detected_list[0].clamav_score") == "ClamAV: FAILED"

    click(app, "threats_home_btn")
    assert app.current_screen == "Home"


def test_files_list_scrolls_when_many_files_added(app):
    """Requirement: Allow scrolling the selected files list when it exceeds the viewport height."""
    scroll_el = None

    def find_scroll(element):
        nonlocal scroll_el
        if scroll_el is not None:
            return
        if any(getattr(child, "id", None) == "files_to_scan" for child in element.children):
            scroll_el = element
            return
        for child in element.children:
            find_scroll(child)

    for root in app.roots:
        find_scroll(root)
    assert scroll_el is not None, "files_to_scan should be inside a <Scroll> element"

    viewport = scroll_el.canvas.winfo_height()
    for path in SCROLL_FILES:
        with patch("clamgui.screen.home.fd.askopenfilename", return_value=str(path)):
            click(app, "add_file_btn")

    content = scroll_el.inner.winfo_height()
    assert content > viewport, f"content ({content}px) should outgrow the {viewport}px viewport"

    scroll_el.scroll_to_bottom()
    app.window.update()
    assert scroll_el.canvas.yview()[0] > 0, "the view should have moved down"

    scroll_el.scroll_to_top()
    app.window.update()
    assert scroll_el.canvas.yview()[0] == 0, "the view should be back at the top"

    click(app, "clear_all_btn")
    assert rows_of(app, "files_to_scan") == 0


if __name__ == "__main__":
    sys.exit(run_tests(setup=start))
