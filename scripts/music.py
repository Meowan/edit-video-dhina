# Original synthesized energetic track, 128 BPM, 48 bars = 90.0 s
import numpy as np, wave, sys
SR=44100; BPM=128; B=60/BPM; BARS=48; N=int(SR*B*4*BARS)
L=np.zeros(N); R=np.zeros(N)
rng=np.random.default_rng(7)
def add(sig,t,gain=1.0,pan=0.0):
    i=int(t*SR); j=min(N,i+len(sig))
    if i>=N: return
    s=sig[:j-i]*gain; L[i:j]+=s*(1-pan)*0.5*2**0.5*0.71; R[i:j]+=s*(1+pan)*0.5*2**0.5*0.71
def env(n,a,d):
    t=np.arange(n)/SR; return np.minimum(1,t/max(a,1e-4))*np.exp(-t/d)
def kick():
    n=int(.35*SR); t=np.arange(n)/SR; f=45+110*np.exp(-t*30); ph=2*np.pi*np.cumsum(f)/SR
    return np.tanh(2.2*np.sin(ph)*np.exp(-t*7))
def noise(n): return rng.uniform(-1,1,n)
def hp(x,a=.85):
    y=np.empty_like(x); p=0; px=0
    for i,v in enumerate(x): p=a*(p+v-px); px=v; y[i]=p
    return y
HAT=hp(noise(int(.05*SR)))*env(int(.05*SR),.001,.012)
OHAT=hp(noise(int(.18*SR)))*env(int(.18*SR),.001,.06)
def clap():
    n=int(.25*SR); x=hp(noise(n),.6); e=np.zeros(n)
    for k,o in enumerate([0,.01,.02]): e+=np.roll(env(n,.0005,.008 if k<2 else .07),int(o*SR))
    return x*e
CLAP=clap()
def saw(f,n):
    t=np.arange(n)/SR; out=np.zeros(n)
    for d in (-0.12,0,0.12):
        ff=f*2**(d/12); out+=2*((t*ff)%1)-1
    return out/3
def lp(x,c):
    c=np.broadcast_to(np.asarray(c,float),x.shape); y=np.empty_like(x); p=0.0
    xl=x.tolist(); cl=c.tolist()
    for i in range(len(xl)): p+=cl[i]*(xl[i]-p); y[i]=p
    return y
def note(m): return 440*2**((m-69)/12)
prog=[(57,[69,72,76]),(53,[69,72,77]),(48,[67,72,76]),(55,[67,71,74])]  # Am F C G
KICK=kick()
def bass(m,dur): n=int(dur*SR); s=lp(saw(note(m-12),n),.08); return s*env(n,.003,dur*.9)
def stab(ms,dur,c):
    n=int(dur*SR); s=sum(saw(note(x),n) for x in ms); return lp(s,c)*env(n,.002,dur*.5)
bass_cache={}; stab_cache={}
for bar in range(BARS):
    t0=bar*4*B; root,ch=prog[bar%4]
    intro=bar<4; build=bar in (14,15,30,31); end=bar>=46
    for b in range(4):
        tb=t0+b*B
        if end and bar==47 and b>0: continue
        if not build or b<2 or True:
            if not (build and bar in (15,31) and b>=2): add(KICK,tb,0.9)
        if not intro: add(OHAT,tb+B/2,0.18,0.2)
        for s in range(4):
            if not intro or bar>=2: add(HAT,tb+s*B/4,0.07 if s%2 else 0.1,-0.3)
        if b in (1,3) and not intro: add(CLAP,tb,0.35)
        if not intro and not end:
            for e in range(2):
                k=(root,e); 
                if k not in bass_cache: bass_cache[k]=bass(root+(12 if e else 0),B/2*0.9)
                add(bass_cache[k],tb+e*B/2+0.0,0.45)
    if not intro and not end:
        c=0.06 if bar<16 else 0.12
        key=(bar%4,c)
        if key not in stab_cache: stab_cache[key]=stab(ch,B*0.7,c)
        for pos in (0,1.5,3,3.5) if bar>=16 else (0,1.5,3):
            add(stab_cache[key],t0+pos*B,0.16,0.15)
    if build:
        # snare roll + riser
        div=8 if bar in (14,30) else 16
        for s in range(div): add(CLAP*.6,t0+s*4*B/div,0.12+0.2*s/div)
        if bar in (15,31):
            n=int(4*B*SR); tt=np.arange(n)/SR; r=lp(noise(n),.05+.4*tt/tt[-1])*(tt/tt[-1])**2
            add(r,t0,0.5)
    if bar==0:
        n=int(16*B*SR); tt=np.arange(n)/SR; r=lp(noise(n),.02+.3*tt/tt[-1])*(tt/tt[-1])**2
        add(r,0,0.35)
# impact hits at drops
for bar in (4,16,32,47):
    n=int(1.5*SR); tt=np.arange(n)/SR
    add(np.tanh(3*np.sin(2*np.pi*40*tt)*np.exp(-tt*3))+noise(n)*np.exp(-tt*8)*0.4,bar*4*B,0.6)
mx=np.max(np.abs([L,R])); L/=mx; R/=mx
L=np.tanh(1.6*L)/np.tanh(1.6); R=np.tanh(1.6*R)/np.tanh(1.6)
fade=int(1.0*SR); L[-fade:]*=np.linspace(1,0,fade); R[-fade:]*=np.linspace(1,0,fade)
d=(np.stack([L,R],1)*0.89*32767).astype(np.int16)
w=wave.open(sys.argv[1],"wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes()); w.close()
print(N/SR)
