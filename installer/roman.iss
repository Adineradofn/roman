#ifndef AppVersion
  #error Build with installer\build.ps1
#endif

[Setup]
AppId={{6E0B2D3C-5B0E-4E0B-9C57-8A1F6D7E2B94}
AppName=Roman
AppVersion={#AppVersion}
AppVerName=Roman {#AppVersion}
AppPublisher=Adineradofn
AppPublisherURL=https://github.com/Adineradofn/roman
AppSupportURL=https://github.com/Adineradofn/roman/issues
AppUpdatesURL=https://github.com/Adineradofn/roman/releases
VersionInfoVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\Roman
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
RedirectionGuard=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
ExtraDiskSpaceRequired=1100000000
SetupIconFile={#Stage}\app\assets\roman.ico
UninstallDisplayIcon={app}\assets\roman.ico
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
SetupLogging=yes
OutputDir={#OutDir}
OutputBaseFilename=Roman-Setup-{#AppVersion}

[Messages]
WelcomeLabel2=This will install [name/ver] on your computer.%n%nSetup includes Python and downloads the other parts Roman needs (about 200 MB, plus ffmpeg if you don't have it), so keep your internet connection on. It usually takes a few minutes.
FinishedLabel=Roman is installed. The first time you process a video, it also downloads the speech model (about 500 MB).

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[InstallDelete]
Type: filesandordirs; Name: "{app}\python"
Type: files; Name: "{app}\roman.bat"
Type: files; Name: "{app}\roman.vbs"
Type: files; Name: "{app}\Roman.lnk"
Type: files; Name: "{app}\scripts\run_gui.bat"
Type: files; Name: "{app}\scripts\run_gui_silent.vbs"

[Dirs]
Name: "{app}\videos\raw"; Flags: uninsneveruninstall
Name: "{app}\videos\ready"; Flags: uninsneveruninstall
Name: "{app}\videos\final"; Flags: uninsneveruninstall
Name: "{app}\data"; Flags: uninsneveruninstall

[Files]
Source: "{#Stage}\app\*"; DestDir: "{app}"; Excludes: "\setup.bat"; Flags: ignoreversion recursesubdirs
Source: "{#Stage}\app\setup.bat"; DestDir: "{app}"; Attribs: hidden; Flags: ignoreversion
Source: "{#Stage}\python\*"; DestDir: "{app}\python"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Roman"; Filename: "{app}\Roman.exe"; WorkingDir: "{app}"; AppUserModelID: "Roman.ClipPipeline"
Name: "{autodesktop}\Roman"; Filename: "{app}\Roman.exe"; WorkingDir: "{app}"; AppUserModelID: "Roman.ClipPipeline"; Tasks: desktopicon

[Run]
Filename: "{app}\Roman.exe"; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,Roman}"; Flags: nowait postinstall skipifsilent
Filename: "{app}\Roman.exe"; WorkingDir: "{app}"; Flags: nowait; Check: OpenAfterUpdate

[UninstallDelete]
Type: filesandordirs; Name: "{app}\.venv"
Type: filesandordirs; Name: "{app}\python"
Type: filesandordirs; Name: "{app}\scripts\__pycache__"
Type: filesandordirs; Name: "{app}\logs"
Type: files; Name: "{app}\setup-unfinished"

[Code]
var
  PartsPage: TOutputMarqueeProgressWizardPage;
  PartsCode: Integer;

function PartsInstalled: Boolean;
begin
  Result := (PartsCode = 0) or (PartsCode = 2);
end;

function OpenProcess(Access: DWORD; Inherit: BOOL; Id: DWORD): THandle;
external 'OpenProcess@kernel32.dll stdcall';

function WaitForSingleObject(Handle: THandle; Milliseconds: DWORD): DWORD;
external 'WaitForSingleObject@kernel32.dll stdcall';

function CloseHandle(Handle: THandle): BOOL;
external 'CloseHandle@kernel32.dll stdcall';

function OpenAfterUpdate: Boolean;
begin
  Result := ExpandConstant('{param:UPDATE|0}') = '1';
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Handle: THandle;
begin
  Result := '';
  Handle := OpenProcess($100000, False, StrToIntDef(ExpandConstant('{param:WAITPID|0}'), 0));
  if Handle <> 0 then
  begin
    if WaitForSingleObject(Handle, 60000) <> 0 then
      Result := 'Roman is still open. Close it, then update again.';
    CloseHandle(Handle);
    Sleep(1000);
  end;
end;

procedure InitializeWizard;
begin
  PartsPage := CreateOutputMarqueeProgressPage('Downloading what Roman needs', 'This usually takes a few minutes. Windows may ask for permission once.');
end;

procedure ShowOutput(const S: String; const Error, FirstLine: Boolean);
begin
  Log(S);
  if Trim(S) <> '' then
    PartsPage.SetText('Installing Python packages and checking ffmpeg...', Copy(Trim(S), 1, 90));
  PartsPage.Animate;
end;

function HasWebView2: Boolean;
var
  Version, Key: String;
begin
  Key := 'Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';
  Result := (RegQueryStringValue(HKLM32, 'SOFTWARE\' + Key, 'pv', Version) or RegQueryStringValue(HKCU, 'Software\' + Key, 'pv', Version))
    and (Version <> '') and (Version <> '0.0.0.0');
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep <> ssPostInstall then
    Exit;
  PartsCode := 1;
  PartsPage.SetText('Installing Python packages and checking ffmpeg...', '');
  PartsPage.Show;
  try
    if not ExecAndLogOutput(ExpandConstant('{cmd}'), '/d /c ".\setup.bat /auto"', ExpandConstant('{app}'), SW_HIDE, ewWaitUntilTerminated, PartsCode, @ShowOutput) then
      PartsCode := 1;
  finally
    PartsPage.Hide;
  end;
  if PartsCode <> 0 then
    SuppressibleMsgBox('Some parts of Roman could not be downloaded yet.' + #13#10#13#10 + 'Check your internet connection, then open Roman to try again.', mbInformation, MB_OK, IDOK);
  if not HasWebView2 then
    SuppressibleMsgBox('Roman also needs the Microsoft WebView2 Runtime to show its window. Get it from:' + #13#10#13#10 + 'https://developer.microsoft.com/microsoft-edge/webview2/', mbInformation, MB_OK, IDOK);
end;

function GetCustomSetupExitCode: Integer;
begin
  if PartsInstalled then
    Result := 0
  else
    Result := 20;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Lines: TArrayOfString;
  Note: String;
  I: Integer;
begin
  Note := ExpandConstant('{app}\bin\downloaded-by-roman.txt');
  if (CurUninstallStep <> usUninstall) or not LoadStringsFromFile(Note, Lines) then
    Exit;
  for I := 0 to GetArrayLength(Lines) - 1 do
    if (Lines[I] = 'ffmpeg.exe') or (Lines[I] = 'ffprobe.exe') then
      DeleteFile(ExpandConstant('{app}\bin\') + Lines[I]);
  DeleteFile(Note);
  RemoveDir(ExpandConstant('{app}\bin'));
end;
