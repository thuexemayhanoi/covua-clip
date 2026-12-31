# Dựng trục thời gian giọng, nhạc nền và tiếng động (tự tổng hợp bằng mã), trộn ra tho.wav, ghi tl.json cho phần hình
# g/1..7.wav: giọng kênh (tts/giong.py), nhiệt 0,65, đọc nhanh 1,3 lần; words.json: mốc chữ đo trên bản chưa nhanh nên chia 1,3
import numpy as np,soundfile as sf,json,os
os.chdir(os.path.dirname(os.path.abspath(__file__)));SR=48000;rng=np.random.default_rng(3)
def gon(f,toi=.2,b=.26):           # rút khoảng lặng dài trong câu, trả về hàm đổi giờ
    x,_=sf.read(f);n=480;e=np.array([np.sqrt((x[i:i+n]**2).mean()) for i in range(0,len(x),n)]);k=np.where(e>.012)[0];a0=max(0,k[0]-1);giu=[];o=a0;cat=[]
    for a,c in zip(k[:-1],k[1:]):
        if (c-a)*.01>b: d=c-a-int(toi*100);m=a+int(toi*50);giu.append((o,m));o=m+d;cat.append((m*.01,d*.01))
    giu.append((o,min(len(e),k[-1]+4)));y=[]
    for p,q in giu:
        s=x[p*n:q*n].copy();f_=min(200,len(s)//4);s[:f_]*=np.linspace(0,1,f_);s[-f_:]*=np.linspace(1,0,f_);y.append(s)
    return np.concatenate(y),(lambda t:max(0,t-a0*.01-sum(min(d,max(0,t-m)) for m,d in cat)))
W={k:[(a[1]/1.3,a[2]/1.3) for a in v] for k,v in json.load(open('giong/words.json')).items()}
t=.06;G=[];TL={}
for i,sau in [('1',.13),('2',.13),('3',.05),('4',.12),('5',.14),('6',.14),('7',1.35)]:
    y,m=gon(f'g/{i}.wav');TL[i]=dict(a=round(t,3),b=round(t+len(y)/SR,3),w=[[round(t+m(p),3),round(t+m(q),3)] for p,q in W[i]] if i in W else []);G.append((t,y));t+=len(y)/SR+sau
DAI=np.ceil(t*24)/24;N=int(DAI*SR);voc=np.zeros(N)
for a,y in G: p=int(a*SR);voc[p:p+len(y)]+=y[:N-p]
env=[float(np.sqrt((voc[int(i/24*SR):int((i+1)/24*SR)]**2).mean())) for i in range(int(DAI*24))];mx=np.percentile(env,96);env=[round(min(1,e/mx),3) for e in env]
w=lambda i,k:TL[i]['w'][k][0]
S=[0,w('1',8)-.03,TL['2']['a']-.06,TL['3']['a']-.05,TL['4']['a']-.04,TL['5']['a']-.05,TL['6']['a']-.06,TL['7']['a']-.06,DAI]
S=[round(round(x*24)/24,4) for x in S];M=dict(veo=w('3',8),haio=w('3',9),bat=TL['4']['a'],batduoc=TL['4']['a']+.3,uong=w('5',8),hop1=w('6',11),hop2=w('6',13),tun7=w('7',3),den=w('7',7),ten=TL['7']['b']+.05)
json.dump(dict(dai=DAI,fps=24,canh=S,moc=M,cau=TL,env=env),open('tl.json','w'),ensure_ascii=False,indent=1)
# ---- nhạc cụ
T=lambda d:np.arange(int(d*SR))/SR
def go(f,d=.5,v=1):x=T(d);return v*(np.sin(2*np.pi*f*x)*np.exp(-x*9)+.35*np.sin(2*np.pi*f*3.93*x)*np.exp(-x*26)+.12*np.sin(2*np.pi*f*9.2*x)*np.exp(-x*60))      # mộc cầm
def gay(f,d=.45,v=1):                                                                      # dây gảy
    n=int(SR/f);b=rng.uniform(-1,1,n);y=np.zeros(int(d*SR))
    for i in range(len(y)): y[i]=b[i%n];b[i%n]=.496*(b[i%n]+b[(i+1)%n])
    return v*y
def tram(f,d=.3,v=1):x=T(d);return v*np.tanh(1.6*np.sin(2*np.pi*f*x)+.4*np.sin(4*np.pi*f*x))*np.exp(-x*7)
def lac(d=.05,v=1):x=T(d);n=rng.standard_normal(len(x));return v*np.diff(n,prepend=0)*np.exp(-x*90)*.4
def trong(v=1):x=T(.22);return v*np.sin(2*np.pi*(52*x+7*(1-np.exp(-x*28))))*np.exp(-x*16)
def vo(v=1):x=T(.13);n=rng.standard_normal(len(x));return v*.45*(n-np.convolve(n,np.ones(12)/12,'same'))*np.exp(-x*34)
nh=np.zeros((N+SR,2));F=lambda m:440*2**((m-69)/12)
def dat(y,a,p=0,b=nh,g=1):
    i=int(a*SR)
    if i<0 or i>=len(b): return
    y=y[:len(b)-i];b[i:i+len(y),0]+=y*g*np.sqrt((1-p)/2)*1.2;b[i:i+len(y),1]+=y*g*np.sqrt((1+p)/2)*1.2
bp=60/138;hoa=[(48,[60,64,67,72]),(45,[57,60,64,69]),(41,[57,60,65,69]),(43,[59,62,67,71])];gd=[[0,2,3,2,1,2,3,None],[3,2,1,2,0,None,2,3],[0,1,2,3,2,1,0,2],[2,3,2,1,3,None,1,0]]
t7=S[7]
for k in range(int(DAI/bp/2)+2):                                                            # mỗi vòng: 2 phách
    a=k*2*bp;h=hoa[k%4];toi=a>=t7-.05
    if toi: h=[(45,[57,60,64,69]),(41,[57,60,65,68])][k%2]
    dat(tram(F(h[0]-12),.36,.5),a);dat(tram(F(h[0]-5),.28,.38),a+bp)
    for j in range(8):
        n=gd[k%4][j]
        if n is not None and not(toi and j%2): dat(go(F(h[1][n]+12),.4,.19 if j%2 else .26),a+j*bp/4,.35 if j%2 else -.3)
    for j in (1,3): dat(sum(gay(F(q),.3,.09) for q in h[1][:3]),a+j*bp/2,.15)
    dat(trong(.55),a);dat(vo(.3),a+bp)
    for j in range(4): dat(lac(.05,.13 if j%2 else .2),a+j*bp/2,.5)
# ---- tiếng động
sx=np.zeros((N+SR,2))
def vut(d=.5,f0=300,f1=2600,v=1):                                                            # gió rít quét tần
    n=int(d*SR);z=rng.standard_normal(n);y=np.zeros(n);a=b=0.
    for i in range(n):
        u=i/n;f=f0*(f1/f0)**np.sin(u*np.pi*.62);g=2*np.sin(np.pi*min(f,9000)/SR);h=z[i]-a-.55*b;b+=g*h;a+=g*b;y[i]=b
    e=np.sin(np.linspace(0,1,n)*np.pi)**1.4;return v*y*e*.35
def nay(f0,f1,d=.22,v=1):x=T(d);u=x/d;f=f0+(f1-f0)*u**.6;return v*np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-x*7)*np.minimum(1,x*200)
def tich(f=2300,v=1):x=T(.05);return v*(np.sin(2*np.pi*f*x)+.6*np.sin(2*np.pi*f*1.47*x))*np.exp(-x*150)
def chuong(f,d=1.1,v=1):x=T(d);return v*sum(a*np.sin(2*np.pi*f*r*x)*np.exp(-x*k) for a,r,k in[(1,1,3.5),(.5,2.76,6),(.3,5.4,11)])
def coi(d=.32,v=1):x=T(d);return v*np.sin(2*np.pi*2350*x+9*np.sin(2*np.pi*29*x))*np.minimum(1,x*70)*np.minimum(1,(d-x)*40)*.6
def phich(v=1):x=T(.16);return v*(np.sin(2*np.pi*(90*x+6*(1-np.exp(-x*40))))*np.exp(-x*26)+.25*rng.standard_normal(len(x))*np.exp(-x*110))
def soat(d=.5,v=1):
    x=T(d);n=rng.standard_normal(len(x));n=n-np.convolve(n,np.ones(9)/9,'same');return v*n*.3*np.sin(np.linspace(0,1,len(x))*np.pi)**.5*(1+.6*np.sin(2*np.pi*(9*x+9*x*x)))
