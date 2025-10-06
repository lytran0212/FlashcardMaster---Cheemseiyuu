'' Hidden wrapper to run run.bat without showing a console window
Option Explicit
Dim fso, scriptPath, batPath, wsh
Set fso = CreateObject("Scripting.FileSystemObject")
scriptPath = fso.GetParentFolderName(WScript.ScriptFullName)
batPath = scriptPath & "\" & "run.bat"
Set wsh = CreateObject("WScript.Shell")
' 0 = hidden window, False = don't wait for completion
wsh.Run """" & batPath & """", 0, False
