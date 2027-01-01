// Đạo diễn chung cho loạt Phố Sáu Tư: đọc tl.cau đã kèm chỉ dẫn (xem dich.py) rồi dựng từng cú máy.
// Mỗi câu lời là một cảnh: {san(S), dv:[{dung(t),khoa(t),dat(t)}], cam(t), man(x,t,P), loc(t)}
import * as THREE from 'three';import * as X from './nv.js';import {CANH2,totNho} from './canh2.js';import {NV2,BH} from './nv2.js';import {HU,chuNoi} from './hieu.js';import {MAT,buoc} from './dien2.js';import {DO,G,at} from './do.js';import './do2.js';import './do3.js';
import {em,ra,vao,nay,coc,bd,bui} from './dien.js';
const {V,PI,L,C,M,doi}=X,sn=(t,f=1,p=0)=>Math.sin((t*f+p)*2*PI),NHIP=12;
const bam=s=>{let h=7;for(const c of String(s))h=(h*31+c.charCodeAt(0))>>>0;return h};
// ---- nhân vật: [hàm dựng, loại thân, món cầm sẵn bên tay phải, vị trí tay khi cầm]
const VAI={t:{x:.19,y:.685,k:1,m:-.165,h:.955,z:1},v:{x:.235,y:.93,k:1.24,m:-.212,h:1.235,z:1.45},x:{x:.38,y:.9,k:1.5,m:-.15,h:1.16,z:1.25},c:{x:.175,y:.82,k:1.06,m:-.17,h:1.1,z:1.1},m:{x:.175,y:.8,k:1.08,m:-.17,h:1.085,z:1.1},n:{x:.175,y:.8,k:1.08,m:-.17,h:1.4,z:1.1},h:{x:.172,y:.9,k:1.05,m:-.158,h:1.19,z:1.1},d:{x:.43,y:.73,k:1.08,m:-.17,h:1.155,z:1.3}};
const mon=(o,...q)=>g=>{const h=o();doi(h,...q);g.add(h)};
const NVC={
'Tũn':[o=>X.tot('w',o),'t',null,null,mon(()=>X.khien('w'),.42,.44,.36,0,.25,.05,1)],
'Móp':[o=>X.tot('b',{lech:.22,...o}),'t'],
'Bà Hậu Sấm':[o=>X.hau('w',o),'h'],
'Vua Khệ':[o=>X.vua('w',{tocM:M.trang,rau:1,...o}),'v'],
'Xe Lù':[o=>X.xe('w',o),'x'],
'Cụ Chéo':[o=>X.tuong('w',{kinh:1,rau:1,...o}),'c',mon(X.gayDen,-.5,.04,.24,0,0,.05,1),[-.44,.5,.2]],
'Mã Bạc':[o=>X.ma('w',{kinh:1,tui:1,...o}),'m'],
'Vua Ủ':[o=>X.vua('b',o),'v',mon(()=>X.chenTra(1.2),-.34,.7,.44),[-.3,.62,.36]],
'Cô Hậu Tím':[o=>X.hau('b',{bui:1,kinh:1,...o}),'h',mon(X.thuoc,-.44,.56,.28,0,0,.18,.8),[-.42,.66,.26]],
'Tượng Lép':[o=>X.tuong('b',o),'c'],
'Mã Lò Xo':[o=>X.ma('b',{loxo:.3,...o}),'n'],
'Tích Tắc':[o=>X.dongHo(o),'d'],
'Dì Gạch':[o=>NV2['Dì Gạch'](o),'h'],'Bác Nắp':[o=>NV2['Bác Nắp'](o),'v'],'Bé Tốt Lạc':[o=>NV2['Bé Tốt Lạc']({...o,k:.8}),'t'],'Anh Họ Tũn':[o=>NV2['Anh Họ Tũn'](o),'t'],'Hậu Dự Phòng':[o=>NV2['Hậu Dự Phòng'](o),'h'],
};
const CAO={'Chuột Thóc':.96,'Vịt Cao Su':.9,'Khách Dẹt':.92,'Robot Chấm':1.9,'Ô e5 biết nói':1.35,'Nữ hoàng 1770':1.95};
// biến hình cỡ lạ: [cao khuôn mặt, hệ số lùi máy quay] đo từ hộp bao của mô hình
const CO_LA={'Tượng Lép hóa voi':[1.15,1.34],'Tũn khổng lồ':[3.6,2.7],'Tũn tí hon':[.5,1],'Bảy bản sao Tũn':[.95,1.75],'Hai Vua già đi':[1.2,1.3],'Quân cờ mặc đồ phi hành':[1.1,1.18],'Tám bà Hậu áo khác màu':[1.15,1.8],'Học sinh mọc râu':[1,1.22],'Mặt đỏ bừng vì cay':[1.2,1.18],'Quân cờ bịt khăn':[1.1,1.45],'Vua Khệ tóc mới':[1.25,1.1],'Vua Ủ mộng du':[1.25,1.1],'Vua Khệ siêu nhân':[1.35,1.15],'Xe Lù có bánh xe':[1.35,1.12],'Đàn voi cổ':[1.2,2.1],'Dân làng cổ':[.95,1.15],'Xe Lù lộn ngược':[.6,1],'Ô e5 biết nói':[1.0,1.5],'Móp hóa ấm trà':[.9,1.35]};for(const k in CO_LA)CAO[k]=CO_LA[k][0]+.35;
const loaiCua=n=>NVC[n]?VAI[NVC[n][1]]:{x:.19,y:.7,k:1,m:-.165,h:(CAO[n]||1.45)-.35,z:1};
// ---- nét mặt ngắn gọn
const MT={vui:['Mặt vui'],ngac:['Mặt ngạc nhiên'],meu:['Mặt mếu'],bam:['Mặt bặm môi'],buonngu:['Mặt díp mắt'],ranh:['Mặt cười ranh'],khoc:['Mặt khóc'],gian:['Mặt giận'],hoang:['Mặt hoảng'],nghi:['Mặt nghi ngờ'],xauho:['Mặt xấu hổ'],chong:['Mặt chóng mặt'],me:['Mặt mê tít'],guong:['Mặt cười gượng']};
const mat=(k,sp)=>{const q=MAT[MT[k][0]],o={...q.o};delete o.trai;delete o.phai;if(o.mieng)o.mieng=[o.mieng[0],o.mieng[1],o.mieng[2],sp.m+(o.mieng[3]+.17)*.6];return{o,them:q.them}};
// ---- động tác. Trả về T,P (tay trái, phải theo cỡ Tốt), xT,xP,nT,nP, chan, cui,quay,ngh, p,r,s (dời cả người), m (mặt mặc định), g (vật thêm), lac (giờ máy rung)
const noi=(t,s)=>['ha',.095,.025+.09*s];
const DONG={
dung:(t,u,s)=>({r:[0,.03*sn(t,.35),.015*sn(t,.45)],cui:.02*sn(t,.6)}),
noi:(t,u,s)=>({T:[.42,.62+.14*sn(t,.9),.3],P:[-.38,.5+.08*sn(t,.9,.4),.28],mieng:noi(t,s),cui:.05*s,r:[0,.05*sn(t,.5),.02*sn(t,.9)],m:'vui'}),
la:(t,u,s)=>({T:[.34,.96+.03*sn(t,5),.28],P:[-.34,.96+.03*sn(t,5,.3),.28],mieng:['ha',.115,.07+.07*s],cui:-.12,r:[-.05,0,.02*sn(t,6)],s:[1-.02*s,1+.04*s,1],m:'gian'}),
hoang:(t,u)=>({T:[.44,.98+.06*sn(t,3),.16],P:[-.44,.98+.06*sn(t,3,.5),.16],p:[.02*sn(t,11),.03*Math.abs(sn(t,3)),0],r:[-.04,0,.03*sn(t,4)],m:'hoang'}),
soc:(t,u)=>{const k=ra(t/.18);return{T:[.42,.5+.4*k,.2],P:[-.42,.5+.4*k,.2],p:[0,.22*Math.sin(C(t/.32,0,1)*PI),-.25*k],r:[-.16*k,0,0],s:bd(.12*Math.exp(-t*7)*Math.cos(t*26)),m:'ngac'}},
cuoi:(t,u)=>({T:[.16,.52,.34],P:[-.16,.5,.34],mieng:['ha',.12,.06+.06*Math.abs(sn(t,3))],cui:-.1+.1*Math.abs(sn(t,3)),p:[0,.03*Math.abs(sn(t,3)),0],r:[-.06,0,.04*sn(t,1.5)],mk:'cuoi',m:'vui'}),
khoc:(t,u)=>({T:[.16,.9,.3],P:[-.16,.9,.3],cui:.15,r:[.05,0,.04*sn(t,2)],p:[0,.02*Math.abs(sn(t,4)),0],m:'khoc'}),
nghi:(t,u)=>({P:[-.1,.76,.34],T:[.18,.56,.32],ngh:.14,cui:.06,r:[0,.05*sn(t,.3),0],m:'nghi'}),
chi:(t,u)=>{const k=nay(t/.2);return{T:[L(.34,.62,k),L(.4,.84,k),L(.2,.34,k)],nT:1,xT:[.3,0,-1.1*k],r:[0,.12*k,-.04*k],p:[.04*k,0,0],m:'vui'}},
chitrai:(t,u)=>{const k=nay(t/.2);return{P:[-L(.34,.62,k),L(.4,.84,k),L(.2,.34,k)],nP:1,xP:[.3,0,1.1*k],r:[0,-.12*k,.04*k],p:[-.04*k,0,0],m:'vui'}},
chimay:(t,u)=>{const k=nay(t/.2);return{T:[L(.34,.1,k),L(.4,.74,k),L(.2,.58,k)],nT:1,xT:[1.25*k,0,0],cui:.04,r:[.08*k,0,0],m:'ranh'}},
chilen:(t,u)=>{const k=nay(t/.2);return{T:[L(.34,.36,k),L(.4,1.1,k),.16],nT:1,cui:-.2*k,ny:.6,m:'ngac'}},
vay:(t,u)=>({P:[-.46,1.0+.05*sn(t,3),.12],xP:[0,0,.35+.5*sn(t,3)],kP:'mo',r:[0,0,.03*sn(t,1.5)],m:'vui'}),
votay:(t,u)=>{const k=Math.abs(sn(t,2.4)),x=.05+.22*k;return{T:[x,.68,.44],P:[-x,.68,.44],xT:[0,0,.7],xP:[0,0,-.7],p:[0,.05*k,0],m:'vui'}},
gio:(t,u)=>{const h=Math.abs(sn(t,1.6));return{T:[.36,1.08+.05*sn(t,3),.1],P:[-.36,1.08+.05*sn(t,3,.5),.1],p:[0,.16*h,0],s:bd(.07*(h-.5)),chan:buoc(0,.02,.05),m:'vui'}},
om:(t,u)=>({T:[.16,.6,.46],P:[-.16,.6,.46],r:[.05,0,.05*sn(t,.8)],m:'me'}),
khoanh:(t,u)=>({T:[-.02,.56,.34],P:[.02,.6,.32],xT:[0,0,1.1],xP:[0,0,-1.1],r:[-.04,.04*sn(t,.3),0],cui:-.05,m:'bam'}),
hong:(t,u)=>({T:[.3,.46,.02],P:[-.3,.46,.02],cT:[.22,0,0],cP:[-.22,0,0],r:[-.05,0,.02*sn(t,.6)],cui:-.06,m:'bam'}),
run:(t,u)=>({T:[.15,.58,.34],P:[-.15,.58,.34],p:[.011*sn(t,11),0,0],r:[0,0,.018*sn(t,7)],mieng:['gong',.085,.04],m:'hoang'}),
nguoc:(t,u)=>{const k=em(t/.5);return{T:[.42,.95,.1],P:[-.42,.95,.1],p:[0,1.5*k+.3*Math.sin(k*PI),0],r:[0,0,PI*k+.05*sn(t,.8)*k],m:'hoang'}},
ngu:(t,u)=>({cui:.32+.05*sn(t,.35),T:[.26,.36,.16],r:[.05,0,.05*sn(t,.3)],mi:[.99,0],mieng:['o',.03,.03],m:'buonngu',zz:1}),
ngap:(t,u)=>{const k=Math.sin(C((t%2.4)/2,0,1)*PI)**.7;return{P:[-L(.36,.06,k),L(.45,.8,k),L(.2,.3,k)],kP:'mo',mieng:['o',.03+.05*k,.03+.085*k],mi:[k>.35?.99:.5,0],cui:-.14*k,s:[1-.02*k,1+.05*k,1],m:'buonngu'}},
uong:(t,u)=>{const v=Math.sin(C((t%2.2)/2,0,1)*PI)**2;return{T:[L(.34,.12,v),L(.58,.84,v),L(.34,.36,v)],cui:-.14*v,vat:['Chén trà',L(.36,.1,v),L(.55,.83,v),L(.44,.42,v),-.5*v,.6],mi:[L(.25,.8,v),0],m:'vui'}},
an:(t,u)=>{const v=Math.abs(sn(t,1.1));return{P:[-L(.28,.08,v),L(.56,.8,v),.38],mieng:['ha',.07,.03+.06*(1-v)],cui:.06*v,m:'vui'}},
nhin:(t,u)=>({quay:.5*Math.sin(t*2.4),nx:Math.sin(t*2.4),r:[0,.12*Math.sin(t*2.4),0],m:'nghi'}),
nup:(t,u)=>{const k=em(t/.2);return{T:[.17,1.0,.14],P:[-.17,1.0,.14],s:[1+.08*k,1-.3*k,1+.08*k],p:[.012*sn(t,9),0,0],cui:.25*k,m:'hoang'}},
guc:(t,u)=>{const k=em(t/.45);return{cui:.35*k,r:[.22*k,0,0],T:[.26,.3,.24],P:[-.26,.3,.24],p:[0,-.02*k,0],m:'meu'}},
cuichao:(t,u)=>{const k=Math.sin(C(t/1.3,0,1)*PI)**.6;return{r:[.5*k,0,0],cui:.2*k,T:[.24,.4,.2],P:[-.05,.56,.3],m:'vui'}},
lay:(t,u)=>{const k=Math.abs(sn(t,.55));return{r:[.45*k,0,0],cui:.2*k,T:[.06,.72,.36],P:[-.06,.72,.36],m:'guong'}},
nga:(t,u)=>{const k=vao(C(t/.34,0,1)),q=t-.34;return{T:[.42,.95,.15],P:[-.42,.95,.15],p:[0,.17*k,-.35*k],r:[-1.4*k+(q>0?.16*Math.exp(-q*5)*Math.cos(q*22):0),0,.1*k],mk:q>0?'xoan':undefined,chan:{chanT:[.13,.2*k,.12*k,-.6*k],chanP:[-.13,.32*k,.2*k,-.8*k]},lac:.34,bui:[.34,-.5],m:'chong'}},
ngasap:(t,u)=>{const k=vao(C(t/.36,0,1)),q=t-.36;return{T:[.4,1.0,.2],P:[-.4,1.0,.2],p:[0,.16*k,.3*k],r:[1.42*k-(q>0?.1*Math.exp(-q*6)*Math.cos(q*20):0),0,0],lac:.36,bui:[.36,.5],m:'meu'}},
nhay:(t,u)=>{const h=coc(t,.25,.36,.5);return{T:[.38,.5+.55*C(h.y*2,0,1),.14],P:[-.38,.5+.55*C(h.y*2,0,1),.14],p:[0,h.y,-.9+.9*h.k],s:bd(h.s),bui:[.61,0],lac:.61,m:'vui'}},
nhaycao:(t,u)=>{const q=(t%.72)/.72,y=.55*4*q*(1-q);return{T:[.36,.8+.25*q,.14],P:[-.36,.8+.25*q,.14],p:[0,y,0],s:bd(.14*Math.sin(q*PI)-.1*Math.exp(-q*14)),m:'vui'}},
nhayL:(t,u)=>{const a=C(t/.5,0,1),b=C((t-.52)/.24,0,1),y=1.35*4*a*(1-a)+.35*4*b*(1-b);return{T:[.42,.95,.14],P:[-.42,.95,.14],p:[L(-1.1,.0,em(a))+0*b,y,L(-1.4,-.5,em(a))+.5*em(b)],r:[-.2*Math.cos(a*PI)*(a<1),0,-.12*Math.sin(a*PI)],s:bd(b>=1?-.16*Math.exp(-(t-.76)*10)*Math.cos((t-.76)*28):.1*Math.sin(a*PI)),bui:[.76,0],lac:.76,m:'vui'}},
di:(t,u)=>{const k=C(t/1.1,0,1),di=k<1;return{p:[L(-1.5,0,k),di?.035*Math.abs(sn(t,2)):0,0],r:[0,di?.95:.95*(1-em((t-1.1)/.25)),.03*sn(t,2)*di],chan:di?buoc(t*2,.13,.08):undefined,T:[.3,.45,.22*sn(t,2)*di+.05],P:[-.3,.45,-.22*sn(t,2)*di+.05],m:'vui'}},
dira:(t,u)=>{const k=C((t-.15)/1.5,0,1);return{p:[2.3*k,.035*Math.abs(sn(t,2)),0],r:[0,1.1*em(t/.2),.03*sn(t,2)],chan:buoc(t*2,.13,.08),T:[.3,.45,.22*sn(t,2)],P:[-.3,.45,-.22*sn(t,2)],m:'vui'}},
dideu:(t,u)=>({p:[0,.035*Math.abs(sn(t,1.9)),0],r:[0,.5,.035*sn(t,1.9)],chan:buoc(t*1.9,.14,.09),T:[.3,.48,.24*sn(t,1.9)],P:[-.3,.48,-.24*sn(t,1.9)],theo:.9,m:'vui'}),
chay:(t,u)=>({p:[L(-.5,.5,u),.07*Math.abs(sn(t,3)),0],r:[.16,.75,.04*sn(t,3)],chan:buoc(t*3,.24,.16),T:[.32,.58,.32*sn(t,3)],P:[-.32,.58,-.32*sn(t,3)],bl:1,theo:2.6,m:'hoang'}),
vut:(t,u)=>{const k=C((t-.12)/.3,0,1),q=t-.42;return{p:[L(-2.6,0,ra(k)),0,0],r:[0,.9*(1-em(q/.3)),q<0?-.3*Math.sin(k*PI):.2*Math.exp(-q*7)*Math.cos(q*20)],T:[.5,.75,-.1],P:[-.5,.55,.2],vet:1,bui:[.42,0],m:'vui'}},
vutra:(t,u)=>{const k=vao(C((u-.5)/.36,0,1));return{p:[3.2*k,0,0],r:[0,1.0*em(t/.25),u<.5?.1+.03*Math.sin(t*16):-.3*k],T:[.4,.7,.3],P:[-.4,.6,-.2],bui:[.4,0],m:'bam'}},
roi:(t,u)=>{const k=vao(C(t/.42,0,1)),q=t-.42;return{T:[.42,1.05,.1],P:[-.42,1.05,.1],p:[0,4.2*(1-k),0],s:bd(q>0?-.34*Math.exp(-q*7)*Math.cos(q*22):.12),r:[0,0,.15*(1-k)],lac:.42,bui:[.42,0],mk:q>0&&q<.9?'xoan':undefined,m:'hoang'}},
bay:(t,u)=>({T:[.46,.9,.1],P:[-.46,.85,.15],p:[.1*sn(t,.23),.55+.12*sn(t,.35),0],r:[.12*sn(t,.21),.4*sn(t,.16),.22*sn(t,.19)],chan:{chanT:[.14,.02,.1+.05*sn(t,.7),.4],chanP:[-.13,.05,-.08,.6]},m:'ngac'}),
xoay:(t,u)=>({r:[0,t*7,0],T:[.55,.72,0],P:[-.55,.72,0],m:'chong'}),
xoaycham:(t,u)=>({r:[0,2*PI*em(t/1.6),0],T:[.5,.7,.1],P:[-.5,.7,.1],m:'me'}),
mua:(t,u)=>({T:[.4,.8+.25*sn(t,1.6),.2],P:[-.4,.8-.25*sn(t,1.6),.2],p:[.1*sn(t,.8),.06*Math.abs(sn(t,1.6)),0],r:[0,.3*sn(t,.8),.08*sn(t,1.6)],chan:buoc(t*1.6,.02,.1),m:'vui'}),
day:(t,u)=>({T:[.24,.66,.5],P:[-.24,.66,.5],r:[.22,.7,0],p:[.06*sn(t,.9),0,0],chan:buoc(t*1.2,.12,.05),mieng:['gong',.09,.045],m:'bam'}),
keo:(t,u)=>({T:[.1,.6,.5],P:[-.1,.56,.46],r:[-.25-.05*sn(t,1),.7,0],p:[-.08*sn(t,1),0,0],mieng:['gong',.09,.045],m:'bam'}),
be:(t,u)=>({T:[.3,1.38,.1],P:[-.3,1.38,.1],cT:[.2,-.12,0],cP:[-.2,-.12,0],r:[0,0,.03*sn(t,.8)],p:[0,.02*Math.abs(sn(t,1.6)),0],ny:.5,tren:1,mieng:['bum',.06,.03],m:'bam'}),
cam:(t,u)=>({T:[.16,.6,.42],P:[-.16,.6,.42],r:[0,.04*sn(t,.5),0],truoc:1,m:'vui'}),
giolen:(t,u)=>{const k=nay(t/.22);return{P:[-L(.32,.3,k),L(.45,1.06,k),.2],cao:1,r:[-.04,0,-.03],m:'vui'}},
viet:(t,u)=>({P:[-.3+.07*sn(t,2.3),.72+.05*sn(t,3.1),.42],cui:.08,quay:-.15,m:'bam'}),
dam:(t,u)=>{const q=t%.5,k=q<.12?em(q/.12):1-em((q-.12)/.3);return{P:[-L(.3,.12,k),L(.7,.66,k),L(.1,.56,k)],r:[0,.25*k,0],m:'gian'}},
bienhinh:(t,u)=>({r:[0,t*14*Math.exp(-t*1.2),0],s:[1+.1*sn(t,6),1+.15*sn(t,6,.5),1],T:[.5,.95,.1],P:[-.5,.95,.1],m:'ngac'}),
lon:(t,u)=>{const k=nay(t/.5);return{kk:L(.6,1.35,k),T:[.4,.9,.1],P:[-.4,.9,.1],m:'ngac'}},
nho:(t,u)=>{const k=ra(t/.5);return{kk:L(1,.45,k),T:[.4,.9,.1],P:[-.4,.9,.1],m:'hoang'}},
quaylung:(t,u)=>({r:[0,PI+.05*sn(t,.5),0],T:[.3,.4,.1],P:[-.3,.4,.1],m:'bam'}),
ngoi:(t,u)=>({p:[0,-.2,0],chan:{chanT:[.16,.2,.34,-.2],chanP:[-.16,.2,.34,-.2]},T:[.24,.36,.3],P:[-.24,.36,.3],r:[0,.03*sn(t,.3),0],m:'vui'}),
namra:(t,u)=>({p:[0,.2,-.2],r:[-1.45,0,.1],mi:[.99,0],mieng:['o',.03,.03],T:[.3,.4,.1],P:[-.3,.4,.1],zz:1,m:'buonngu'}),
};
export const TEN_DONG=Object.keys(DONG),TEN_MAT=Object.keys(MT),TEN_NV=[...Object.keys(NVC)];
const bop=(sp,h)=>h&&[Math.sign(h[0]||1)*(sp.x+(Math.abs(h[0])-.19)*sp.k),sp.y+(h[1]-.685)*sp.k,(h[2]||0)*sp.z*sp.k**.5];
const coDo={};const cua=(n)=>coDo[n]??=(()=>{const b=new THREE.Box3().setFromObject(DO[n](),true),s=b.getSize(V(0,0,0)),c=b.getCenter(V(0,0,0));return{s:[s.x,s.y,s.z],c:[c.x,c.y,c.z],l:Math.max(s.x,s.y,s.z),y0:b.min.y}})();
const DOI={'Vương miện':.52,'Mũ ngủ':.5,'Mũ có đồng hồ':.5,'Mũ bảo vệ':.52,'Mũ phi hành':.66,'Kính râm':.62,'Mặt nạ trộm':.42,'Khăn bịt mắt':.52,'Áo choàng siêu nhân':1};
// một diễn viên trong cú máy
function dienVien(a,i,c,E,tam){const ten=a.ten,spc=NVC[ten],sp=loaiCua(ten),lam=a.lam.filter(k=>DONG[k]),mk=a.lam.filter(k=>MT[k]),t0=c.a,dur=Math.max(.5,c.b-c.a),pha=(bam(c.id+ten+i)%100)/100,lat=a.huong===-1?-1:1;
 const tinh=t=>{const q={p:[0,0,0],r:[0,0,0],s:[1,1,1]},u=C((t-t0)/dur,0,1),s=E(t);for(const k of lam.length?lam:['dung']){const r=DONG[k](t-t0,u,s);for(const n of['p','r'])if(r[n])r[n]=r[n].map((v,j)=>v+q[n][j]);if(r.s)r.s=r.s.map((v,j)=>v*q.s[j]);Object.assign(q,r)}if(a.noi&&!q.mieng)q.mieng=noi(t,s);return q};
 const dai=a.nhom;
 const dat=t=>{const q=tinh(t),k=(a.k||1)*(q.kk||1)*1.14,ty=t-t0,thở=.008*sn(ty,.55,pha);let[x,y,z]=q.p,[rx,ry,rz]=q.r;x*=lat;ry*=lat;rz*=lat;return{p:[tam.x+a.x+x,tam.y+(a.y||0)+Math.max(-.3,y),tam.z+a.z+z],r:[rx,a.ry+ry,rz],k,s:[q.s[0]*(1-thở*.5),q.s[1]*(1+thở),q.s[2]*(1-thở*.5)]}};
 if(!spc){ // nhân vật phụ, biến hình: dựng một lần, chỉ dời
  const f=BH[ten]||NV2[ten];return{ten,sp,dat,dung:()=>f({}),khoa:()=>'tinh'}}
 const tayCo=a.cam?.length;
 const dung=t=>{const q=tinh(t),u=t-t0,km=mk[0]||q.m||'vui',mm=mat(km,sp),o={...mm.o};
  if(!mk.length&&(km==='vui')&&!q.mieng&&!a.noi)o.mieng=['cuoi',.085,.04,sp.m];
  if(q.mieng&&(!mk.length||a.noi||['ngap','ngu','uong'].some(k=>lam.includes(k))))o.mieng=[...q.mieng.slice(0,3),sp.m];
  if(q.mk&&!mk.length)o.mat=q.mk;if(q.mi)o.mi=q.mi;
  const nh=o.nhin||[0,0];o.nhin=[C((a.nx||0)*lat+nh[0]*.5+(q.nx||0),-1,1)*1,C(nh[1]+(q.ny||0)+.08*sn(u,.3,pha),-.8,.8)];
  const nc=(u+pha*2.3)%2.6;if(!o.mat&&nc<.1&&!(o.mi?.[0]>.6))o.mi=[.98,0];
  let T=q.T,P=q.P;const giuP=!P&&spc[2]&&!tayCo;if(giuP)P=null;
  if(a.cam?.length&&!q.tren&&!q.truoc&&!q.cao){P=[-.27,.62+.02*sn(u,.8),.42]}
  if(lat<0){[T,P]=[P&&[-P[0],P[1],P[2]],T&&[-T[0],T[1],T[2]]]}
  const l=lat<0?['P','T']:['T','P'];
  if(T)o.trai=bop(sp,T);if(P)o.phai=bop(sp,P);if(giuP&&lat>0){o.phai=spc[3];o.namP=1}
  for(const[n,m]of[['xT','x'+l[0]],['xP','x'+l[1]]])if(q[n])o[m]=lat<0?[q[n][0],-q[n][1],-q[n][2]]:q[n];for(const[n,m]of[['cT','cong'+l[0]],['cP','cong'+l[1]]])if(q[n])o[m]=lat<0?[-q[n][0],q[n][1],q[n][2]]:q[n];if(q.nT)o['nam'+l[0]]=1;if(q.nP)o['nam'+l[1]]=1;if(q.kP)o['k'+l[1]]=q.kP;
  if(q.chan&&!['h','c'].includes(spc[1]))for(const n of['chanT','chanP']){const b=q.chan[n];if(b)o[n]=[b[0]*(spc[1]==='x'?1.9:spc[1]==='v'?1.3:1),...b.slice(1)]}
  if(q.cui)o.cui=q.cui;if(q.quay)o.quay=q.quay*lat;if(q.ngh)o.ngh=q.ngh*lat;if(a.noi)o.cui=(o.cui||0)+.05*E(t);
  const g=new THREE.Group(),n=spc[0](o);g.add(n);if(giuP&&lat>0)spc[2](g);if(spc[4]&&!q.T&&!q.P&&!tayCo&&lat>0)spc[4](g);
  if(mm.them&&n.dau)g.add(X.quanhDau(n,mm.them(u+pha)));
  if(q.zz){const k=(u*.6+pha)%1;g.add(at(chuNoi('Zzz',.3+.16*k,'#bfe6ff'),.42+.3*k,sp.h+.4+.55*k,.1,0,0,-.15,Math.sin(k*PI)+.01))}
  if(q.vat){const[m,x,y,z,rx,k]=q.vat,d=DO[m](),p=bop(sp,[x,y,z]);doi(d,p[0]*lat,p[1]-.02,p[2],rx,0,0,k*(sp.k**.5));g.add(d)}
  for(const[j,m]of(a.cam||[]).entries()){const d=DO[m](),b=cua(m);let k,p,r=[0,0,0];
   if(q.tren){k=Math.min(1.1,1.5/b.l);p=[0,sp.y+(1.4-.685)*sp.k-b.y0*k,.06]}
   else if(q.truoc){k=Math.min(1,.78/b.l);p=[0,sp.y+(.6-.685)*sp.k-b.c[1]*k+.04,.46*sp.z]}
   else{k=Math.min(1,(q.cao?.72:.56)/b.l);const h=bop(sp,q.P&&(q.cao)?q.P:[-.27,.62+.02*sn(u,.8),.42]);p=[h[0]*lat-b.c[0]*k,h[1]-b.c[1]*k+b.s[1]*k*.32,h[2]+.08]}
   doi(d,...p,...r,k);g.add(d)}
  for(const m of a.doi||[]){if(!n.dau)continue;const d=DO[m](),k=DOI[m]||.5,hk=sp.h/.955,y=m.startsWith('Kính')||m.startsWith('Mặt')||m.startsWith('Khăn')?-.02:.2;const q2=new THREE.Group();const b=cua(m);doi(d,-b.c[0]*k,y-(m.startsWith('Kính')||m.startsWith('Mặt')||m.startsWith('Khăn')?b.c[1]*k:b.y0*k),m.startsWith('Kính')||m.startsWith('Mặt')?.2:0,0,0,0,k);q2.add(d);n.dau.add(q2)}
  return g};
 return{ten,sp,dat,dung,khoa:t=>Math.floor((t-t0)*NHIP+1e-4),luong:t=>t0+Math.floor((t-t0)*NHIP+1e-4)/NHIP+.5/NHIP,lac:lam.map(k=>DONG[k](.01,0,0)).find(r=>r.lac)?.lac,phu:lam.map(k=>DONG[k](.01,0,0))}}
