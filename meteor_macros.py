"""Bounded, user-triggered desktop shortcuts. No keyboard recording or hooks."""
import ctypes
from ctypes import wintypes as W
import json
from pathlib import Path
import sys

KEYS = {**{c: ord(c) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"},
        **{f"F{i}": 0x6f+i for i in range(1,13)},
        "CTRL":17,"SHIFT":16,"ALT":18,"ENTER":13,"TAB":9,"SPACE":32,
        "BACKSPACE":8,"DELETE":46,"ESC":27,"LEFT":37,"UP":38,"RIGHT":39,"DOWN":40}
EXTENDED = {"DELETE","LEFT","UP","RIGHT","DOWN"}
def validate(data):
    if not isinstance(data, dict) or data.get("schema") != 1:
        raise ValueError("Invalid macro schema")
    name = data.get("name")
    if not isinstance(name,str) or not name.strip() or len(name)>80:
        raise ValueError("Invalid name")
    actions = data.get("actions")
    if not isinstance(actions,list) or not 1<=len(actions)<=40:
        raise ValueError("Expected 1–40 actions")
    out=[]; delay=0
    for a in actions:
        if not isinstance(a,dict): raise ValueError("Invalid action")
        kind=a.get("type")
        if kind=="wait":
            ms=a.get("ms")
            if type(ms)!=int or not 0<=ms<=3000: raise ValueError("Invalid delay")
            delay+=ms; out.append({"type":kind,"ms":ms})
        elif kind=="keys":
            keys=a.get("keys")
            if not isinstance(keys,list) or not 1<=len(keys)<=4 or any(not isinstance(k,str) or k not in KEYS for k in keys) or len(set(keys))!=len(keys):
                raise ValueError("Invalid key combination")
            if keys[-1] in ("CTRL","SHIFT","ALT") or any(k not in ("CTRL","SHIFT","ALT") for k in keys[:-1]):
                raise ValueError("Use modifiers followed by one key")
            out.append({"type":kind,"keys":list(keys)})
        elif kind=="text":
            value=a.get("text")
            if not isinstance(value,str) or not 1<=len(value)<=500 or any(ord(c)<32 or 0xd800<=ord(c)<=0xdfff for c in value):
                raise ValueError("Invalid text")
            out.append({"type":kind,"text":value})
        else: raise ValueError("Unsupported action")
    if delay>15000: raise ValueError("Total delay exceeds 15 seconds")
    return {"schema":1,"name":name.strip(),"actions":out}

def read_macro(path):
    p=Path(path)
    if p.stat().st_size>131072: raise ValueError("Macro file too large")
    return validate(json.loads(p.read_text(encoding="utf-8-sig")))

def send_action(action):
    if sys.platform!="win32": raise RuntimeError("Windows required")
    ULONG_PTR=ctypes.c_size_t
    class KI(ctypes.Structure):
        _fields_=[("wVk",W.WORD),("wScan",W.WORD),("dwFlags",W.DWORD),("time",W.DWORD),("dwExtraInfo",ULONG_PTR)]
    class MI(ctypes.Structure):
        _fields_=[("dx",W.LONG),("dy",W.LONG),("mouseData",W.DWORD),("dwFlags",W.DWORD),("time",W.DWORD),("dwExtraInfo",ULONG_PTR)]
    class HI(ctypes.Structure):
        _fields_=[("uMsg",W.DWORD),("wParamL",W.WORD),("wParamH",W.WORD)]
    class U(ctypes.Union):
        _fields_=[("ki",KI),("mi",MI),("hi",HI)]
    class INPUT(ctypes.Structure):
        _fields_=[("type",W.DWORD),("u",U)]
    def event(vk,scan,flags):
        i=INPUT();i.type=1;i.u.ki=KI(vk,scan,flags,0,0);return i
    u=ctypes.WinDLL("user32",use_last_error=True)
    u.SendInput.argtypes=[W.UINT,ctypes.POINTER(INPUT),ctypes.c_int]
    u.SendInput.restype=W.UINT
    if any(u.GetAsyncKeyState(vk)&0x8000 for vk in (16,17,18,91,92)):
        raise RuntimeError("Release physical modifier keys first")
    items=[]; releases=[]
    if action["type"]=="keys":
        for key in action["keys"]:
            flags=1 if key in EXTENDED else 0
            items.append(event(KEYS[key],0,flags))
            releases.insert(0,event(KEYS[key],0,flags|2))
        items+=releases
    elif action["type"]=="text":
        raw=action["text"].encode("utf-16-le")
        for i in range(0,len(raw),2):
            scan=int.from_bytes(raw[i:i+2],"little")
            items.extend([event(0,scan,4),event(0,scan,6)])
    else: raise ValueError("Not an input action")
    arr=(INPUT*len(items))(*items)
    sent=u.SendInput(len(arr),arr,ctypes.sizeof(INPUT))
    if sent!=len(arr):
        if releases:
            cleanup=(INPUT*len(releases))(*releases)
            u.SendInput(len(cleanup),cleanup,ctypes.sizeof(INPUT))
        raise RuntimeError("Windows rejected input; macro stopped")
