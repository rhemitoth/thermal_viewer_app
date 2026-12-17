; Inno Setup script - builds ThermalImageViewer-Setup.exe
[Setup]
AppName=Thermal Image Viewer
AppVersion=1.0
AppPublisher=Rhemi Toth
DefaultDirName={autopf}\Thermal Image Viewer
DefaultGroupName=Thermal Image Viewer
OutputDir=installer_output
OutputBaseFilename=ThermalImageViewer-Setup
Compression=lzma
SolidCompression=yes
PrivilegesRequired=lowest
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes

[Files]
Source: "dist\ThermalImageViewer\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\Thermal Image Viewer"; Filename: "{app}\ThermalImageViewer.exe"
Name: "{autodesktop}\Thermal Image Viewer"; Filename: "{app}\ThermalImageViewer.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: checkedonce

[Run]
Filename: "{app}\ThermalImageViewer.exe"; Description: "Launch Thermal Image Viewer"; Flags: nowait postinstall skipifsilent