// đám đông nhẹ: mỗi người dựng một lần, nhảy lệch pha
function damDong(phe,c,tam,lam,z=-1.5,so=6){return Array.from({length:so},(_,i)=>{const x=(i-(so-1)/2)*.62+.12*((i*7)%3-1),zz=z-.55*(i%2),vui=!lam.some(k=>['hoang','run','soc'].includes(k)),p=(i*.37)%1;return{khoa:()=>'dd',dung:()=>totNho(phe==='hon'?(i%2?'w':'b'):phe,{nhin:-Math.sign(x)*.6,lech:(i%3-1)*.2,ha:.5+.25*(i%3),tay:i%3===0?1:i%3===1?-1:0}),dat:t=>{const u=t-c.a,y=vui?.14*Math.abs(sn(u,1.4,p)):0;return{p:[tam.x+x+(vui?0:.025*sn(u,9,p)),tam.y+y,tam.z+zz],r:[0,-x*.18+(lam.includes('quaylung')?PI:0),vui?.05*sn(u,.7,p):0],k:1.05,s:bd(vui?.08*(Math.abs(sn(u,1.4,p))-.4):0)}}}})}
// đạo cụ đứng riêng
function datDo(d,i,c,tam){const b=cua(d.ten),t0=c.a;const k=d.k||(b.l<.42?1.5:b.l<.75?1.2:b.l>3.2?3.0/b.l:1),x=d.x??(b.l>1.25?0:(i%2?-1:1)*.95),z=d.z??(b.l>1.25?-1.35-b.s[2]*k*.3:.25),lam=d.lam||'';const nhip=/Quạt công|Cối xay|Xe cứu/.test(d.ten);
 return{khoa:()=>'do',dung:()=>{const g=new THREE.Group(),o=DO[d.ten]();doi(o,-b.c[0]*k,(d.noi?0:-b.y0*k),0,0,0,0,k);g.add(o);return g},dat:t=>{const u=t-t0;let p=[tam.x+x,tam.y+(d.y||0),tam.z+z],r=[0,d.ry??-x*.18,0],s=[1,1,1],kk=1;
  if(lam==='roi'){const v=vao(C(u/.4,0,1)),q=u-.4;p[1]+=4*(1-v);s=bd(q>0?-.25*Math.exp(-q*8)*Math.cos(q*24):0)}
  if(lam==='nay')kk=Math.max(.001,nay(u/.28));if(lam==='rung'){p[0]+=.03*sn(u,11);r[2]=.03*sn(u,9)}if(lam==='xoay')r[1]+=u*2.4;if(lam==='lac')r[2]=.16*sn(u,.9);
  if(lam==='bay'){p[1]+=1.1+.14*sn(u,.5);r[1]+=.5*sn(u,.25)}if(lam==='chay')p[0]+=L(-3.4,3.4,C(u/Math.max(1.2,c.b-c.a),0,1));if(lam==='chaytoi')p[2]+=L(-5,0,ra(C(u/.9,0,1)));if(lam==='do'){const v=vao(C((u-.25)/.4,0,1));r[2]=-1.35*v;p[1]+=.1*v}
  if(lam==='nhay')p[1]+=.3*Math.abs(sn(u,1.2));if(lam==='to')kk=L(.6,1.35,em(u/1.2));if(lam==='nho')kk=L(1,.4,em(u/1.0));
  return{p,r,s,k:kk}}}}
