# clamgui

A GUI for [clamav](https://www.clamav.net/) and [virustotal](https://www.virustotal.com/).

## Running It

You must [install uv](https://docs.astral.sh/uv/getting-started/installation/) and use Python 3.11 or newer to run the project.

You must also install ClamAV:

* On Windows, [download and run the installer](https://www.clamav.net/downloads#collapseWindowsproduction).
* On MacOS, [install Homebrew](https://brew.sh/) and run `brew install clamav`.
* On Linux, [use your package manager](https://docs.clamav.net/manual/Installing/Packages.html).

Start the GUI by calling:

```bash
uv run main.py
```

## Technical Details

The program is launched via the outermost [main.py](main.py) file, which simply calls the main function in
[app.py](clamgui/app.py) which loads [ui.xml](clamgui/ui.xml) to create the app's GUI layout.

All the code for clamgui, including the [app.py](clamgui/app.py) mentioned above, is under the
[clamgui directory](clamgui). To prevent all the logic from being crammed into one Python file, functions and code
specific to a particular screen are provided under the [screen directory](clamgui/screen); here you will find dedicated
Python files for each screen the app has:

* [home.py](clamgui/screen/home.py) : Code for the home screen which the app initially displays.
* [settings.py](clamgui/screen/settings.py) : Code for the settings screen for the ClamScan path, ClamAV database
updates, and the VirusTotal API key.
* [threats.py](clamgui/screen/threats.py) : Code for the threats screen for a list of all discovered viruses from the
files provided in the home screen.

In the [scanner directory](clamgui/scanner), you will find all the code for the ClamAV and VirusTotal clients, as well
as the [FileReport Data Structure](clamgui/scanner/file_report.py) which is used to store the path and scan results of a
file.

In the [clamgui directory](clamgui), you will also find a file called [minui_patches.py](clamgui/minui_patches.py) which
features any additions, changes, or fixes I made to minui. I made sure not to change minui directly to avoid potential
conflicts and issues with future updates to the framework.

Finally, all the code for minui is provided under the [ui-framework directory](ui-framework). The code for the framework
was linked to the clamgui codebase by using uv.