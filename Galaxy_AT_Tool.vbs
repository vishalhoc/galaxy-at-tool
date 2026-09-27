Dim fso, scriptDir, pythonExe, appScript
Set fso = CreateObject("Scripting.FileSystemObject")
scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
pythonExe = "C:\Users\visha\AppData\Local\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\python.exe"
appScript = scriptDir & "\galaxy_at_gui.py"

Set WshShell = CreateObject("WScript.Shell")
' Run with window style 1 (normal), hidden console = 0
WshShell.Run Chr(34) & pythonExe & Chr(34) & " " & Chr(34) & appScript & Chr(34), 1, False