// hiệu ứng quanh nhân vật đầu (hoặc chỗ chỉ định)
function hieuUng(h,c,tam,A){const t0=c.a,dur=Math.max(.6,Math.min(h.dai||c.b-c.a,3.2)),f=HU[h.ten],uu=t=>{const u=(t-t0-(h.tre||0))/dur;return u<0?-1:Math.min(.999,u)},goc=()=>h.x!==undefined?[tam.x+h.x,tam.y+(h.y||0),tam.z+(h.z||0)]:A?[tam.x+A.x,tam.y+(A.y||0),tam.z+A.z]:[tam.x,tam.y,tam.z];
 const goi=(u,day)=>{const cu=globalThis.HU_RONG;globalThis.HU_RONG=day?0:1;try{return f(u,h.o||{})||{}}finally{globalThis.HU_RONG=cu}};
 return{khoa:t=>Math.floor((t-t0)*NHIP+1e-4),luong:t=>t0+Math.floor((t-t0)*NHIP+1e-4)/NHIP+.5/NHIP,dung:t=>{const u=uu(t),g=new THREE.Group();if(u<0)return g;const r=goi(u,h.ca);if(r.g){r.g.scale.multiplyScalar(h.k||1.14);g.add(r.g)}if(h.ca&&r.nv){const q=new THREE.Group(),d=r.dv||{};q.add(r.nv);q.position.set(...(d.p||[0,0,0]));q.rotation.set(...(d.r||[0,0,0]));q.scale.set(...(d.s||[1,1,1]).map(v=>v*1.14));g.add(q)}return g},dat:()=>({p:goc()}),
  man:(x,t,P)=>{const u=uu(t);if(u<0)return;const r=goi(u,0);r.man?.(x,1080,1920,v=>P(v.clone?v.clone().multiplyScalar(h.k||1.14).add(V(...goc())):V(...v)))},loc:t=>{const u=uu(t);return u<0?'':goi(u,0).loc||''}}}
