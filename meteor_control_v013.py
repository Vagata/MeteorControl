"""Meteor Control v0.13 - application profiles, based on validated v0.12."""
import ctypes
from ctypes import wintypes as W
import json, os, sys, time
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from meteor_core_v013 import App, BASE, DEVICE, MODES, load_layout

RULES = BASE / 'meteor_smart_profiles.json'

def executable_name(value):
    return str(value).strip().replace('\\','/').rsplit('/',1)[-1].casefold()

def foreground():
    if sys.platform != 'win32': return None
    u,k=ctypes.windll.user32,ctypes.windll.kernel32
    u.GetForegroundWindow.restype=W.HWND
    u.GetWindowThreadProcessId.argtypes=[W.HWND,ctypes.POINTER(W.DWORD)]
    k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD]; k.OpenProcess.restype=W.HANDLE
    k.QueryFullProcessImageNameW.argtypes=[W.HANDLE,W.DWORD,W.LPWSTR,ctypes.POINTER(W.DWORD)]
    k.CloseHandle.argtypes=[W.HANDLE]
    hwnd=u.GetForegroundWindow(); pid=W.DWORD()
    if not hwnd: return None
    u.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
    if not pid.value or pid.value==os.getpid(): return None
    h=k.OpenProcess(0x1000,False,pid.value)
    if not h: return None
    try:
        buf=ctypes.create_unicode_buffer(32768); size=W.DWORD(len(buf))
        if k.QueryFullProcessImageNameW(h,0,buf,ctypes.byref(size)): return executable_name(buf.value)
    finally: k.CloseHandle(h)
    return None

def processes():
    if sys.platform!='win32': return []
    k=ctypes.windll.kernel32
    class Entry(ctypes.Structure):
        _fields_=[('dwSize',W.DWORD),('cntUsage',W.DWORD),('th32ProcessID',W.DWORD),('th32DefaultHeapID',ctypes.c_size_t),('th32ModuleID',W.DWORD),('cntThreads',W.DWORD),('th32ParentProcessID',W.DWORD),('pcPriClassBase',W.LONG),('dwFlags',W.DWORD),('szExeFile',W.WCHAR*260)]
    k.CreateToolhelp32Snapshot.argtypes=[W.DWORD,W.DWORD]; k.CreateToolhelp32Snapshot.restype=W.HANDLE
    k.Process32FirstW.argtypes=[W.HANDLE,ctypes.POINTER(Entry)]; k.Process32NextW.argtypes=k.Process32FirstW.argtypes
    k.CloseHandle.argtypes=[W.HANDLE]
    h=k.CreateToolhelp32Snapshot(2,0)
    if h in (None,ctypes.c_void_p(-1).value): return []
    names=set(); e=Entry(); e.dwSize=ctypes.sizeof(e)
    try:
        ok=k.Process32FirstW(h,ctypes.byref(e))
        while ok:
            if e.th32ProcessID!=os.getpid() and e.szExeFile.lower().endswith('.exe'): names.add(e.szExeFile)
            ok=k.Process32NextW(h,ctypes.byref(e))
    finally: k.CloseHandle(h)
    return sorted(names,key=str.casefold)

def parse_profile(d,layout):
    if d.get('device')!=DEVICE or d.get('schema_version')!=1: raise ValueError('Perfil incompatible')
    def rgb(v):
        if len(v)!=3 or any(type(x)!=int or not 0<=x<=255 for x in v): raise ValueError('RGB inválido')
        return tuple(v)
    colors={i:rgb(d['colors'][str(i)]) for i in layout}; paint=rgb(d['paint'])
    b,p,g=map(float,(d['brightness'],d['period'],d['gamma']))
    if not(0<=b<=100 and 2<=p<=15 and 1<=g<=2.5) or d['mode'] not in MODES or d['fps'] not in ('10','20','30'): raise ValueError('Parámetros inválidos')
    return colors,paint,d['mode'],b,p,g,d['fps']

