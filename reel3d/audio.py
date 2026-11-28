import numpy as np, wave
SR=48000; D=25.0; N=int(SR*D); rng=np.random.default_rng(3)
L=np.zeros(N); R=np.zeros(N)
def add(x,t,g=1.0,pan=0.0):
    i=int(t*SR); x=x[:max(0,N-i)]
    L[i:i+len(x)]+=x*g*(1-pan)/1.0; R[i:i+len(x)]+=x*g*(1+pan)/1.0
def env(n,a,d):
    t=np.arange(n)/SR; return np.minimum(t/a,1)*np.exp(-t/d)
BPM=104; beat=60/BPM
def kick():
    n=int(.35*SR);t=np.arange(n)/SR;f=45+120*np.exp(-t*30);return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*9)
def hat():
    n=int(.06*SR);x=rng.standard_normal(n);x=np.diff(x,prepend=0);return x*np.exp(-np.arange(n)/SR*70)*.25
def clap():
    n=int(.2*SR);x=rng.standard_normal(n)*np.exp(-np.arange(n)/SR*25);return np.convolve(x,np.ones(8)/8,'same')*.35
def tone(f,dur,a=.01,d=.4,h=(1,.5,.25)):
    n=int(dur*SR);t=np.arange(n)/SR;x=sum(w*np.sin(2*np.pi*f*(k+1)*t) for k,w in enumerate(h));return x*env(n,a,d)
def note(m):return 440*2**((m-69)/12)
# chords: Fmaj7, Am7, Dm9, Bbmaj7 (warm, positive)
prog=[[53,57,60,64],[57,60,64,67],[50,53,57,60,64],[46,50,53,57]]
bar=4*beat
t=0;ci=0
while t<D:
    ch=prog[ci%4]
    for m in ch:
        n=int(bar*SR*1.05);tt=np.arange(n)/SR
        pad=(np.sin(2*np.pi*note(m+12)*tt)+.4*np.sin(2*np.pi*note(m+12)*1.003*tt)+.2*np.sin(2*np.pi*note(m+24)*tt))
        pad*=np.minimum(tt/.4,1)*np.minimum((bar*1.05-tt)/.4,1)
        add(pad,t,.035)
    add(tone(note(ch[0]-12),bar,.01,1.2,(1,.3)),t,.22)
    # arp plucks (start after intro)
    if t>1.5:
        for k in range(8):
            m=ch[k%len(ch)]+24
            add(tone(note(m),.3,.002,.12,(1,.2)),t+k*beat/2,.07,pan=(.4 if k%2 else -.4))
    t+=bar;ci+=1
# drums
t=0;i=0
while t<D-0.5:
    if t>=1.15:
        if i%2==0:add(kick(),t,.8)
        if i%4==2:add(clap(),t,.6)
        add(hat(),t+beat/2,.5,pan=.3)
    t+=beat;i+=1
def whoosh(dur=.7):
    n=int(dur*SR);x=rng.standard_normal(n);tt=np.arange(n)/SR
    # sweeping lowpass via moving average of varying length approximated with 2 bands
    k=np.convolve(x,np.ones(30)/30,'same');e=np.sin(np.pi*tt/dur)**2;return (k*.8+x*.15*e)*e
def clink(f=2400):
    n=int(.35*SR);tt=np.arange(n)/SR
    return sum(np.sin(2*np.pi*f*r*tt)*np.exp(-tt*(18+r*6)) for r in (1,1.51,2.33,3.1))*.25
def riser(dur):
    n=int(dur*SR);tt=np.arange(n)/SR;x=rng.standard_normal(n);x=np.convolve(x,np.ones(12)/12,'same')
    return x*(tt/dur)**2*.8
for b in [4.6,10.2,15.4,20.2]: add(whoosh(),b-.45,.9)
add(riser(1.6),20.2-1.6,.6)
add(tone(note(41),2.5,.005,1.2,(1,.5,.3)),20.2,.6); add(kick(),20.2,1.0)
# coin clinks: hero landing, bars pops, stack drops, jar coins, logo
add(clink(2600),1.0,.8)
for i in range(3): add(tone(note(72+i*4),.25,.002,.1,(1,.3)),4.6+1.4+i*.35,.25)
for i in range(5): add(clink(2300+i*120),4.6+3.0+i*.35,.5,pan=.3)
per=3.6/27
for i in range(0,27,2): add(clink(2000+rng.random()*900),10.2+0.3+i*per+.4,.35,pan=rng.random()-.5)
for i in range(0,70,3): add(clink(2200+rng.random()*1200),15.4+0.2+i*.05+.5,.22,pan=rng.random()-.5)
add(clink(1800),15.4+4.6,.6)
add(clink(3000),20.2+1.2,.7)
# master: fade in/out, normalise
fade=np.ones(N);fo=int(1.8*SR);fade[-fo:]=np.linspace(1,0,fo);fi=int(.05*SR);fade[:fi]=np.linspace(0,1,fi)
x=np.stack([L,R],1)*fade[:,None];x=np.tanh(x/np.abs(x).max()*1.4)*.85
with wave.open('music.wav','wb') as f:
    f.setnchannels(2);f.setsampwidth(2);f.setframerate(SR);f.writeframes((x*32767).astype('<i2').tobytes())
print('ok')
