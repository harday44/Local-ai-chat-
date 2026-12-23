import os
import stat
import subprocess
import sys

APP_DIR = os.path.dirname(os.path.abspath(__file__))
LAUNCHER = os.path.join(APP_DIR, "launcher.py")
ICON_ICO = os.path.join(APP_DIR, "icon.ico")
ICON_PNG = os.path.join(APP_DIR, "icon.png")


def install_windows():
    pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    target = pythonw if os.path.exists(pythonw) else sys.executable
    ps = (
        "$WshShell = New-Object -ComObject WScript.Shell; "
        "$desktop = [Environment]::GetFolderPath('Desktop'); "
        "$programs = [Environment]::GetFolderPath('Programs'); "
        "foreach ($dir in @($desktop, $programs)) { "
        "  $path = Join-Path $dir 'Local AI Chat.lnk'; "
        "  $lnk = $WshShell.CreateShortcut($path); "
        f"  $lnk.TargetPath = '{target}'; "
        f"  $lnk.Arguments = '\"{LAUNCHER}\"'; "
        f"  $lnk.WorkingDirectory = '{APP_DIR}'; "
        f"  $lnk.IconLocation = '{ICON_ICO},0'; "
        "  $lnk.Hotkey = 'Ctrl+Alt+L'; "
        "  $lnk.Description = 'Launch Local AI Chat'; "
        "  $lnk.Save(); "
        "  Write-Output ('Created: ' + $path); "
        "}"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)


def install_linux():
    apps_dir = os.path.expanduser("~/.local/share/applications")
    desktop_dir = os.path.expanduser("~/Desktop")
    os.makedirs(apps_dir, exist_ok=True)

    desktop_entry = (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=Local AI Chat\n"
        "Comment=Private ChatGPT-style UI for local LLMs\n"
        f"Exec={sys.executable} \"{LAUNCHER}\"\n"
        f"Path={APP_DIR}\n"
        f"Icon={ICON_PNG}\n"
        "Terminal=false\n"
        "Categories=Utility;Development;\n"
    )

    targets = [os.path.join(apps_dir, "local-ai-chat.desktop")]
    if os.path.isdir(desktop_dir):
        targets.append(os.path.join(desktop_dir, "local-ai-chat.desktop"))

    for path in targets:
        with open(path, "w", encoding="utf-8") as f:
            f.write(desktop_entry)
        os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        print("Created:", path)


def install_macos():
    desktop_dir = os.path.expanduser("~/Desktop")
    os.makedirs(desktop_dir, exist_ok=True)
    cmd_path = os.path.join(desktop_dir, "Local AI Chat.command")
    script = (
        "#!/bin/bash\n"
        f"cd \"{APP_DIR}\"\n"
        f"\"{sys.executable}\" \"{LAUNCHER}\" &\n"
    )
    with open(cmd_path, "w", encoding="utf-8") as f:
        f.write(script)
    os.chmod(cmd_path, os.stat(cmd_path).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    print("Created:", cmd_path)


def main():
    if sys.platform == "win32":
        install_windows()
    elif sys.platform == "darwin":
        install_macos()
    else:
        install_linux()
    print("\nDone! You can now launch Local AI Chat from your shortcut/app menu.")


if __name__ == "__main__":
    main()
