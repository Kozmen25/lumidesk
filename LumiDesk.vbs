' LumiDesk Silent Launcher (Runs without console window)
Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")
baseDir = fso.GetParentFolderName(WScript.ScriptFullName)
pythonw = baseDir & "\.venv\Scripts\pythonw.exe"
shell.CurrentDirectory = baseDir
shell.Run """" & pythonw & """ -m lumidesk", 0, False
