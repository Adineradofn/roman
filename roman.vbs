Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")

root = fso.GetParentFolderName(WScript.ScriptFullName)
pyw = root & "\.venv\Scripts\pythonw.exe"
py  = root & "\.venv\Scripts\python.exe"
gui = root & "\scripts\gui.py"

If Not fso.FileExists(gui) Then
  MsgBox "scripts\gui.py tidak ditemukan.", 16, "Roman"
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
shell.Run cmd, 0, False
