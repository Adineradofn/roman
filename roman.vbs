Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")

root = fso.GetParentFolderName(WScript.ScriptFullName)
pyw = root & "\.venv\Scripts\pythonw.exe"
py  = root & "\.venv\Scripts\python.exe"
gui = root & "\scripts\gui_web.py"

iconIco = root & "\assets\roman.ico"
legacyIco = root & "\roman.ico"
If (Not fso.FileExists(iconIco)) And fso.FileExists(legacyIco) Then
  iconIco = legacyIco
End If

If Not fso.FileExists(gui) Then
  MsgBox "scripts\gui_web.py tidak ditemukan.", 16, "Roman"
  WScript.Quit 1
End If

If fso.FileExists(pyw) Then
  cmd = """" & pyw & """ """ & gui & """"
ElseIf fso.FileExists(py) Then
  cmd = """" & py & """ """ & gui & """"
Else
  MsgBox "Python venv tidak ditemukan." & vbCrLf & "Jalankan setup.bat dulu.", 16, "Roman"
  WScript.Quit 1
End If

shell.CurrentDirectory = root
If fso.FileExists(iconIco) Then
  Set lnk = shell.CreateShortcut(root & "\Roman.lnk")
  If fso.FileExists(pyw) Then
    lnk.TargetPath = pyw
  Else
    lnk.TargetPath = py
  End If
  lnk.Arguments = """" & gui & """"
  lnk.WorkingDirectory = root
  lnk.IconLocation = iconIco & ",0"
  lnk.Description = "Roman - Valorant Clip Pipeline"
  lnk.Save
End If
shell.Run cmd, 0, False
