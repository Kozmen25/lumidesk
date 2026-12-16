; LumiDesk Inno Setup Kurulum Sihirbazı Şablonu (İsteğe bağlı)
; Inno Setup 6 ile açıp Compile ederek LumiDesk_Setup.exe üretebilirsiniz.

[Setup]
AppName=LumiDesk
AppVersion=2.0.0
AppPublisher=LumiDesk Studio
DefaultDirName={autopf}\LumiDesk
DefaultGroupName=LumiDesk
OutputDir=dist
OutputBaseFilename=LumiDesk_Setup_v2.0
SetupIconFile=lumidesk\assets\lumidesk_icon.ico
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Masaüstüne kısayol oluştur"; GroupDescription: "Ek görevler:"

[Files]
Source: "dist\LumiDesk.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\LumiDesk"; Filename: "{app}\LumiDesk.exe"
Name: "{autodesktop}\LumiDesk"; Filename: "{app}\LumiDesk.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\LumiDesk.exe"; Description: "LumiDesk'i şimdi başlat"; Flags: nowait postinstall skipifsilent
