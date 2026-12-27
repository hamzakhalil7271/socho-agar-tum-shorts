"""comp.py s.json artdir out.mp4 : moves the pictures in 2.5D (depth), weather, time labels, Urdu captions, music + sound effects"""
import json,os,subprocess,sys,numpy as np,cv2,onnxruntime as ort
from multiprocessing import Pool
from PIL import Image,ImageDraw,ImageFont
S=json.load(open(sys.argv[1],encoding='utf-8')); A=sys.argv[2]; O=os.path.dirname(sys.argv[1]) or '.'; W,H,FPS,SR=1080,1920,30,44100; M=os.environ.get('MODELS','models'); C=S['scenes']; C[-1]['dur']+=2.6; cv2.setNumThreads(1); HERE=os.path.dirname(os.path.abspath(__file__))
def font(n,z,w=None):
    f=ImageFont.truetype(f'{HERE}/{n}',z)
    if w:
        try: f.set_variation_by_axes([w])
        except Exception: pass
    return f
UF=font('NotoNastaliqUrdu.ttf',84,700); LF=font('Poppins.ttf',150,800)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); q8=lambda a:np.clip(a*255,0,255).astype(np.uint8)
VIG=cv2.merge([q8(1-.5*np.clip(((xx/W-.5)**2*1.5+(yy/H-.5)**2*1.4)*2,0,1))]*3)
rng=np.random.default_rng(5); h,w=H//2,W//2
def streaks(n,l,b,th):
    a=np.zeros((h,w),np.uint8)
    for x,y in rng.integers(0,(w,h),(n,2)):
        for d in (0,-h): cv2.line(a,(int(x),int(y)+d),(int(x)-l//9,int(y)+l+d),int(b*rng.uniform(.5,1)),th,cv2.LINE_AA)
    return a
def dots(n,r,b):
    a=np.zeros((h,w),np.uint8)
    for x,y in rng.integers(0,(w,h),(n,2)): cv2.circle(a,(int(x),int(y)),int(rng.integers(1,r+1)),int(b*rng.uniform(.4,1)),-1,cv2.LINE_AA)
    return a
RAIN=[streaks(260,34,95,1),streaks(90,70,130,1)]; SNOW=[cv2.GaussianBlur(dots(260,2,230),(0,0),.8),cv2.GaussianBlur(dots(50,6,210),(0,0),2)]; SPARK=[dots(60,2,255),cv2.GaussianBlur(dots(40,3,255),(0,0),1)]; SPECK=[dots(90,1,120)]
n=cv2.GaussianBlur(np.tile(rng.random((60,34),np.float32),(3,3)),(0,0),3)[60:120,34:68]; FOG=cv2.resize(np.tile((n-n.min())/np.ptp(n),(1,3)),(W*3//4,H//4),interpolation=cv2.INTER_CUBIC); PX=W//4
def tint(m,c): return cv2.merge([cv2.convertScaleAbs(m,alpha=x) for x in c])
def weather(g,fx,t,d4):
    a=np.zeros((h,w,3),np.uint8); sc=lambda m,vy,vx=0:np.roll(m,(int(t*vy)%h,int(vx*t)%w),(0,1))
    if 'rain' in fx or 'thunder' in fx: a=cv2.add(a,tint(cv2.add(sc(RAIN[0],1500,-160),sc(RAIN[1],2300,-250)),(1,.95,.85)))
    if 'snow' in fx: a=cv2.add(a,tint(cv2.add(sc(SNOW[0],110,30+40*np.sin(t*.7)/max(t,.5)),sc(SNOW[1],210,70)),(1,1,1)))
    if 'ember' in fx or 'fire' in fx: a=cv2.add(a,tint(cv2.add(sc(SPARK[0],-170,40),sc(SPARK[1],-260,70)),(.15,.5,1)))
    if not {'rain','snow','thunder'}&set(fx): a=cv2.add(a,tint(sc(SPECK[0],-14,9),(.8,.9,1)))
    g=cv2.add(g,cv2.resize(a,(W,H)))
    k,col=(.62,(105,150,190)) if 'dust' in fx else (.42,(165,155,140))
    o=int(t*17)%PX; o2=int(t*29)%PX; f=np.clip(((FOG[:,o:o+PX]+FOG[::-1,PX-o2:2*PX-o2])*.5-.4)*1.5,0,1)*(1.1-d4)*k
    return cv2.add(g,cv2.resize(cv2.merge([(f*c).astype(np.uint8) for c in col]),(W,H)))
def prep(i):
    im=cv2.resize(cv2.imread(f'{A}/{i:02d}.png'),(W,H),interpolation=cv2.INTER_LANCZOS4); im=cv2.addWeighted(im,1.35,cv2.GaussianBlur(im,(0,0),2),-.35,0)
    x=cv2.resize(im,(294,518))[:,:,::-1].astype(np.float32)/255; x=((x-[.485,.456,.406])/[.229,.224,.225]).transpose(2,0,1)[None].astype(np.float32)
    o=ort.SessionOptions(); o.intra_op_num_threads=1; s=ort.InferenceSession(f'{M}/depth.onnx',o,providers=['CPUExecutionProvider']); d=np.squeeze(s.run(None,{s.get_inputs()[0].name:x})[0]); d=(d-d.min())/(np.ptp(d)+1e-6)
    d=cv2.GaussianBlur(cv2.dilate(d.astype(np.float32),np.ones((9,9))),(0,0),4); np.savez(f'{O}/p{i}.npz',im=im,d=cv2.resize(d,(W,H)))
def caption(words,k):
    """one group of words, right to left, the spoken word in yellow"""
    im=Image.new('RGBA',(W,300)); d=ImageDraw.Draw(im); L=[d.textlength(x,UF,direction='rtl',language='ur') for x in words]; gap=20; z=min(1,(W-90)/(sum(L)+gap*(len(L)-1))); x=(W+sum(L)+gap*(len(L)-1))/2
    big=Image.new('RGBA',(int(W/z),int(300/z))) if z<1 else im; d=ImageDraw.Draw(big); x+=(big.width-W)/2
    for j,(t,l) in enumerate(zip(words,L)): d.text((x-l,big.height/2),t,font=UF,fill=(255,214,64,255) if j==k else (255,255,255,255),stroke_width=8,stroke_fill=(0,0,0,240),direction='rtl',language='ur',anchor='lm'); x-=l+gap
    return np.asarray(big.resize((W,300),Image.LANCZOS) if z<1 else im)
def label(t):
    im=Image.new('RGBA',(W,300)); d=ImageDraw.Draw(im); f=LF
    if d.textlength(t,f)>W-200: f=font('Poppins.ttf',int(150*(W-200)/d.textlength(t,f)),800)
    d.text((W/2,150),t,font=f,fill=(255,255,255,255),stroke_width=5,stroke_fill=(0,0,0,200),anchor='mm'); return np.asarray(im.transform(im.size,Image.AFFINE,(1,.2,-30,0,1,0),Image.BICUBIC))
def put(g,m,y,a=1.,z=1.):
    if z!=1: m=cv2.warpAffine(m,np.float32([[z,0,W/2*(1-z)],[0,z,150*(1-z)]]),(W,300))
    al=m[:,:,3:].astype(np.float32)*(a/255); r=g[y:y+300]; r[:]=(r*(1-al)+m[:,:,2::-1]*al).astype(np.uint8)
OUT=2.6 # seconds added after the last sentence for like / share / subscribe
def pill(kind):
    im=Image.new('RGBA',(W,300)); d=ImageDraw.Draw(im); f=font('Poppins.ttf',58,800); txt={'like':'LIKE','share':'SHARE','sub':'SUBSCRIBE'}[kind]; col={'like':(24,119,242),'share':(28,160,92),'sub':(225,20,30)}[kind]
    tw=d.textlength(txt,f); w_=tw+170; x=(W-w_)/2; d.rounded_rectangle((x+5,93,x+w_+5,223),65,fill=(0,0,0,110)); d.rounded_rectangle((x,85,x+w_,215),65,fill=col+(255,)); d.text((x+125,150),txt,font=f,fill='white',anchor='lm'); c=x+72; w3=(255,255,255,255)
    if kind=='like': d.rounded_rectangle((c-32,146,c-16,180),4,fill=w3); d.polygon([(c-10,178),(c-10,146),(c+4,118),(c+14,122),(c+10,142),(c+32,142),(c+26,180)],fill=w3)
    elif kind=='share': d.polygon([(c+34,148),(c,116),(c,134),(c-30,172),(c,162),(c,180)],fill=w3)
    else: d.polygon([(c-28,172),(c-20,160),(c-20,140),(c,120),(c+20,140),(c+20,160),(c+28,172)],fill=w3); d.ellipse((c-8,170,c+8,186),fill=w3)
    return np.asarray(im)
def outro(g,t):
    """t = seconds since the last sentence ended"""
    for j,k in enumerate(('like','share','sub')):
        q=t-.12-j*.42
        if q<=0: continue
        z=1+.35*np.exp(-q*9)*np.cos(q*22)
        if k=='sub' and q>.75: z-=.07*np.exp(-(q-.75)*12)*(q-.75>0)
        put(g,PILL[k],560+j*165,min(1,q*12),float(z))
def groups(n):
    k=max(1,round(n/4)); b=[round(j*n/k) for j in range(k+1)]; return list(zip(b,b[1:]))
PILL={}
def shot(a):
    i,f0=a; s=C[i]; N=round(s['dur']*FPS); q=np.load(f'{O}/p{i}.npz'); im,d=q['im'],q['d']; d4=cv2.resize(d,(W//4,H//4)); fx=s['fx']; mv=i%4; r=np.random.default_rng(i); L=label(s['when']) if s.get('when') else None; G=groups(len(s['words'])); wt=[x[0] for x in s['words']]; memo={}
    out=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-threads','1',f'{O}/c{i:02d}.mp4'],stdin=subprocess.PIPE)
    last=i==len(C)-1
    if last: PILL.update({k_:pill(k_) for k_ in('like','share','sub')})
    for f in range(N):
        u=f/max(1,N-1); t=f/FPS; T=f0/FPS+t; k=d-.45; e=u-.5
        zm,px,py=[(1.07+.15*u,14*e,0),(1.1,95*e,8*e),(1.22-.14*u,-14*e,0),(1.12+.03*u,-20*e,80*e)][mv]; px+=3*np.sin(t*1.3); py+=5*np.sin(t*.9+i)
        if 'shake' in fx or ('boom' in fx and t<.45): j=(8 if 'shake' in fx else 16*(1-t/.45)); px+=r.normal()*j; py+=r.normal()*j; zm+=.02
        z=zm*(1+.09*k*(u if mv!=2 else 1-u)); mx=(xx-W/2)/z+W/2-px*(k*1.5+.3); my=(yy-H/2)/z+H/2-py*(k*1.5+.3)
        if 'water' in fx: m=np.clip((yy/H-.5)*3,0,1); mx+=m*3.2*np.sin(yy*.035+t*3.1); my+=m*2.4*np.sin(xx*.02+yy*.03-t*2.6)
        g=cv2.remap(im,mx.astype(np.float32),my.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT); g=cv2.multiply(g,VIG,scale=1/255); g=weather(g,fx,T,d4)
        b=0
        if 'flash' in fx and .35<u<.55: b=70*((f//2)%2)*(1-abs(u-.45)*10)
        if 'thunder' in fx: b+=110*sum(np.exp(-abs(t-c)*22) for c in (.5,.68,s['dur']*.7))
        if L is not None and t<.12 and i: b+=120*(1-t/.12)
        if 'light' in fx: b+=16*u
        if b>1: g=cv2.convertScaleAbs(g,alpha=1+b/200,beta=b*.5)
        if i==0 and 'flash' in fx and u>.55: g=cv2.convertScaleAbs(g,alpha=.8)
        w=max([j for j,x in enumerate(wt) if x<=t+.05],default=0); a_,b_=next(x for x in G if x[0]<=w<x[1])
        if w not in memo: memo={w:caption([x[1] for x in s['words'][a_:b_]],w-a_)}
        if last and t>s['dur']-OUT: g=cv2.convertScaleAbs(g,alpha=1-.45*min(1,(t-s['dur']+OUT)*4)); outro(g,t-s['dur']+OUT)
        else: put(g,memo[w],1330)
        if L is not None and t<1.9: put(g,L,700,min(1,t*9,(1.9-t)*4),1+.35*max(0,1-t*7)+.03*t)
        out.stdin.write(g.tobytes())
    out.stdin.close(); assert out.wait()==0
R=np.random.default_rng(3)
def nz(d,k): x=R.normal(size=int(d*SR)+k); c=np.cumsum(x); return (c[k:]-c[:-k])[:int(d*SR)]/np.sqrt(k)
def fit(x,d): n=int(d*SR); x=x[:n]; e=np.minimum(1,np.minimum(np.arange(len(x)),len(x)-np.arange(len(x)))/(.35*SR)); return x*e
def boom(d): t=np.arange(int(2.6*SR))/SR; return (np.sin(2*np.pi*(38*t+9*(1-np.exp(-t*9))))*np.exp(-t*2)*1.2+nz(2.6,60)*np.exp(-t*5)*.35)*np.minimum(1,t*200)
def rain(d): return fit((nz(d,2)*.5+nz(d,9)*.5)*.16,d)
def wind(d): t=np.arange(int(d*SR))/SR; return fit(nz(d,45)*.2*(.6+.4*np.sin(t*1.7)),d)
def water(d): t=np.arange(int(d*SR))/SR; return fit(nz(d,22)*.18*(.8+.2*np.sin(t*5)),d)
def fire(d):
    o=nz(d,60)*.12
    for p in R.integers(0,max(1,len(o)-400),int(d*16)): o[p:p+400]+=R.normal(size=400)*np.exp(-np.arange(400)/60)*R.uniform(.1,.5)
    return fit(o,d)
def crowd(d): t=np.arange(int(d*SR))/SR; o=sum(np.sin(2*np.pi*R.uniform(110,330)*t+3*np.sin(t*R.uniform(2,7)+p))*np.clip(np.sin(t*R.uniform(3,9)+p),0,1) for p in range(22)); return fit(o*.014+nz(d,14)*.05,d)
def thunder(d): t=np.arange(int(3*SR))/SR; return np.r_[np.zeros(int(.5*SR)),nz(3,90)*np.exp(-t*1.5)*(1+np.sin(t*23)*.4)*.9]
def beat(d):
    o=np.zeros(int(d*SR)+SR); t=np.arange(int(.25*SR))/SR; x=np.sin(2*np.pi*46*t)*np.exp(-t*15)
    for b in np.arange(0,d,1.05):
        for c,g in ((0,1),(.26,.7)): p=int((b+c)*SR); o[p:p+len(x)]+=x*g
    return o
shake=lambda d:fit(nz(d,150)*.5,d); snow=wind; dust=lambda d:wind(d)*.6
def ember(d): return fire(d)*.5
def light(d): t=np.arange(int(d*SR))/SR; return fit(sum(np.sin(2*np.pi*f*t)*np.clip(np.sin(t*1.3+f),0,1) for f in (880,1108.7,1318.5))*.022,d)
def flash(d): t=np.arange(int(.5*SR))/SR; return np.r_[np.zeros(int(d*.4*SR)),np.sign(np.sin(2*np.pi*100*t))*(np.sin(2*np.pi*15*t)>0)*.12]
def sound():
    N=int(sum(s['dur'] for s in C)*SR); v=np.zeros(N+SR*5); fx=v.copy(); a=0
    for i,s in enumerate(C):
        p=int(a*SR); x=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',f'{O}/v{i}.mp3','-f','f32le','-ac','1','-ar',str(SR),'-']),np.float32); v[p:p+len(x)]+=x
        for n in s['fx']: x=globals()[n](s['dur']); fx[p:p+len(x)]+=x[:len(fx)-p]
        a+=s['dur']
    for j in range(3): # pops of the buttons at the end
        y=np.arange(int(.35*SR))/SR; x=np.sin(2*np.pi*(520+130*j)*y*(1+y))*np.exp(-y*16)*.6; p=int((a-OUT+.12+j*.42)*SR); fx[p:p+len(x)]+=x
    mu=np.zeros(N+SR*8); bar=4.2; t=np.arange(int((bar+1.6)*SR))/SR; env=np.minimum(1,np.minimum(t/1.4,(bar+1.6-t)/1.6)); hope=N/SR*.74
    for b in range(int(N/SR/bar)+1):
        at=b*bar; ch=[(57,60,64),(53,57,60),(50,57,62),(52,56,59)][b%4] if at<hope else [(53,57,60),(55,59,62),(57,60,64),(48,55,64)][b%4]; g=.6+.5*min(1,at/hope); x=0
        for m in (ch[0]-24,ch[0]-12)+ch:
            f=440*2**((m-69)/12)
            for q in (-.0025,.0025): x=x+sum(np.sin(2*np.pi*f*(1+q)*h_*t+h_)/h_**1.7 for h_ in (1,2,3,4))
        p=int(at*SR); mu[p:p+len(t)]+=x*env*g*.05
        for o,c in enumerate((0,1,2,1)*2): # soft piano line
            p=int((at+o*bar/8)*SR); y=np.arange(int(1.2*SR))/SR; f=440*2**((ch[c]+12-69)/12); mu[p:p+len(y)]+=(np.sin(2*np.pi*f*y)+.3*np.sin(4*np.pi*f*y))*np.exp(-y*3.2)*np.minimum(1,y*200)*.075*g
    e=np.sqrt(np.convolve(np.r_[v[:N]**2][::100],np.ones(130)/130,'same')); duck=1-.45*np.clip(np.interp(np.arange(N),np.arange(len(e))*100,e)/.08,0,1)
    m=v[:N]/max(1e-6,abs(v).max())*.95+fx[:N]*.36*(.5+.5*duck)+mu[:N]*.62*duck; m[-SR//2:]*=np.linspace(1,0,SR//2); m.astype(np.float32).tofile(f'{O}/a.raw')
if __name__=='__main__':
    f=0; J=[]
    for i,s in enumerate(C): J.append((i,f)); f+=round(s['dur']*FPS)
    J.sort(key=lambda j:-C[j[0]]['dur'])
    with Pool(os.cpu_count()) as p: p.map(prep,range(len(C)),1); p.map(shot,J,1)
    sound(); open(f'{O}/l.txt','w').writelines(f"file 'c{i:02d}.mp4'\n" for i in range(len(C)))
    subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-i',f'{O}/l.txt','-f','f32le','-ar',str(SR),'-ac','1','-i',f'{O}/a.raw','-af','loudnorm=I=-14:TP=-1.2','-ar','48000','-c:v','libx264','-preset','medium','-crf','21','-maxrate','9M','-bufsize','18M','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',sys.argv[3]],check=True)
