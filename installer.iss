[Setup]
AppId=WindLab.Experimental
AppName=WindLab
AppVersion=0.7
DefaultDirName={localappdata}\Programs\WindLab
DefaultGroupName=WindLab
PrivilegesRequired=lowest
OutputDir=installer-output
OutputBaseFilename=WindLab_Setup
Compression=lzma2
SolidCompression=yes
ArchitecturesAllowed=x64compatible
[Files]
Source: "dist\WindLab\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
[Icons]
Name: "{group}\WindLab"; Filename: "{app}\WindLab.exe"
Name: "{userdesktop}\WindLab"; Filename: "{app}\WindLab.exe"
[Run]
Filename: "{app}\WindLab.exe"; Description: "Launch WindLab"; Flags: nowait postinstall skipifsilent
