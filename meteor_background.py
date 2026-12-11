"""Windows user-session lifecycle helpers. No hardware access."""
import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import subprocess
import sys

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NAME = "MeteorControl"
MUTEX_NAME = r"Local\MeteorControl-258A-019D"

def startup_command(executable=None, script=None, frozen=None):
    executable = str(executable or sys.executable)
    frozen = getattr(sys, "frozen", False) if frozen is None else frozen
    if frozen:
        args = [executable, "--minimized"]
    else:
        script = str(Path(script or Path(__file__).with_name("meteor_control_v014.py")).resolve())
        if Path(executable).name.lower() == "python.exe":
            candidate = Path(executable).with_name("pythonw.exe")
            if candidate.is_file():
                executable = str(candidate)
        args = [executable, script, "--minimized"]
    return subprocess.list2cmdline(args)

def startup_value():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            return winreg.QueryValueEx(key, RUN_NAME)[0]
    except FileNotFoundError:
        return None

def set_startup(enabled, command=None):
    import winreg
    if enabled:
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, RUN_NAME, 0, winreg.REG_SZ, command or startup_command())
    else:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
                winreg.DeleteValue(key, RUN_NAME)
        except FileNotFoundError:
            pass

class SingleInstance:
    def __init__(self):
        self.handle = None
    def acquire(self):
        if self.handle is not None:
            return True
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
        kernel.CreateMutexW.restype = wintypes.HANDLE
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel.CloseHandle.restype = wintypes.BOOL
        ctypes.set_last_error(0)
        handle = kernel.CreateMutexW(None, False, MUTEX_NAME)
        error = ctypes.get_last_error()
        if not handle:
            raise ctypes.WinError(error)
        if error == 183:
            kernel.CloseHandle(handle)
            return False
        self.handle = handle
        return True
    def close(self):
        if self.handle is not None:
            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel.CloseHandle.argtypes = [wintypes.HANDLE]
            kernel.CloseHandle.restype = wintypes.BOOL
            kernel.CloseHandle(self.handle)
            self.handle = None
