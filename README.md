# clamgui

A GUI for [clamav](https://www.clamav.net/) and [virustotal](https://www.virustotal.com/).

Provide the files and folders you want to scan and clamgui determines if it is a threat to your system.

## Running It

You must [install uv](https://docs.astral.sh/uv/getting-started/installation/) and use Python 3.11 or newer to run the project.

You must install ClamAV:

* On Windows, [download and run the installer](https://www.clamav.net/downloads#collapseWindowsproduction).
* On macOS, [install Homebrew](https://brew.sh/) and run `brew install clamav`.
* On Linux, [use your package manager](https://docs.clamav.net/manual/Installing/Packages.html).

You must also configure `freshclam`:

* On Windows, copy `conf_examples\freshclam.conf.sample` to `freshclam.conf` in the ClamAV installation directory and
comment out the `Example` line (add `#` in front of it) or remove it.
* On macOS, go to `$(brew --prefix)/etc/clamav/`, copy `freshclam.conf.sample` to `freshclam.conf`, and comment out or
remove the `Example` line.
* On Linux, `freshclam` is usually preconfigured by the package manager and often managed by a `clamav-freshclam`
service.

If `freshclam` is not managed by a background service (as is the case by default on Windows and macOS), you **must** run
`freshclam` once to verify your setup and download the initial virus signature database. After that, clamgui
automatically checks for database updates on startup.

Start the GUI by calling:

```bash
uv run main.py
```

## Using It

Before scanning any files, you may want to manually provide a path to your `clamscan` executable, although this step is
automatically handled for you, or an [API key for VirusTotal](https://www.virustotal.com/gui/my-apikey) for cloud
scanning. To do this, select the `Settings` button on the home screen and fill in the information in their designated
text boxes.

In the settings screen, there is also a button to `Update` your local ClamAV database using `freshclam`. You can click
this button to get the latest update, but updates are already handled automatically at startup, so this is optional.

Go back to the home screen by selecting `Home`, you can now select the files and folders that you would like to scan by
pressing on the `Add File` and/or `Add Folder` buttons. If you change your mind about a file/folder you selected, you
can remove it from the list by selecting the `Remove` button beside it; if you want to clear the entire list, press the
`Clear All` button.

Once you have selected your files/folders, choose the scanner you would like to use for them:

* `ClamAV (Local)` : Only scans files using ClamAV; this is fully local and uses your local copy of the ClamAV database,
no cloud scanning; make sure a proper path to your `clamscan` executable was provided in the settings.
* `VirusTotal (Cloud)` : Only scans files using VirusTotal; this uploads and scans the file on the cloud; make sure an
[API key](https://www.virustotal.com/gui/my-apikey) was provided in the settings.
* `Both` : Scans files using both ClamAV and VirusTotal; this is done both locally and on the cloud; make sure your
settings are configured as stated by the previous two bullet points.

With your files/folders and the scanner selected, simply press the `Scan` button to begin the threat scanning process.
This may take some time, so please be patient.

Once scanning is complete, you will receive a message on the bottom of the window, right above the `Home` button. The
message `NO THREATS FOUND` indicates that all your selected files were safe and no threats were detected, as such the
list of threats is empty. The message `THREATS FOUND` indicates that a threat was detected amongst your selected files;
a counter of the amount of threats will be provided to you and the list will populate with the unsafe files. For each
threat in the list, you can:

* `Keep` : This removes the file from the threats list but keeps it on your system.
* `Remove` : This removes the file from the threats list and deletes it from your system.
* `Locate` : This opens your system's file explorer and takes you to the file's location.

You may also notice that files that failed to scan will also appear as threats; this is to make you aware that the file
may not be safe because it was not scanned. This may occur due to an incorrect `clamscan` path, an invalid VirusTotal
API key, reaching VirusTotal usage limits, etc.

Once you are done reviewing the threats list, simply select the `Home` button and you will be taken back to the home
screen. Feel free to repeat the process for any other files/folders you may want to scan now or in the future.

For your convenience, the path to your `clamscan` executable and your VirusTotal API key will be saved in the same
directory as clamgui in a file called `.clamgui`. At startup, clamgui reads this file to fill in your settings.

## Testing It

To run the clamgui test suite with the default 0.4s per step:

```bash
uv run test_clamgui.py
```

To adjust the speed per step:

```bash
# Example:
# uv run test_clamgui.py --delay 1
uv run test_clamgui.py --delay <DELAY_IN_SECONDS>
```

To run with no pauses:

```bash
uv run test_clamgui.py --fast
```

## Explore the Code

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

As for the test suite, you will find all the code for it in one file, [test_clamgui.py](test_clamgui.py).

Finally, all the code for minui is provided under the [ui-framework directory](ui-framework). The code for the framework
was linked to the clamgui codebase by using uv.

## Additional Information

Check out the GitHub repository for my project [here](https://github.com/david-jerzak-hofstra/clamgui).