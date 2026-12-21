@echo off
setlocal
cd /d "%~dp0"
set "DEST=%LOCALAPPDATA%\MJMark"
if exist "%DEST%\env\Scripts\python.exe" if exist "%DEST%\mark.py" if exist "%APPDATA%\Microsoft\Windows\SendTo\MJMark.lnk" goto package
set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if exist "%PYEXE%" goto ready
py -3.12 -c "import sys;print(sys.version)" >nul 2>&1
if not errorlevel 1 goto launcher
winget install --id Python.Python.3.12 --exact --scope user --source winget
if exist "%PYEXE%" goto ready
:launcher
py -3.12 -m venv "%DEST%\env" || goto fail
goto package
:ready
"%PYEXE%" -m venv "%DEST%\env" || goto fail
:package
"%DEST%\env\Scripts\python.exe" -m pip install --only-binary=:all: "Pillow>=11.3,<14" "opencv-python-headless>=4.10,<5" || goto fail
"%DEST%\env\Scripts\python.exe" -c "from PIL import ImageCms;import tkinter,cv2,numpy,PIL;cv2.SIFT_create()" || goto fail
for %%F in (hdr_export.py archive.py viewer.py Archive.cmd smart.py compare.py review.py Notes.cmd) do copy /y "%%F" "%DEST%\%%F" || goto fail
copy /y mark.py "%DEST%\mark.py" || goto fail
xcopy "fonts" "%DEST%\fonts" /E /I /Y >nul || goto fail
"%DEST%\env\Scripts\python.exe" position.py "%DEST%" || goto fail
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop';$d=$env:DEST;$w=New-Object -ComObject WScript.Shell;foreach($m in @('MJMark','MJMark - HDR','MJMark - Verify','MJMark - Report')){$s=$w.CreateShortcut((Join-Path ([Environment]::GetFolderPath('SendTo')) ($m+'.lnk')));$s.TargetPath=Join-Path $d 'env\Scripts\pythonw.exe';$f='review.py';$a=' check';if($m -eq 'MJMark'){$f='mark.py';$a=''};if($m -eq 'MJMark - HDR'){$f='mark.py';$a=' --hdr'};if($m -eq 'MJMark - Report'){$a=' case'};$s.Arguments=[string][char]34+(Join-Path $d $f)+[char]34+$a;$s.WorkingDirectory=$d;$s.Save()}" || goto fail
echo Ready! Select pictures - Right click - Send to - MJMark
pause
exit /b 0
:fail
echo Setup failed. Check network and install Python 3.12 from python.org with launcher, then retry.
pause
exit /b 1
