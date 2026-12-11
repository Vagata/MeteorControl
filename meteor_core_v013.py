"""Meteor Control v0.12 - per-key RGB editor. Windows, Python 3, hidapi."""
import colorsys, json, math, time, tkinter as tk
from tkinter import ttk, colorchooser, filedialog, messagebox
from pathlib import Path
import hid
import ctypes
import sys
from meteor_audio import Audio, AUDIO_MODES, audio_color

BASE = Path(__file__).resolve().parent
HEADER = bytes.fromhex('09 08 00 00 01 00 7A 01')
COUNT = 126
DEVICE = '258A:019D:1004'
RENAMES = {91:'Num Lock',92:'Numpad 7',93:'Numpad 4',94:'Numpad 1',97:'Numpad /',98:'Numpad 8',99:'Numpad 5',100:'Numpad 2',101:'Numpad 0',103:'Numpad *',104:'Numpad 9',105:'Numpad 6',106:'Numpad 3',107:'Numpad .',109:'Numpad -',110:'Numpad +',112:'Numpad Enter'}

def load_layout(path):
    d=json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if d['device'] != DEVICE or d['slot_count'] != COUNT or d['index_base'] != 0: raise ValueError('Mapa incompatible')
    out={}
    for i in range(COUNT):
        entry=d['slots'][str(i)]
        if entry['status']=='mapped': out[i]=RENAMES.get(i,entry['key'])
    if len(set(out.values()))!=len(out): raise ValueError('El mapa contiene nombres duplicados')
    return out

def packet(frame):
    if len(frame)!=COUNT: raise ValueError('Numero de slots incorrecto')
    data=bytes(v for rgb in frame for v in rgb)
    if len(data)!=COUNT*3: raise ValueError('RGB incorrecto')
    return HEADER+data+bytes(520-8-len(data))

def scale(rgb,f): return tuple(max(0,min(255,round(v*f))) for v in rgb)
def hsv(h): return tuple(round(x*255) for x in colorsys.hsv_to_rgb(h%1,1,1))
def hexrgb(rgb): return '#%02x%02x%02x'%tuple(rgb)

# Approximate ISO compact geometry, based on the calibrated key names.
def geometry():
    g={}
    def row(y, items, x=0):
        for k,w in items:
            if k: g[k]=(x,y,w,1)
            x+=w
    row(0,[('Esc',1)]+[(f'F{i}',1) for i in range(1,13)]+[('Supr',1),('Insert',1),('Fin',1)])
    row(1,[('º',1)]+[(str(i%10),1) for i in range(1,11)]+[("'",1),('¡',1),('Retroceso',2)])
    row(2,[('Tab',1.5)]+[(k,1) for k in 'QWERTYUIOP']+[('`',1),('+',1)])
    row(3,[('Bloq Mayús',1.75)]+[(k,1) for k in 'ASDFGHJKLÑ']+[('´',1),('Ç',1)])
    g['Intro']=(13.75,2,1.25,2)
    row(4,[('Shift izq',1.25),('<',1)]+[(k,1) for k in 'ZXCVBNM']+[(k,1) for k in ',.-']+[('Shift der',1.75),('Flecha arriba',1)])
    row(5,[('Ctrl izq',1.25),('Win izq',1.25),('Alt',1.25),('Espacio',6.25),('AltGr',1),('Fn',1),('Ctrl der',1),('Flecha izquierda',1),('Flecha abajo',1),('Flecha derecha',1)])
    row(1,[('Num Lock',1),('Numpad /',1),('Numpad *',1),('Numpad -',1)],16.3)
    for y,nums in [(2,'789'),(3,'456'),(4,'123')]: row(y,[('Numpad '+k,1) for k in nums],16.3)
    g['Numpad +']=(19.3,2,1,2); g['Numpad Enter']=(19.3,4,1,2)
    row(5,[('Numpad 0',2),('Numpad .',1)],16.3)
    return g

