"""Local WASAPI loopback analysis; no recording or network access."""
import time, threading, math, colorsys
AUDIO_MODES=['Audio Spectrum','Bass Pulse','VU Meter','Music Wave','Frequency Zones']

def analyze(samples, rate, np):
    n=len(samples)
    if n<32: return (0.,0.,(0.,)*20)
    rms=np.sqrt(np.mean(samples*samples,axis=0)); left=float(rms[0]); right=float(rms[min(1,len(rms)-1)])
    win=np.hanning(n); freqs=np.fft.rfftfreq(n,1/rate)
    spec=np.max(abs(np.fft.rfft(samples*win[:,None],axis=0)),axis=1)*2/max(win.sum(),1)
    edges=np.geomspace(35,min(16000,rate/2),21)
    bands=tuple(float(np.max(spec[(freqs>=a)&(freqs<b)],initial=0)) for a,b in zip(edges,edges[1:]))
    return left,right,bands

class Audio:
    def __init__(self):
        self.pa=None; self.stream=None; self.devices={}; self.lock=threading.Lock(); self.latest=None; self.levels=[0.]*22; self.last_update=None
    def list_devices(self):
        import pyaudiowpatch as p
        with p.PyAudio() as pa:
            self.devices={f"{d['index']} · {d['name']}":dict(d) for d in pa.get_loopback_device_info_generator()}
            default=pa.get_host_api_info_by_type(p.paWASAPI)['defaultOutputDevice']; info=pa.get_device_info_by_index(default)
            names=list(self.devices); preferred=next((k for k,d in self.devices.items() if d['index']==default or info['name'] in d['name']),names[0] if names else '')
        return names,preferred
    def start(self,name):
        import numpy as np
        import pyaudiowpatch as p
        self.stop(); d=self.devices[name]; rate=int(d['defaultSampleRate']); channels=int(d['maxInputChannels']); self.pa=p.PyAudio(); history=np.empty((0,channels),dtype=np.float32)
        def callback(data,frames,timing,status):
            nonlocal history
            try:
                x=np.frombuffer(data,dtype=np.int16).reshape(-1,channels).astype(np.float32)/32768
                history=np.concatenate((history,x),axis=0)[-4096:]
                result=analyze(history,rate,np)
                with self.lock: self.latest=(time.monotonic(),result,None)
                return (None,p.paContinue)
            except Exception as e:
                with self.lock: self.latest=(time.monotonic(),None,str(e))
                return (None,p.paAbort)
        try: self.stream=self.pa.open(format=p.paInt16,channels=channels,rate=rate,input=True,input_device_index=int(d['index']),frames_per_buffer=1024,stream_callback=callback)
        except Exception: self.stop(); raise
    def stop(self):
        stream,self.stream=self.stream,None; pa,self.pa=self.pa,None
        try:
            if stream is not None:
                try: stream.stop_stream()
                finally: stream.close()
        finally:
            if pa is not None: pa.terminate()
            with self.lock: self.latest=None
            self.levels=[0.]*22; self.last_update=None
    def update(self,now,gain,smooth,threshold):
        with self.lock: latest=self.latest
        raw=[0.]*22
        if latest and latest[2]: raise RuntimeError(latest[2])
        if latest and now-latest[0]<.35:
            l,r,b=latest[1]
            if max(l,r)>=threshold: raw=[l,r,*b]
        dt=.033 if self.last_update is None else max(.001,min(.25,now-self.last_update)); self.last_update=now
        for i,v in enumerate(raw):
            target=min(1.,max(0.,v*gain))**.65
            tau=.025 if target>self.levels[i] else .03+smooth*.55
            self.levels[i]+=(target-self.levels[i])*(1-math.exp(-dt/tau))
        return self.levels

def audio_color(mode,x,y,levels,phase,paint):
    l,r,*bands=levels; col=min(19,max(0,int(x*20))); height=max(0,min(1,(5-y)/5)); bass=max(bands[:5]); mid=max(bands[5:13]); treble=max(bands[13:]); rms=max(l,r)
    def scale(c,a): return tuple(round(v*max(0,min(1,a))) for v in c)
    def hsv(h): return tuple(round(v*255) for v in colorsys.hsv_to_rgb(h%1,1,1))
    if mode=='Audio Spectrum': return scale(hsv(.33*(1-height)),max(0,min(1,(bands[col]-height)*6+.5))*min(1,bands[col]*8))
    if mode=='Bass Pulse': return scale(paint,bass)
    if mode=='VU Meter':
        v=l if x<.5 else r; pos=x*2 if x<.5 else (x-.5)*2
        return scale(hsv(.33*(1-pos)),max(0,min(1,(v-pos)*10+.5))*min(1,v*8))
    if mode=='Music Wave': return scale(hsv(phase-x+y*.08),rms*(.55+.45*math.sin(phase*6-x*12+y)))
    if mode=='Frequency Zones': return scale((255,40,0) if x<1/3 else (30,255,60) if x<2/3 else (30,100,255),bass if x<1/3 else mid if x<2/3 else treble)
    return (0,0,0)
