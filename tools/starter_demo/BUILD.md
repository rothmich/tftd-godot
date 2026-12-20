# Windows starter demo

Build the project DLL with CMake and run the Godot 4.6.3 editor import once to generate the script class cache. Generate the terrain and item models in cache as described in the project README.

Copy this tools directory to an empty working folder. Put the official Windows x64 release export template there as windows_release_x86_64.exe, with the matching Godot-LICENSE.txt, Godot-COPYRIGHT.txt and Godot-cpp-LICENSE.md notices. From the working folder run the following in PowerShell, supplying your checkout path.

    python stage.py C:/path/to/checkout
    python zip.py
    ./installer.ps1 -Output "$PWD/Triton-Recovery-Setup.exe"

For an unattended smoke test, use the installer's --extract argument with an empty destination and the original TFD path, then run game/Triton.exe with game as its working directory. The interactive setup also offers a Start menu shortcut. Original game data, save files and development binaries are excluded.
