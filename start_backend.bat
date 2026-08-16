@echo off
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
cd /d E:\AIPCAP\project\server
venv_win\Scripts\python.exe run.py serve