MODES=['Personalizado','Estático','Respiración','Arcoíris','Onda','Degradado','Apagado','Reactive','Ripple','Fire','Rain','Matrix']+AUDIO_MODES
# Windows virtual keys: physical positions for ordinary Spanish ISO keys.
# Numpad navigation aliases are resolved using Num Lock and extended keys
# only in a future Raw Input implementation; here ambiguous keys are omitted.
VK={**{k:ord(k) for k in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'},
    **{f'F{i}':0x6F+i for i in range(1,13)},
    **{f'Numpad {i}':0x60+i for i in range(10)},
    'Esc':27,'Tab':9,'Bloq Mayús':20,'Shift izq':160,'Shift der':161,
    'Ctrl izq':162,'Ctrl der':163,'Win izq':91,'Alt':164,'AltGr':165,
    'Espacio':32,'Retroceso':8,'Intro':13,'Supr':46,'Insert':45,'Fin':35,
    'Flecha izquierda':37,'Flecha arriba':38,'Flecha derecha':39,'Flecha abajo':40,
    'Num Lock':144,'Numpad /':111,'Numpad *':106,'Numpad -':109,'Numpad +':107,'Numpad .':110}

class ReactiveInput:
    # Poll only key states, never record text or write keystrokes to disk.
    def __init__(self):
        self.api=ctypes.windll.user32 if sys.platform=='win32' else None
        self.previous=set(); self.events={}; self.ready=False
    def reset(self): self.previous.clear(); self.events.clear(); self.ready=False
    def update(self,layout,now):
        if not self.api: return
        down={i for i,k in layout.items() if k in VK and self.api.GetAsyncKeyState(VK[k]) & 0x8000}
        if self.ready:
            for i in down-self.previous: self.events[i]=now
        self.previous=down; self.ready=True
        self.events={i:t for i,t in self.events.items() if now-t<3}


def advanced_color(mode,i,x,y,now,phase,paint,events,positions,period):
    if mode=='Reactive':
        age=now-events.get(i,-1e9)
        return scale(paint,max(0,1-age/min(2,period/3))**1.5)
    if mode=='Ripple':
        strength=0
        for origin,t in events.items():
            ox,oy=positions[origin]; age=now-t
            distance=math.hypot((x-ox)*20.3,y-oy)
            radius=age*max(4,24/period)
            strength=max(strength,max(0,1-abs(distance-radius)/1.8)*max(0,1-age/3))
        return scale(paint,strength)
    if mode=='Fire':
        heat=max(0,min(1,.18+y*.12+.22*math.sin(phase*12+x*37+y)+.12*math.sin(phase*23-x*81)))
        return (round(255*heat),round(160*heat**2.5),round(20*heat**4))
    if mode in ('Rain','Matrix'):
        col=int(x*20.3); head=(phase*12+(col*0.61803398875%1)*9)%9
        trail=(head-y)%9; level=max(0,1-trail/(3 if mode=='Matrix' else 2))**2
        return scale((20,255,65) if mode=='Matrix' else (50,170,255),level)
    return (0,0,0)

class Device:
    def __init__(self): self.handle=None
    def connect(self):
        candidates=[d for d in hid.enumerate(0x258A,0x019D) if d['usage_page']==0xFF02 and d['usage']==2 and d['release_number']==0x1004 and d['interface_number']==1 and b'&col07' in d['path'].lower() and d.get('product_string')=='StarTec MKGP98 Keyboard']
        if len(candidates)!=1: raise RuntimeError('No se encuentra un único Meteor compatible')
        self.close(); self.handle=hid.device()
        try: self.handle.open_path(candidates[0]['path'])
        except Exception: self.close(); raise
    def send(self,p):
        if self.handle.send_feature_report(p)!=520: raise RuntimeError('Envío HID incompleto')
    def close(self):
        if self.handle is not None:
            h,self.handle=self.handle,None; h.close()

class App:
    def __init__(self,root,layout):
        self.root=root; self.layout=layout; self.device=Device(); self.running=False; self.timer=None; self.last=None; self.last_time=0; self.start_time=time.monotonic(); self.paint=(100,0,160); self.colors={i:self.paint for i in layout}; self.geo=geometry(); self.rects={}; self.selected=min(layout); self.drag=False; self.reactive=ReactiveInput(); self.last_mode=None; self.audio=Audio(); self.audio_levels=[0.]*22; self.audio_active=None; self.positions={i:(self.geo.get(k,(0,0,1,1))[0]/20.3,self.geo.get(k,(0,0,1,1))[1]) for i,k in layout.items()}
        root.title('Meteor Control v0.12 | RGB Studio'); root.geometry('1120x690'); root.minsize(850,580); root.configure(bg='#171923'); root.protocol('WM_DELETE_WINDOW',self.exit)
        style=ttk.Style(); style.theme_use('clam'); style.configure('TButton',padding=6); style.configure('TFrame',background='#171923'); style.configure('TLabel',background='#171923',foreground='#eeeeff'); style.configure('TCheckbutton',background='#171923',foreground='#eeeeff'); style.configure('TLabelframe',background='#171923'); style.configure('TLabelframe.Label',background='#171923',foreground='#eeeeff')
        top=ttk.Frame(root,padding=14); top.pack(fill='x'); ttk.Label(top,text='METEOR CONTROL  /  RGB STUDIO',font=('Segoe UI',22,'bold'),foreground='#a78bfa').pack(side='left'); ttk.Button(top,text='Restaurar original',command=self.stop).pack(side='right'); ttk.Button(top,text='Activar RGB',command=self.start).pack(side='right',padx=8)
        self.status=tk.StringVar(value='Vista previa · sin conexión'); ttk.Label(root,textvariable=self.status,padding=(14,4)).pack(fill='x')
        self.tabs=ttk.Notebook(root); self.tabs.pack(fill='both',expand=True,padx=12,pady=8)
        edit=ttk.Frame(self.tabs,padding=10); effects=ttk.Frame(self.tabs,padding=16); profiles=ttk.Frame(self.tabs,padding=16); verify=ttk.Frame(self.tabs,padding=16)
        for tab,name in [(edit,'Editor RGB'),(effects,'Iluminación y efectos'),(profiles,'Perfiles'),(verify,'Validar mapa')]: self.tabs.add(tab,text=name)
        self.mode=tk.StringVar(value='Personalizado'); self.brightness=tk.DoubleVar(value=70); self.period=tk.DoubleVar(value=6); self.gamma=tk.DoubleVar(value=2.2); self.fps=tk.StringVar(value='30'); self.slot=tk.IntVar(value=self.selected); self.preview_status=tk.StringVar(value='Selecciona un color y pinta con el ratón')
        bar=ttk.Frame(edit); bar.pack(fill='x'); self.swatch=tk.Label(bar,bg=hexrgb(self.paint),width=5); self.swatch.pack(side='left'); ttk.Button(bar,text='Color del pincel',command=self.choose).pack(side='left',padx=5)
        for c in [(255,0,0),(255,100,0),(255,230,0),(0,255,0),(0,170,255),(0,0,255),(100,0,160),(255,255,255),(0,0,0)]: tk.Button(bar,bg=hexrgb(c),width=2,command=lambda c=c:self.set_paint(c)).pack(side='left',padx=2)
        ttk.Button(bar,text='Todo',command=lambda:self.fill(self.paint)).pack(side='left',padx=6); ttk.Button(bar,text='Limpiar',command=lambda:self.fill((0,0,0))).pack(side='left')
        self.canvas=tk.Canvas(edit,bg='#222532',highlightthickness=0,height=300); self.canvas.pack(fill='both',expand=True,pady=10); self.canvas.bind('<Configure>',lambda e:self.draw()); self.canvas.bind('<Button-1>',self.on_paint); self.canvas.bind('<B1-Motion>',self.on_paint)
        ttk.Label(edit,textvariable=self.preview_status).pack(anchor='w'); ttk.Label(edit,text='Distribución aproximada · cada tecla utiliza su slot calibrado · laterales no controlados').pack(anchor='w')
        ttk.Label(effects,text='Modo de iluminación',font=('Segoe UI',14,'bold')).pack(anchor='w'); ttk.Combobox(effects,textvariable=self.mode,values=MODES,state='readonly',width=28).pack(anchor='w',pady=8)
        for title,var,lo,hi in [('Brillo (%)',self.brightness,0,100),('Duración ciclo (s)',self.period,2,15),('Gamma respiración',self.gamma,1,2.5)]:
            line=ttk.Frame(effects); line.pack(fill='x',pady=10); ttk.Label(line,text=title,width=24).pack(side='left'); val=ttk.Label(line,width=8); val.pack(side='right'); ttk.Scale(line,from_=lo,to=hi,variable=var,command=lambda v,l=val:l.configure(text=f'{float(v):.1f}')).pack(side='left',fill='x',expand=True); val.configure(text=f'{var.get():.1f}')
        ttk.Label(effects,text='Frecuencia de actualización').pack(anchor='w'); ttk.Combobox(effects,textvariable=self.fps,values=['10','20','30'],state='readonly',width=8).pack(anchor='w'); ttk.Button(effects,text='Elegir color base',command=self.choose).pack(anchor='w',pady=12); self.reactive_enabled=tk.BooleanVar(value=False); ttk.Checkbutton(effects,text='Permitir detectar pulsaciones globales para Reactive y Ripple',variable=self.reactive_enabled).pack(anchor='w',pady=4); ttk.Label(effects,text='Solo estados de teclas en memoria. Num Lock activo recomendado; Fn y algunas teclas especiales no detectables.').pack(anchor='w')
        ttk.Label(profiles,text='Perfiles de iluminación',font=('Segoe UI',16,'bold')).pack(anchor='w'); ttk.Button(profiles,text='Guardar perfil JSON',command=self.save).pack(anchor='w',pady=8); ttk.Button(profiles,text='Cargar perfil JSON',command=self.load).pack(anchor='w',pady=8); ttk.Button(profiles,text='Gaming · WASD',command=lambda:self.preset(False)).pack(anchor='w',pady=8); ttk.Button(profiles,text='World of Warcraft · ejemplo',command=lambda:self.preset(True)).pack(anchor='w',pady=8)
        ttk.Label(verify,text='Comprobar asignaciones sin repetir la calibración',font=('Segoe UI',14,'bold')).pack(anchor='w'); ttk.Label(verify,text='Selecciona un slot: solo se iluminará su LED mientras el control esté activo.').pack(anchor='w',pady=8)
        self.selection=ttk.Combobox(verify,state='readonly',values=[f'{i:03d} · {k}' for i,k in layout.items()],width=32); self.selection.current(0); self.selection.pack(anchor='w'); self.selection.bind('<<ComboboxSelected>>',lambda e:self.select_slot()); ttk.Button(verify,text='Anterior',command=lambda:self.step(-1)).pack(anchor='w',pady=4); ttk.Button(verify,text='Siguiente',command=lambda:self.step(1)).pack(anchor='w',pady=4); ttk.Label(verify,text='Los nombres del numérico son inferidos; comprueba especialmente los slots 91–112.').pack(anchor='w',pady=10); self.tabs.bind('<<NotebookTabChanged>>',lambda e:self.draw()); self.build_audio(); self.build_smart(); self.restore_session(); self.tick()
    def build_smart(self):
        tab=ttk.Frame(self.tabs,padding=16); self.tabs.add(tab,text='Smart Keyboard')
        self.smart={}; self.priority={}; self.welcome_start=-100; self.dim=1.; self.smart_last=time.monotonic()
        self.smart_status=tk.StringVar(value='Control inteligente preparado')
        def check(key,text,default=False):
            v=tk.BooleanVar(value=default); self.smart[key]=v; ttk.Checkbutton(tab,text=text,variable=v).pack(anchor='w',pady=2)
        def slider(key,text,default,lo,hi):
            v=tk.DoubleVar(value=default); self.smart[key]=v; row=ttk.Frame(tab); row.pack(fill='x',pady=2); ttk.Label(row,text=text,width=30).pack(side='left'); label=ttk.Label(row,width=7,text=str(default)); label.pack(side='right'); ttk.Scale(row,from_=lo,to=hi,variable=v,command=lambda x:label.configure(text=str(round(float(x))))).pack(side='left',fill='x',expand=True)
        check('locks','Indicadores activos: Mayús (ámbar), Num Lock (verde)',True)
        check('idle','Reducir brillo durante la inactividad'); slider('idle_minutes','Inactividad (minutos)',5,0.25,60); slider('idle_percent','Brillo en reposo (%)',10,0,100)
        check('night','Modo nocturno'); row=ttk.Frame(tab); row.pack(anchor='w',pady=4)
        for k,t,d in [('night_start','Desde (0–23 h)',22),('night_end','Hasta (0–23 h)',7)]:
            self.smart[k]=tk.StringVar(value=str(d)); ttk.Label(row,text=t).pack(side='left',padx=4); ttk.Combobox(row,textvariable=self.smart[k],values=[str(i) for i in range(24)],width=4,state='readonly').pack(side='left')
        slider('night_percent','Brillo nocturno (%)',30,0,100); check('welcome','Onda de bienvenida al activar RGB'); check('persist','Recordar configuración al cerrar',True)
        row=ttk.Frame(tab); row.pack(fill='x',pady=5); self.priority_key=tk.StringVar(value=next(iter(self.layout.values()))); ttk.Combobox(row,textvariable=self.priority_key,values=list(self.layout.values()),state='readonly',width=20).pack(side='left'); ttk.Button(row,text='Fijar color',command=self.add_priority).pack(side='left'); ttk.Button(row,text='Quitar color fijo',command=self.remove_priority).pack(side='left'); ttk.Button(row,text='Limpiar todos',command=self.clear_priority).pack(side='left')
        self.priority_text=tk.StringVar(value='Sin colores fijos'); ttk.Label(tab,textvariable=self.priority_text,wraplength=950).pack(anchor='w'); ttk.Label(tab,textvariable=self.smart_status).pack(anchor='w',pady=5)
        ttk.Label(tab,text='Los indicadores tienen prioridad sobre colores fijos. Apagado y Validar mapa no se modifican.').pack(anchor='w')
    def add_priority(self):
        rgb,_=colorchooser.askcolor(color=hexrgb(self.paint),parent=self.root)
        if rgb is not None:
            self.priority[self.priority_key.get()]=tuple(round(x) for x in rgb); self.update_priority()
    def remove_priority(self):
        self.priority.pop(self.priority_key.get(),None); self.update_priority()
    def clear_priority(self):
        self.priority.clear(); self.update_priority()
    def update_priority(self):
        self.priority_text.set(' · '.join(f'{k}: {hexrgb(v)}' for k,v in self.priority.items()) or 'Sin colores fijos')
    def idle_seconds(self):
        if sys.platform!='win32': return 0
        from ctypes import wintypes
        class LASTINPUTINFO(ctypes.Structure):
            _fields_=[('cbSize',wintypes.UINT),('dwTime',wintypes.DWORD)]
        info=LASTINPUTINFO(); info.cbSize=ctypes.sizeof(info)
        if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info)): return 0
        return ((ctypes.windll.kernel32.GetTickCount()-info.dwTime)&0xffffffff)/1000
    def smart_frame(self,f,now):
        dt=max(0,min(1,now-self.smart_last)); self.smart_last=now
        if self.verifying() or self.mode.get()=='Apagado': return f
        v=lambda k:self.smart[k].get()
        idle=v('idle') and self.idle_seconds()>=v('idle_minutes')*60
        h=time.localtime().tm_hour; a,b=int(v('night_start')),int(v('night_end'))
        night=v('night') and (a<=h<b if a<b else (h>=a or h<b) if a>b else False)
        target=min(v('idle_percent')/100 if idle else 1,v('night_percent')/100 if night else 1)
        self.dim+=(target-self.dim)*(1-math.exp(-dt*3)); bright=self.brightness.get()/100
        for i,k in self.layout.items():
            if v('welcome') and 0<=now-self.welcome_start<1.6:
                x,_=self.positions[i]; f[i]=scale(hsv(x-(now-self.welcome_start)/1.6),bright*max(0,1-abs(x-(now-self.welcome_start)/1.6)*2))
            if k in self.priority: f[i]=scale(self.priority[k],bright)
            if v('locks') and sys.platform=='win32' and k in ('Bloq Mayús','Num Lock'):
                vk=20 if k=='Bloq Mayús' else 144
                if ctypes.windll.user32.GetKeyState(vk)&1: f[i]=scale((255,150,0) if vk==20 else (0,255,75),bright)
            f[i]=scale(f[i],self.dim)
        self.smart_status.set(('Reposo' if idle else 'Activo')+(' · Nocturno' if night else '')+f' · Factor de brillo {self.dim:.0%}')
        return f
    def store_session(self):
        path=BASE/'meteor_session_v013.json'
        try:
            if not self.smart['persist'].get():
                path.unlink(missing_ok=True); return
            d={'device':DEVICE,'colors':self.colors,'paint':self.paint,'mode':self.mode.get(),'brightness':self.brightness.get(),'period':self.period.get(),'gamma':self.gamma.get(),'fps':self.fps.get(),'smart':{k:v.get() for k,v in self.smart.items()},'priority':self.priority}
            tmp=path.with_suffix('.tmp'); tmp.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(path)
        except Exception as e: messagebox.showwarning('Sesión',str(e))
    def restore_session(self):
        path=BASE/'meteor_session_v013.json'
        if not path.exists(): path=BASE/'meteor_session_v012.json'
        if not path.exists(): return
        try:
            d=json.loads(path.read_text(encoding='utf-8')); assert d['device']==DEVICE
            def rgb(c):
                assert len(c)==3 and all(type(x)==int and 0<=x<=255 for x in c); return tuple(c)
            colors={i:rgb(d['colors'][str(i)]) for i in self.layout}; paint=rgb(d['paint']); assert d['mode'] in MODES and d['fps'] in ('10','20','30')
            b,p,g=map(float,(d['brightness'],d['period'],d['gamma'])); assert 0<=b<=100 and 2<=p<=15 and 1<=g<=2.5
            priority={k:rgb(c) for k,c in d['priority'].items() if k in self.layout.values()}
            limits={'idle_minutes':(.25,60),'idle_percent':(0,100),'night_percent':(0,100)}
            for k,val in d['smart'].items():
                if k in limits: assert limits[k][0]<=float(val)<=limits[k][1]
                elif k in ('night_start','night_end'): assert str(val) in [str(i) for i in range(24)]
                elif k in self.smart: assert type(val)==bool
            self.colors=colors; self.set_paint(paint); self.mode.set(d['mode']); self.brightness.set(b); self.period.set(p); self.gamma.set(g); self.fps.set(d['fps']); self.priority=priority
            for k,val in d['smart'].items():
                if k in self.smart: self.smart[k].set(val)
            self.update_priority(); self.draw()
        except Exception as e: self.status.set(f'Sesión no restaurada: {e}')
    def build_audio(self):
        tab=ttk.Frame(self.tabs,padding=16); self.tabs.add(tab,text='Audio Studio')
        ttk.Label(tab,text='Audio Studio · WASAPI Loopback',font=('Segoe UI',16,'bold')).pack(anchor='w')
        self.audio_name=tk.StringVar(); self.audio_status=tk.StringVar(value='Captura desactivada'); self.audio_enabled=tk.BooleanVar(value=False)
        self.audio_device=ttk.Combobox(tab,textvariable=self.audio_name,state='readonly',width=70); self.audio_device.pack(anchor='w',pady=8)
        ttk.Button(tab,text='Buscar salidas de audio',command=self.refresh_audio).pack(anchor='w')
        ttk.Checkbutton(tab,text='Permitir captura local de la salida de sonido',variable=self.audio_enabled).pack(anchor='w',pady=8)
        ttk.Combobox(tab,textvariable=self.mode,values=AUDIO_MODES,state='readonly',width=25).pack(anchor='w')
        self.gain=tk.DoubleVar(value=12); self.smooth=tk.DoubleVar(value=.45); self.threshold=tk.DoubleVar(value=.002)
        for name,var,lo,hi in [('Sensibilidad',self.gain,1,50),('Suavizado',self.smooth,0,1),('Umbral de silencio',self.threshold,0,.05)]:
            row=ttk.Frame(tab); row.pack(fill='x',pady=6); ttk.Label(row,text=name,width=23).pack(side='left'); value=ttk.Label(row,width=8,text=f'{var.get():.3f}'); value.pack(side='right'); ttk.Scale(row,from_=lo,to=hi,variable=var,command=lambda v,l=value:l.configure(text=f'{float(v):.3f}')).pack(side='left',fill='x',expand=True)
        self.meter=ttk.Progressbar(tab,maximum=100); self.meter.pack(fill='x',pady=8)
        ttk.Label(tab,textvariable=self.audio_status,wraplength=750).pack(anchor='w')
        ttk.Label(tab,text='No se graba audio ni se envía a Internet. Activa RGB para comenzar.').pack(anchor='w')
    def refresh_audio(self):
        try:
            self.stop_audio(); names,preferred=self.audio.list_devices(); self.audio_device.configure(values=names); self.audio_name.set(preferred); self.audio_status.set('Selecciona una salida' if names else 'No hay salidas WASAPI loopback')
        except Exception as e: self.audio_status.set(f'Audio: {e}. Instala numpy y PyAudioWPatch.')
    def stop_audio(self):
        self.audio_active=None
        try: self.audio.stop()
        except Exception: pass
        self.audio_levels=[0.]*22
    def update_audio(self,now,mode):
        wanted=self.running and mode in AUDIO_MODES and self.audio_enabled.get() and not self.verifying() and bool(self.audio_name.get())
        if not wanted:
            if self.audio_active is not None: self.stop_audio()
            self.audio_status.set('Captura desactivada'); self.meter['value']=0; return
        try:
            if self.audio_active!=self.audio_name.get():
                self.audio.start(self.audio_name.get()); self.audio_active=self.audio_name.get()
            self.audio_levels=self.audio.update(now,self.gain.get(),self.smooth.get(),self.threshold.get()); self.meter['value']=100*max(self.audio_levels[:2]); self.audio_status.set('Captura local activa')
        except Exception as e:
            self.stop_audio(); self.audio_enabled.set(False); self.audio_status.set(f'Error de audio: {e}')
    def choose(self):
        rgb,_=colorchooser.askcolor(color=hexrgb(self.paint),parent=self.root)
        if rgb is not None: self.set_paint(tuple(round(v) for v in rgb))
    def set_paint(self,c): self.paint=c; self.swatch.configure(bg=hexrgb(c))
    def fill(self,c): self.colors={i:c for i in self.layout}; self.mode.set('Personalizado'); self.draw()
    def preset(self,wow):
        self.fill((0,0,12))
        for i,k in self.layout.items():
            if k in 'WASD' and len(k)==1: self.colors[i]=(255,30,0)
            elif wow and (k in list('1234567890') or k.startswith('F') and k[1:].isdigit()): self.colors[i]=(0,80,255)
            elif wow and k in ('Q','E','R','T','G','Z','X','C','V'): self.colors[i]=(0,200,70)
        self.draw()
    def select_slot(self): self.selected=int(self.selection.get().split(' · ')[0]); self.draw()
    def step(self,d): self.selection.current((self.selection.current()+d)%len(self.layout)); self.select_slot()
    def verifying(self): return self.tabs.index(self.tabs.select())==3
    def frame(self,now):
        f=[(0,0,0)]*COUNT; mode=self.mode.get(); bright=self.brightness.get()/100; period=self.period.get(); phase=(now-self.start_time)/period
        if self.verifying(): f[self.selected]=scale((255,255,255),max(.15,bright)); return f
        for i,k in self.layout.items():
            x,y=self.positions[i]
            if mode=='Personalizado': c=self.colors[i]
            elif mode=='Estático': c=self.paint
            elif mode=='Respiración': c=scale(self.paint,(0.5-0.5*math.cos(phase*2*math.pi))**self.gamma.get())
            elif mode=='Arcoíris': c=hsv(phase)
            elif mode=='Onda': c=hsv(phase-x)
            elif mode=='Degradado': c=hsv(x*.8)
            elif mode in AUDIO_MODES: c=audio_color(mode,x,y,self.audio_levels,phase,self.paint)
            elif mode in MODES[7:]: c=advanced_color(mode,i,x,y,now,phase,self.paint,self.reactive.events,self.positions,period)
            else: c=(0,0,0)
            f[i]=scale(c,bright)
        return f
    def draw(self):
        if not hasattr(self,'canvas'): return
        self.canvas.delete('all'); self.rects={}; w=self.canvas.winfo_width(); h=self.canvas.winfo_height(); unit=max(10,min((w-24)/20.3,(h-20)/6)); ox=(w-20.3*unit)/2; oy=(h-6*unit)/2
        for i,k in self.layout.items():
            if k not in self.geo: continue
            x,y,a,b=self.geo[k]; bounds=(ox+x*unit+2,oy+y*unit+2,ox+(x+a)*unit-2,oy+(y+b)*unit-2); self.rects[i]=bounds; c=self.colors[i]; fg='black' if sum(c)>440 else 'white'; label={'Flecha izquierda':'←','Flecha derecha':'→','Flecha arriba':'↑','Flecha abajo':'↓','Bloq Mayús':'Mayús','Retroceso':'← Borrar','Numpad Enter':'Intro','Num Lock':'Num'}.get(k,k.replace('Numpad ','')); self.canvas.create_rectangle(*bounds,fill=hexrgb(c),outline='#a78bfa' if i==self.selected else '#55596c'); self.canvas.create_text((bounds[0]+bounds[2])/2,(bounds[1]+bounds[3])/2,text=label,fill=fg,font=('Segoe UI',max(7,int(unit*.23))))
    def on_paint(self,e):
        for i,(x,y,X,Y) in self.rects.items():
            if x<=e.x<=X and y<=e.y<=Y:
                self.colors[i]=self.paint; self.selected=i; self.selection.current(list(self.layout).index(i)); self.mode.set('Personalizado'); self.preview_status.set(f'{self.layout[i]} · slot {i} · {hexrgb(self.paint)}'); self.draw(); break
    def start(self):
        if self.running:return
        try:self.device.connect(); self.running=True; self.last=None; self.start_time=time.monotonic(); self.status.set('RGB activo · conexión USB'); self.welcome_start=time.monotonic()
        except Exception as e:self.status.set(f'Error: {e}')
    def stop(self):
        self.running=False; self.last=None; self.reactive.reset(); self.stop_audio()
        try:self.device.close()
        except Exception:pass
        self.status.set('Control detenido · efecto original en unos segundos')
    def tick(self):
        now=time.monotonic()
        if self.running:
            try:
                mode=self.mode.get()
                self.update_audio(now,mode)
                if mode!=self.last_mode: self.reactive.reset(); self.last_mode=mode
                if mode in ('Reactive','Ripple') and self.reactive_enabled.get() and not self.verifying(): self.reactive.update(self.layout,now)
                else: self.reactive.reset()
                p=packet(self.smart_frame(self.frame(now),now))
                if p!=self.last or now-self.last_time>=.75: self.device.send(p); self.last=p; self.last_time=now
            except Exception as e:self.stop(); self.status.set(f'Error HID: {e}')
        self.timer=self.root.after(round(1000/int(self.fps.get())),self.tick)
    def save(self):
        p=filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('Perfil JSON','*.json')],initialdir=BASE)
        if p:
            try:Path(p).write_text(json.dumps({'device':DEVICE,'schema_version':1,'colors':{str(i):c for i,c in self.colors.items()},'mode':self.mode.get(),'paint':self.paint,'brightness':self.brightness.get(),'period':self.period.get(),'gamma':self.gamma.get(),'fps':self.fps.get()},indent=2),encoding='utf-8')
            except Exception as e:messagebox.showerror('Perfil',str(e))
    def load(self):
        p=filedialog.askopenfilename(filetypes=[('Perfil JSON','*.json')],initialdir=BASE)
        if not p:return
        try:
            d=json.loads(Path(p).read_text(encoding='utf-8')); assert d['device']==DEVICE and d['schema_version']==1
            def rgb(v):
                if len(v)!=3 or any(type(x)!=int or not 0<=x<=255 for x in v):raise ValueError('Color inválido')
                return tuple(v)
            colors={i:rgb(d['colors'][str(i)]) for i in self.layout}; paint=rgb(d['paint']); mode=d['mode']; b=float(d['brightness']); period=float(d['period']); gamma=float(d['gamma']); fps=d['fps']
            if mode not in MODES or not (0<=b<=100 and 2<=period<=15 and 1<=gamma<=2.5) or fps not in ['10','20','30']:raise ValueError('Configuración inválida')
            self.colors=colors; self.set_paint(paint); self.mode.set(mode); self.brightness.set(b); self.period.set(period); self.gamma.set(gamma); self.fps.set(fps); self.draw()
        except Exception as e:messagebox.showerror('Perfil incompatible',str(e))
    def exit(self):
        if self.timer:self.root.after_cancel(self.timer)
        self.store_session(); self.stop(); self.root.destroy()

if __name__=='__main__':
    root=tk.Tk(); root.withdraw()
    try:
        path=BASE/'meteor_layout_es_normalized.json'
        if not path.exists():path=BASE/'meteor_layout_es.json'
        layout=load_layout(path); root.deiconify(); App(root,layout); root.mainloop()
    except Exception as e:messagebox.showerror('Meteor Control',str(e)); root.destroy()