class SmartApp(App):
    def build_smart(self):
        super().build_smart(); self.build_profiles()
        self.root.title('Meteor Control v0.13 | Smart Profiles')
    def build_profiles(self):
        tab=ttk.Frame(self.tabs,padding=16); self.tabs.add(tab,text='Smart Profiles')
        self.rules={}; self.default=''; self.auto=tk.BooleanVar(value=False); self.fade=tk.DoubleVar(value=.6)
        self.active_app=None; self.applied=None; self.pending=None; self.pending_since=0; self.next_poll=0; self.last_frame=None; self.fade_from=None; self.fade_start=0; self.fallback=None; self.was_auto=False
        self.auto_status=tk.StringVar(value='Automatización desactivada'); self.foreground_text=tk.StringVar(value='Aplicación activa: —')
        ttk.Label(tab,text='Smart Profiles · perfiles por aplicación',font=('Segoe UI',16,'bold')).pack(anchor='w')
        ttk.Checkbutton(tab,text='Activar cambio automático de perfiles',variable=self.auto,command=self.toggle_auto).pack(anchor='w',pady=6)
        ttk.Label(tab,textvariable=self.foreground_text).pack(anchor='w'); ttk.Label(tab,textvariable=self.auto_status,wraplength=950).pack(anchor='w')
        row=ttk.Frame(tab); row.pack(fill='x',pady=6); self.exe=tk.StringVar(); self.exe_box=ttk.Combobox(row,textvariable=self.exe,width=38); self.exe_box.pack(side='left'); ttk.Button(row,text='Procesos activos',command=self.refresh_processes).pack(side='left'); ttk.Button(row,text='Buscar EXE',command=self.pick_exe).pack(side='left'); ttk.Button(row,text='Asociar perfil JSON',command=self.add_rule).pack(side='left')
        self.tree=ttk.Treeview(tab,columns=('exe','profile'),show='headings',height=6); self.tree.heading('exe',text='Ejecutable'); self.tree.heading('profile',text='Perfil'); self.tree.column('exe',width=210); self.tree.column('profile',width=600); self.tree.pack(fill='both',expand=True)
        row=ttk.Frame(tab); row.pack(fill='x',pady=5); ttk.Button(row,text='Eliminar regla',command=self.remove_rule).pack(side='left'); ttk.Button(row,text='Elegir perfil predeterminado',command=self.pick_default).pack(side='left'); ttk.Button(row,text='Quitar predeterminado',command=self.clear_default).pack(side='left')
        self.default_label=tk.StringVar(); ttk.Label(tab,textvariable=self.default_label,wraplength=950).pack(anchor='w')
        row=ttk.Frame(tab); row.pack(fill='x',pady=4); ttk.Label(row,text='Transición (0–2 s)').pack(side='left'); ttk.Scale(row,from_=0,to=2,variable=self.fade).pack(side='left',fill='x',expand=True)
        ttk.Label(tab,text='Las reglas se aplican al cambiar de aplicación. Meteor Control y la calibración no provocan cambios. Los permisos de audio y pulsaciones son independientes.',wraplength=950).pack(anchor='w')
        try:
            if RULES.exists():
                d=json.loads(RULES.read_text(encoding='utf-8')); self.rules={executable_name(k):str(v) for k,v in d.get('rules',{}).items()}; self.default=str(d.get('default','')); self.fade.set(max(0,min(2,float(d.get('fade',.6)))))
                # Explicit opt-in each session; rules persist independently.
        except Exception as e: self.auto_status.set(f'No se pudieron leer las reglas: {e}')
        self.refresh_rules()
    def refresh_processes(self): self.exe_box.configure(values=processes())
    def pick_exe(self):
        p=filedialog.askopenfilename(filetypes=[('Ejecutables','*.exe')]);
        if p:self.exe.set(executable_name(p))
    def pick_profile(self):
        p=filedialog.askopenfilename(initialdir=BASE,filetypes=[('Perfil JSON','*.json')]);
        if not p:return None
        try:parse_profile(json.loads(Path(p).read_text(encoding='utf-8-sig')),self.layout); return str(Path(p).resolve())
        except Exception as e:messagebox.showerror('Perfil incompatible',str(e)); return None
    def add_rule(self):
        name=executable_name(self.exe.get())
        if not name.endswith('.exe'):messagebox.showerror('Regla','Indica un nombre de ejecutable .exe'); return
        p=self.pick_profile()
        if p:self.rules[name]=p; self.changed()
    def remove_rule(self):
        for item in self.tree.selection():self.rules.pop(self.tree.item(item,'values')[0],None)
        self.changed()
    def pick_default(self):
        p=self.pick_profile()
        if p:self.default=p; self.changed()
    def clear_default(self):self.default=''; self.changed()
    def changed(self):self.refresh_rules(); self.save_rules(); self.applied=None
    def refresh_rules(self):
        self.tree.delete(*self.tree.get_children())
        for name,path in sorted(self.rules.items()):self.tree.insert('', 'end',values=(name,path))
        self.default_label.set('Predeterminado: '+(self.default or 'configuración manual al activar automatización'))
    def save_rules(self):
        try:
            p=RULES.with_suffix('.tmp'); p.write_text(json.dumps({'rules':self.rules,'default':self.default,'fade':self.fade.get()},ensure_ascii=False,indent=2),encoding='utf-8'); p.replace(RULES)
        except Exception as e:self.auto_status.set(f'Error guardando reglas: {e}')
    def snapshot(self):return (dict(self.colors),self.paint,self.mode.get(),self.brightness.get(),self.period.get(),self.gamma.get(),self.fps.get())
    def apply_values(self,v,now):
        self.fade_from=list(self.last_frame) if self.last_frame is not None else None; self.fade_start=now
        self.colors,paint,mode,b,p,g,fps=v; self.colors=dict(self.colors); self.set_paint(paint); self.mode.set(mode); self.brightness.set(b); self.period.set(p); self.gamma.set(g); self.fps.set(fps); self.start_time=now; self.draw()
    def toggle_auto(self):
        if self.auto.get():self.fallback=self.snapshot(); self.applied=None; self.pending=None; self.auto_status.set('Esperando aplicación activa')
        else:self.fade_from=None; self.auto_status.set('Automatización desactivada · perfil actual conservado')
    def poll(self,now):
        if now<self.next_poll:return
        self.next_poll=now+.25
        if not self.auto.get() or not self.running or self.verifying():return
        name=foreground()
        if not name:return
        self.foreground_text.set('Aplicación activa: '+name)
        if name!=self.pending:self.pending=name; self.pending_since=now; return
        if now-self.pending_since<.35:return
        path=self.rules.get(name,self.default); key=(name,path)
        if key==self.applied:return
        self.applied=key
        try:
            v=parse_profile(json.loads(Path(path).read_text(encoding='utf-8-sig')),self.layout) if path else self.fallback
            if v:self.apply_values(v,now)
            self.auto_status.set(f'{name} → '+(Path(path).name if path else 'perfil manual de referencia'))
        except Exception as e:self.auto_status.set(f'Perfil no aplicado: {e}')
    def tick(self):
        self.poll(time.monotonic()); super().tick()
    def smart_frame(self,f,now):
        f=super().smart_frame(f,now)
        if self.verifying() or self.mode.get()=='Apagado':self.fade_from=None
        elif self.fade_from is not None:
            duration=self.fade.get(); a=min(1,(now-self.fade_start)/duration) if duration>0 else 1
            if a>=1:self.fade_from=None
            else:
                a=a*a*(3-2*a); f=[tuple(round(x+(y-x)*a) for x,y in zip(old,new)) for old,new in zip(self.fade_from,f)]
        self.last_frame=list(f); return f
    def stop(self):
        super().stop(); self.applied=None; self.last_frame=None; self.fade_from=None
    def exit(self):self.save_rules(); super().exit()

if __name__=='__main__':
    root=tk.Tk(); root.withdraw()
    try:
        layout=load_layout(BASE/'meteor_layout_es_normalized.json'); root.deiconify(); SmartApp(root,layout); root.mainloop()
    except Exception as e:messagebox.showerror('Meteor Control',str(e)); root.destroy()
