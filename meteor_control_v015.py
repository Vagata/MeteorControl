"""Macro Studio preview: explicit hotkey, foreground allowlist, one-shot playback."""
import argparse
import ctypes
from ctypes import wintypes as W
import json
from pathlib import Path
import sys
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from meteor_control_v014 import BackgroundApp, SingleInstance, BASE, load_layout, ctypes_message
from meteor_control_v013 import foreground, executable_name
from meteor_background import set_startup, startup_command, startup_value
from meteor_macros import validate, read_macro, send_action

class MacroApp(BackgroundApp):
    def build_smart(self):
        super().build_smart()
        tab=ttk.Frame(self.tabs,padding=16);self.tabs.add(tab,text="Macro Studio")
        self.macro_enabled=False; self.macro_timer=None; self.macro_poll=None
        self.job=None; self.target=None; self.chord_previous=set()
        self.macro_status=tk.StringVar(value="Desactivado · Ctrl+Alt+F12 para detener")
        self.target_var=tk.StringVar(value="notepad.exe")
        ttk.Label(tab,text="Macro Studio · vista previa",font=("Segoe UI",16,"bold")).pack(anchor="w")
        ttk.Label(tab,text="Ejecutable permitido (solo una aplicación de escritorio):").pack(anchor="w")
        ttk.Entry(tab,textvariable=self.target_var,width=40).pack(anchor="w")
        self.editor=tk.Text(tab,height=12,width=75,undo=True);self.editor.pack(fill="both",expand=True)
        self.editor.insert("1.0",json.dumps({"schema":1,"name":"Example","actions":[{"type":"text","text":"Hello from Meteor Control"},{"type":"keys","keys":["ENTER"]}]},indent=2))
        row=ttk.Frame(tab);row.pack(fill="x")
        for label,fn in [("Importar JSON",self.import_macro),("Exportar JSON",self.export_macro),("Activar Ctrl+Alt+F11",self.enable_macros),("Desactivar / detener",self.disable_macros)]:
            ttk.Button(row,text=label,command=fn).pack(side="left")
        ttk.Label(tab,textvariable=self.macro_status,wraplength=950).pack(anchor="w",pady=8)
        ttk.Label(tab,text="Ctrl+Alt+F11 ejecuta una vez; Ctrl+Alt+F12 desactiva. Sin grabación ni repetición automática.").pack(anchor="w")
    def current_macro(self):
        return validate(json.loads(self.editor.get("1.0","end")))
    def import_macro(self):
        self.disable_macros()
        p=filedialog.askopenfilename(parent=self.root,filetypes=[("JSON","*.json")])
        if p:
            try:
                d=read_macro(p);self.editor.delete("1.0","end");self.editor.insert("1.0",json.dumps(d,ensure_ascii=False,indent=2))
            except Exception as e:messagebox.showerror("Macro",str(e),parent=self.root)
    def export_macro(self):
        try:
            d=self.current_macro()
            p=filedialog.asksaveasfilename(parent=self.root,defaultextension=".json",filetypes=[("JSON","*.json")])
            if p:Path(p).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding="utf-8")
        except Exception as e:messagebox.showerror("Macro",str(e),parent=self.root)
    def enable_macros(self):
        self.disable_macros()
        try:
            self.plan=self.current_macro()
            self.allowed=executable_name(self.target_var.get())
            if not self.allowed.endswith(".exe") or self.allowed==".exe":raise ValueError("Indica un ejecutable")
            self.chord_previous=self.chords()
            self.macro_enabled=True;self.macro_status.set("Activo · Ctrl+Alt+F11 · "+self.allowed)
            self.macro_poll=self.root.after(25,self.poll_macros)
        except Exception as e:
            self.disable_macros();self.macro_status.set(str(e))
    def disable_macros(self):
        self.macro_enabled=False;self.job=None
        for attr in ("macro_timer","macro_poll"):
            timer=getattr(self,attr,None)
            if timer is not None:self.root.after_cancel(timer);setattr(self,attr,None)
        self.chord_previous.clear()
        self.macro_status.set("Desactivado")
    def chords(self):
        u=ctypes.windll.user32
        down=lambda vk: bool(u.GetAsyncKeyState(vk)&0x8000)
        if not (down(17) and down(18)):return set()
        return {ident for ident,vk in ((501,0x7a),(502,0x7b)) if down(vk)}
    def poll_macros(self):
        self.macro_poll=None
        if not self.macro_enabled:return
        u=ctypes.windll.user32
        current=self.chords(); pressed=current-self.chord_previous; self.chord_previous=current
        if 502 in pressed:self.disable_macros();return
        if 501 in pressed and self.job is None and foreground()==self.allowed:
            u.GetForegroundWindow.restype=W.HWND
            self.target=u.GetForegroundWindow()
            self.job=iter(self.plan["actions"]);self.deadline=time.monotonic()+20
            self.macro_timer=self.root.after(350,self.step_macro)
        self.macro_poll=self.root.after(25,self.poll_macros)
    def step_macro(self):
        self.macro_timer=None
        if not self.macro_enabled or self.job is None:return
        if foreground()!=self.allowed or ctypes.windll.user32.GetForegroundWindow()!=self.target or time.monotonic()>self.deadline:
            self.disable_macros();return
        try:
            a=next(self.job)
            if a["type"]=="wait":delay=a["ms"]
            else:send_action(a);delay=50
            self.macro_timer=self.root.after(max(1,delay),self.step_macro)
        except StopIteration:
            self.job=None;self.macro_status.set("Macro completada")
        except Exception as e:
            self.disable_macros();self.macro_status.set(str(e))
    def change_startup(self):
        try:
            set_startup(self.autostart.get(),startup_command(script=Path(__file__)))
            self.autostart.set(startup_value() is not None)
            self.background_status.set("Inicio automático actualizado")
        except OSError as e:self.background_status.set(str(e))
    def exit(self):
        self.disable_macros();super().exit()

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--minimized",action="store_true");args=parser.parse_args()
    if sys.platform!="win32":raise SystemExit("Windows required")
    instance=SingleInstance()
    if not instance.acquire():ctypes_message("Meteor Control ya está en ejecución.");return
    app=None
    try:
        root=tk.Tk();root.withdraw();app=MacroApp(root,load_layout(BASE/"meteor_layout_es_normalized.json"))
        root.deiconify();root.title("Meteor Control v0.15 | Macro Studio");app.launch(args.minimized);root.mainloop()
    finally:
        try:
            if app is not None and not app.closing:app.exit()
        finally:instance.close()
if __name__=="__main__":main()
