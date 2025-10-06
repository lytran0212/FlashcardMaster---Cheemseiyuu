Set objShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
scriptPath = fso.GetParentFolderName(WScript.ScriptFullName)
 ' Build command: wrap the script path in double quotes using VBScript string quoting
cmd = "powershell -NoProfile -ExecutionPolicy Bypass -File """ & scriptPath & "\run.ps1"""
objShell.Run cmd, 1, False