// ---- chỗ đứng theo số người
const CHO={1:[[0,0,.06]],2:[[-.6,0,.3],[.6,-.04,-.3]],3:[[-.84,-.32,.38],[.84,-.32,-.38],[0,.28,0]],4:[[-.5,.2,.25],[.5,.2,-.25],[-.95,-1.0,.3],[.95,-1.0,-.3]],5:[[-.5,.25,.2],[.5,.25,-.2],[0,-.85,0],[-1.05,-1.0,.3],[1.05,-1.0,-.3]]};
// sân: chỉnh tâm diễn cho từng bối cảnh {x,z,y,xa: máy lùi tối đa}
const SAN={'Lớp học':{x:0,z:1.0},'Tháp Xe bên trong':{x:0,z:3.4},'Toàn cảnh phố':{trong:1}};
export function DIEN_TAP(tl){
 CANH2.vang=1;const E=t=>{const i=C(t*24-.5,0,tl.env.length-1.001),a=Math.floor(i);return L(tl.env[a],tl.env[a+1]??0,i-a)},KHO_SAN={};
 return tl.cau.map((c,ci)=>{const K={tam:{x:0,y:0,z:0}},nguoi=(c.nv||[]).filter(a=>!a.nhom),nhom=(c.nv||[]).filter(a=>a.nhom),dur=Math.max(.5,(tl.canh[ci+1]??tl.dai)-c.a),h0=bam(tl.ma+c.id);
  const cho=CHO[Math.min(5,Math.max(1,nguoi.length))];nguoi.forEach((a,i)=>{const q=cho[i]||[0,-1.2,0];a.x=a.cx??q[0];a.z=a.cz??q[1];a.ry=a.cry??(a.cx!==undefined?-a.cx*.45:q[2]);a.nx=nguoi.length>1?-Math.sign(a.x)*.35:.1});
  let dv=[],A=[];
  const san=async S=>{const k=await CANH2[c.san](S,.5625),q=SAN[c.san]||{},vt=k.vt||[[0,0]];const x=q.x??vt.reduce((s,v)=>s+v[0],0)/vt.length,z=q.z??vt.reduce((s,v)=>s+v[1],0)/vt.length,y=q.y??(vt[0][2]||0);Object.assign(K.tam,{x:C(x,-.3,.3),y,z});K.k=k;KHO_SAN[c.san]={tam:{...K.tam},k};return k};
  const nap=()=>{const q=KHO_SAN[c.san];if(q){Object.assign(K.tam,q.tam);K.k=q.k}};
  const tam=K.tam;A=nguoi.map((a,i)=>dienVien(a,i,c,E,tam));dv.push(...A);for(const a of nhom)dv.push(...damDong(a.phe,c,tam,a.lam,a.cz??(nguoi.length?-1.5:-.2),a.so||(nguoi.length?6:5)));
  const D=(c.do||[]).map((d,i)=>datDo(d,i,c,tam)),H=(c.hu||[]).map(h=>hieuUng(h,c,tam,nguoi[h.ai||0]));dv.push(...D,...H);
  // bụi và vệt tốc độ kèm động tác
  A.forEach((a,i)=>{for(const r of a.phu||[]){if(r.bui)dv.push({khoa:t=>Math.floor((t-c.a)*NHIP),dung:t=>bui(0,0,t-c.a-r.bui[0],.95),dat:()=>({p:[tam.x+nguoi[i].x,tam.y,tam.z+nguoi[i].z+r.bui[1]]})});
   if(r.vet)dv.push({khoa:t=>Math.floor((t-c.a)*24),dung:t=>{const g=new THREE.Group(),u=(t-c.a)/.55;if(u>0&&u<1)for(let j=0;j<8;j++){const l=1.7*Math.sin(u*PI);g.add(X.mk(new THREE.CapsuleGeometry(.018,l,4,6),M.lap,[L(-2.4,-.2,u)-l/2,.25+.17*j,.3*Math.sin(j*2)],[0,0,PI/2]))}return g},dat:()=>({p:[tam.x+nguoi[i].x,tam.y,tam.z+nguoi[i].z]})})}});
  // ---- máy quay
  const so=nguoi.length,chinh=nguoi[c.caim??Math.max(0,nguoi.findIndex(a=>a.noi))]||nguoi[0],ac=chinh&&A[nguoi.indexOf(chinh)];let kieu=c.cam;if(!kieu){if(!so)kieu='rong';else if(so===1)kieu=['vua','can','vua','thap','vua','can'][(ci+h0)%6];else if(nguoi.some(a=>a.noi))kieu=(ci%2)?'can':'trung';else kieu=['trung','trung','thap','trung','nghieng','trung'][(ci+h0)%6]}
  const cao=nguoi.some(a=>a.lam.some(k=>['nhayL','nhaycao','roi','nguoc','bay','be'].includes(k))),cam1=chinh?.cam?.length&&!chinh.lam.includes('be')?1:0;if(c.hoi||c.dk)kieu='hoi';const dai=c.lac??A.map(a=>a.lac).find(Boolean),chieu=(h0>>3)%2?1:-1,kd=['day','lui','ngang','day','vong'][(h0>>5)%5],rongD=(nhom.length&&so<2?6.6:so<=1?4.7:so===2?6.1:so===3?6.9:7.6)*Math.max(1,1+(Math.max(0,...nguoi.map(a=>Math.abs(a.x)))-.72)*.62);
  const TO=Math.max(1,...nguoi.map(a=>(CO_LA[a.ten]?.[1]||1)*Math.max(1,a.k||1)));
  const cam=t=>{const u=C((t-c.a)/dur,0,1),e=em(u),q=t-c.a,k=K.k||KHO_SAN[c.san]?.k||{p:[0,2,9],n:[0,1.6,0],f:37};
   if(SAN[c.san]?.trong||kieu==='toan'){const p=k.p,n=k.n;return{p:[p[0]*L(1.02,.93,e),p[1]*L(1.02,.95,e),p[2]*L(1.02,.93,e)],n,f:k.f||37}}
   let D0,ny,px=0,py,f=35,nx=0,ng=0,nz=0;const ch=chinh||{x:0,z:0},hy=ac?ac.sp.h*(chinh.k||1)*1.14:1.1;
   if(kieu==='can'){const v=ac?ac.dat(t).p:[tam.x,tam.y,tam.z];D0=2.75+.3*cam1;nx=C(v[0]-tam.x,-1.6,1.6)-.13*cam1;ny=hy-.16+C(v[1]-tam.y,0,1.2)*.8;py=ny+.12;px=nx+chieu*.35;nz=ch.z}
   else if(kieu==='mat'){D0=2.0;nx=ch.x;ny=hy-.09;py=ny+.03;px=nx+chieu*.12;nz=ch.z}
   else if(kieu==='vua'){const v=ac?ac.dat(t).p:[0,0,0];D0=4.5+.3*cam1;nx=-.1*cam1+ch.x*.9+C(v[0]-tam.x-ch.x,-2,2)*.45;ny=.84+C(v[1]-tam.y,0,1.4)*.45;py=1.25;px=nx+chieu*.55;nz=ch.z}
   else if(kieu==='do'){const d=(c.do||[])[0],b=d&&cua(d.ten),kk=d&&(d.k||(b.l<.42?1.5:b.l<.75?1.2:b.l>3.2?3/b.l:1)),x=d?(d.x??(b.l>1.25?0:.95)):0,z=d?(d.z??(b.l>1.25?-1.35-b.s[2]*kk*.3:.25)):0;D0=d?Math.max(2.2,Math.max(b.s[0]*1.9,b.s[1]*1.15)*kk*1.9):4;nx=x;ny=(d?.y||0)+(b?b.s[1]*kk*.42:.7)+(d?.lam==='bay'?1.1:0);py=ny+.45;px=nx+chieu*.4;nz=z}
   else if(kieu==='hoi'){D0=so>1?7.2:6.3;ny=1.72;py=1.7;px=chieu*.3}
   else if(kieu==='rong'){const p=k.p||[0,2,9],n=k.n||[0,1.6,0];return{p:[p[0]+chieu*L(.45,-.15,e),p[1]+L(.1,0,e),p[2]*L(1,.94,e)],n:[n[0],n[1]-.1,n[2]],f:k.f||37}}
   else if(kieu==='cao'){D0=rongD*.9;ny=.66;py=rongD*.66;px=chieu*.9}
   else if(kieu==='thap'){D0=rongD*.92;ny=1.02;py=.42;px=chieu*.7}
   else if(kieu==='nghieng'){D0=rongD*.95;ny=.92;py=1.35;px=chieu*1.1;ng=chieu*.1}
   else if(kieu==='lao'){D0=L(rongD*1.35,rongD*.86,ra(q/.5));ny=.95;py=L(1.9,1.25,ra(q/.5))}
   else{D0=rongD;ny=.92;py=1.35;px=chieu*.35}
   if(TO>1){if(kieu==='vua'){D0*=TO;ny+=(TO-1)*.9}else if(kieu==='can'||kieu==='mat')D0*=TO;else if(!['do','rong'].includes(kieu)){D0*=1+(TO-1)*.75;ny+=(TO-1)*.6}}if(cao&&!['hoi','mat'].includes(kieu)){D0*=1.2;ny+=.22}const m=1-e;if(kd==='day')D0*=1+.1*m;else if(kd==='lui')D0*=1.0+.09*e;else if(kd==='ngang')px+=chieu*L(-.3,.3,e);else px+=chieu*L(-.55,.55,e);
   let sh=0;if(dai){const z=q-dai;if(z>0)sh=.07*Math.exp(-z*8)*Math.sin(z*62)}const ht=.012;
   const P=[tam.x+px+ht*sn(q,.31),tam.y+py+sh+ht*sn(q,.43),tam.z+nz+D0],N=[tam.x+nx,tam.y+ny+sh*.8+ht*sn(q,.37),tam.z+nz];return{p:P,n:N,f,ng}};
  const loc=t=>H.map(h=>h.loc(t)).filter(Boolean).join(' ');
  return{sanKey:c.san,san,nap,cam,dv,khau:.012,loc:H.length?loc:null,man:H.length?(x,t,P)=>H.forEach(h=>h.man(x,t,P)):null,cau:c}})}
