; Inno Setup Script for ApexLab Diagnostics (Offline Windows 7 SP1+ Installer)
;
; Prerequisites before compiling with Inno Setup Compiler (ISCC.exe):
;   1. Run `python build_exe.py` inside venv_win7 to produce dist\ApexLab_Diagnostics\
;   2. Place the Microsoft Visual C++ 2015-2022 Redistributable (x64) offline
;      installer at:  redist\vc_redist.x64.exe
;      (Ensure it is a Windows 7 SP1 compatible build, e.g. 14.3x / KB2999226 UCRT.)
;   3. Open this script in Inno Setup Compiler (6.x) and click Compile, or run:
;      "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer.iss

#define MyAppName "ApexLab Diagnostics"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Clinical Diagnostics Systems"
#define MyAppDirName "ApexLab_Diagnostics"
#define MyAppExeName "ApexLab_Diagnostics.exe"
#define VCRedistFile "vc_redist.x64.exe"

[Setup]
AppId={{D37F2894-1E4C-4D2A-98C3-B56184C0F76A}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=dist\installer
OutputBaseFilename=ApexLab_Diagnostics_Setup_v{#MyAppVersion}
SetupIconFile=assets\app_icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64
MinVersion=6.1sp1

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
; Bundle entire PyInstaller --onedir output folder
Source: "dist\{#MyAppDirName}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

; Bundle offline VC++ Redistributable installer (only extracted when missing)
Source: "redist\{#VCRedistFile}"; DestDir: "{tmp}"; Flags: deleteafterinstall; Check: NeedsVCRedist

[Icons]
; Start Menu shortcut
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\{#MyAppExeName}"
; Desktop shortcut (enabled by default for one-click install)
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
; Silently install VC++ Redistributable if not already present on the target PC
Filename: "{tmp}\{#VCRedistFile}"; Parameters: "/install /quiet /norestart"; StatusMsg: "Installing Microsoft Visual C++ Redistributable..."; Flags: waituntilterminated; Check: NeedsVCRedist

; Offer to launch ApexLab Diagnostics immediately after installation
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[Code]
function NeedsVCRedist: Boolean;
var
  Installed: Cardinal;
begin
  Result := True;
  if RegQueryDWordValue(HKLM64, 'SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64', 'Installed', Installed) then
  begin
    if Installed = 1 then
      Result := False;
  end
  else if RegQueryDWordValue(HKLM, 'SOFTWARE\WOW6432Node\Microsoft\VisualStudio\14.0\VC\Runtimes\x64', 'Installed', Installed) then
  begin
    if Installed = 1 then
      Result := False;
  end;
end;