E_=lambda y,a,g=1,p=0:dat(y,a,p,sx,g)
E_(vut(S[1]+.15,180,1900),0,.75);E_(coi(),S[1]+.02,.34);E_(phich(),S[1]+.2,.6)
for k in range(5): E_(tich(2300 if k%2 else 1750),S[2]+.08+k*.29,.42,.3*(-1)**k)
E_(vut(.42,350,4200),M['veo']-.06,1.15,-.1);E_(nay(260,900,.3),M['veo']-.05,.22);E_(soat(.3),M['veo']+.3,.55);E_(phich(),M['veo']+.36,.8)
E_(chuong(1318,.5),M['haio']-.02,.13,-.3);E_(chuong(1760,.6),M['haio']+.17,.14,.3)
E_(coi(.3),M['bat']-.03,.3,.3);E_(nay(700,240,.28),M['batduoc'],.2,-.3)
for f,a in((988,0),(1175,.09),(1480,.18)): E_(chuong(f,.8),S[5]+.03+a,.09,.2)
E_(soat(.36),M['uong']+.12,.32);E_(nay(330,250,.2),M['uong']+.55,.14)
for h in('hop1','hop2'): E_(nay(300,760,.22),M[h]-.06,.32);E_(phich(),M[h]+.27,.62)
E_(chuong(1568,.7),M['hop2']+.3,.13);E_(vut(.45,200,900),S[7],.6);E_(phich(1.2),M['den']+.05,.8);E_(nay(140,95,.4),M['den']+.05,.3)
for k in range(9): E_(tich(900+60*k),M['den']+.35+k*.05,.10)
E_(phich(1.3),M['ten'],.9)
for f,a in((784,0),(988,.07),(1175,.14),(1568,.24)): E_(chuong(f,1.2),M['ten']+a,.13,.4*np.sin(a*30))
# ---- trộn: hạ nhạc dưới lời
e=np.abs(voc);k=int(.05*SR);e=np.convolve(e,np.ones(k)/k,'same');duck=1-.62*np.clip(e/.05,0,1);duck=np.convolve(duck,np.ones(k*2)/(k*2),'same')[:,None]
fo=np.ones(N);fo[-int(.35*SR):]=np.linspace(1,0,int(.35*SR))**.7
mix=voc[:,None]*1.0+nh[:N]*.2*duck+sx[:N]*.5*(.55+.45*duck);mix=np.tanh(mix*1.05)*fo[:,None];sf.write('tho.wav',mix,SR)
print('dài',DAI,'cảnh',S);print('chữ/giây',round(73/DAI,2));print(M)
