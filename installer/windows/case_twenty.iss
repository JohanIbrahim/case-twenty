; Inno Setup script: builds CaseTwenty-Setup-<version>.exe from build\pyinstaller\CaseTwenty
; Compile: iscc /DAppVersion=1.0.0 installer\windows\case_twenty.iss   (installer\build_windows.ps1 does this)

#define AppName "Case Twenty"
#define AppExe "CaseTwenty.exe"
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
; Never change AppId: updates install over the old version and keep the player's data
AppId={{6F3C9A12-4B7E-4E21-9D5A-C20CA5E20020}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Case Twenty
DefaultDirName={autopf}\Case Twenty
DefaultGroupName=Case Twenty
DisableProgramGroupPage=yes
OutputDir=..\..\dist
OutputBaseFilename=CaseTwenty-Setup-{#AppVersion}
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; Install for the current user: no administrator password needed
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
CloseApplications=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"

[Files]
Source: "..\..\build\pyinstaller\CaseTwenty\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Start {#AppName} now"; Flags: nowait postinstall skipifsilent

[Code]
// The player's data (accounts, scores, settings with their OpenAI key) lives in %APPDATA%\CaseTwenty,
// outside the install folder, so updates keep it. On uninstall we ask; the default answer is No.
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
  begin
    if SuppressibleMsgBox('Also remove my data?' + #13#10#13#10 +
        'This deletes your Case Twenty accounts, scores and settings (including your saved OpenAI key) from this computer.',
        mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES then
      DelTree(ExpandConstant('{userappdata}\CaseTwenty'), True, True, True);
  end;
end;
