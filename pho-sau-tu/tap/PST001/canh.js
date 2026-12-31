// PST001: cảnh theo từng câu trong tl.json (máy dựng dùng chung, xem xuong/phim.js)
import * as THREE from 'three';
import * as X from '../../xuong/nv.js';
import {NV2} from '../../xuong/nv2.js';
import {DO} from '../../xuong/do.js';
import '../../xuong/do2.js';import '../../xuong/do3.js';
import {CANH,O,chuBang,nenTroi} from '../../xuong/canh.js';
import {em,ra,vao,nay,coc,bd,bui,pho,troiNgay,DAY,oSang,mVang} from '../../xuong/dien.js';
const {V,PI,L,C,M,mk,cau,tron,ong,hop,doi,std}=X;
// nhân vật: giữ thiết kế đã duyệt (nguoi.js/nv2.js), chỉ đổi nét mặt/tay theo tiếng
const NV={
 'Tũn':o=>{const g=X.tot('w',o);const k=X.khien('w');doi(k,.42,.44,.36,0,.25,.05,1);g.add(k);return g},
 'Móp':o=>{const g=X.tot('b',{lech:.22,...o});const k=X.khien('b',1);doi(k,-.4,.42,.4,0,-.15,.1,.95);g.add(k);return g},
 'Xe Lù':o=>X.xe('w',o),
 'Vua Khệ':o=>X.vua('w',{tocM:M.trang,rau:1,...o}),
 'Tích Tắc':o=>X.dongHo(o),
 'Bác Nắp':o=>NV2['Bác Nắp'](o),
};
function sanQuan(S){
 nenTroi(S,[[0,'#6fbcf7'],[1,'#fff0d6']],1.4);
 S.add(hop(9,.4,8,O.goS,[0,-.2,-1],null,.1),hop(8.4,.1,7.4,std(0x2c7a5e,{roughness:.95}),[0,.02,-1],null,.03));
 for(const s of[-1,1])S.add(hop(.4,1.5,8,O.go,[s*4.2,.6,-1],null,.1));
 S.add(hop(9,1.2,.4,O.go,[0,.5,-4.4],null,.1));
 const n=new THREE.Group();n.position.set(0,1,-4.6);n.rotation.x=-.12;
 n.add(hop(9.6,7.4,.4,O.go,[0,3.6,0],null,.14));
 for(let i=0;i<8;i++)for(let j=0;j<6;j++)n.add(hop(1.06,1.06,.1,(i+j)%2?O.s:O.t,[(i-3.5)*1.08,.75+j*1.08,.22],null,.03));
 n.add(hop(4.5,1.06,.16,M.w.vien,[0,2.3,.34],null,.06),mk(new THREE.PlaneGeometry(4.26,.86),chuBang('QUÁN TRÀ HỘP',{W:1024,H:206,nen:'#d8382c',vien:'#ffd98a'}),[0,2.3,.45]));
 S.add(n);
 const ban=(x,z,k=1)=>{const b=tron([[0,0],[.42,0],[.4,.06],[.1,.13],[.08,.42],[.68,.48],[.7,.53],[.68,.57],[0,.57]],O.goS,44,34,.15);b.position.set(x,0,z);b.scale.setScalar(k);S.add(b)};
 ban(.62,.55);ban(-1.5,-1.7);ban(1.7,-2);
 const xo=DO['Xô trà']();doi(xo,1.35,0,.5,0,.4,0,1.1);S.add(xo);
 const c=X.chenTra(1.25);doi(c,-1.4,.57,-1.5);S.add(c);
 const d=X.chenTra(1.25);doi(d,1.6,.57,-1.75);S.add(d);
 return{...DAY,tam:V(0,1,-1),ban:7.5,nang:{...DAY.nang,huong:V(-.7,1.15,1.1)}};
}
function sanPho(S){
 troiNgay(S);pho(S);
 // biển luật + giỏ chợ
 const bien=DO['Biển CẤM VỤT HAI Ô']();doi(bien,-1.9,0,-3.4,0,.35,0,1.15);S.add(bien);
 const gio=DO['Giỏ đi chợ']();doi(gio,1.8,0,-1.2,0,-.4,0,1);S.add(gio);
 return{...DAY,tam:V(0,.8,-3),ban:8.5};
}
async function sanHoi(S){globalThis.boTun=1;const k=await CANH.hoi(S,.5625);globalThis.boTun=0;return{...k,ban:8.5,khau:.012,nb:.025}}
const SAN={pho:sanPho,quan:sanQuan,hoi:sanHoi};
export function DIEN_TAP(tl){
 const E=t=>{const i=C(t*24-.5,0,tl.env.length-1.001),a=Math.floor(i);return L(tl.env[a],tl.env[a+1]??0,i-a)};
 return tl.cau.map((c,ci)=>{
  const a=c.a,b=c.b,dur=Math.max(.8,b-a),goc=ci%3;
  const dv=c.nhan.map((ten,j)=>{
   const chinh=j===0;
   return{
    dung:t=>{
     const u=(t-a)/dur,s=E(t),nhay=Math.abs(Math.sin((t-a)*5+j*2));
     const o={nhin:[chinh?.15:-.3,.08+.1*Math.sin((t-a)*2+j)],may:[0,.04,.02],
      mieng:['ha',.09,.03+.1*s,-.16],
      trai:[.4,.45+.35*(chinh?nhay:.3),.25],phai:[-.4,.45+.3*(chinh?.3:nhay),.25]};
     if(c.hanh.includes('den')&&chinh){o.trai=[.31,1.42,.1];o.phai=[-.31,1.42,.1];o.nhin=[.05,.5]}
     if(c.hanh==='tra'&&chinh){o.trai=[.3,.62,.5];o.nhin=[.1,-.2]}
     return NV[ten](o);
    },
    con:t=>{
     const g=new THREE.Group();
     if(c.hanh.includes('den')&&chinh){const d=DO['Đèn lồng khổng lồ']();doi(d,0,1.45,.1,0,.1*Math.sin(t*2),.03*Math.sin(t*6),1);g.add(d)}
     if(c.hanh==='tra'&&chinh){const ch=X.chenTra(1.1);doi(ch,.32,.6,.52,-.3,0,0,1);g.add(ch)}
     if(ten==='Xe Lù'&&!c.hanh.includes('den')){const gio=X.gio();doi(gio,-.56,.06,.36,0,.4,.05,1.05);g.add(gio)}
     // ô sáng vàng + bụi khi vụt/bắt
     if((c.hanh.startsWith('vut')||c.hanh==='bat')&&j===0){
      const u=C((t-a)/dur,0,1);
      for(const[z,aa]of[[-1.9,.25],[-.4,.55]])if(u>aa){const o=oSang(-.75,z,mVang),k=nay((u-aa)/.15);o.scale.set(k,1,k);g.add(o)}
      g.add(bui(-.75,-.4,(u-.5)*dur,1.1));
     }
     return g;
    },
    dat:t=>{
     const u=C((t-a)/dur,0,1);
     let x=chinh?-.75:.78,z=-1.6,y=0,ry=chinh?.25:-.35;
     if(c.nhan.length>2){x=(j-1)*1.15;ry=-x*.25}
     if(c.hanh.startsWith('vut')&&chinh){z=L(-4.6,-1.2,em(u));y=.25*Math.sin(u*PI)}
     if(c.hanh.startsWith('mot-o')&&chinh){const h1=coc(t,a+dur*.25,dur*.3,.4),h2=coc(t,a+dur*.65,dur*.3,.4);z=-2.6+1.3*(h1.k+h2.k)/2;y=h1.y+h2.y;return{p:[0,y,z],r:[0,.05,0],s:bd(h1.s+h2.s),k:1.18}}
     const h=coc(t,a+.15,.28,.3);
     return{p:[x,y+h.y*.6,z],r:[0,ry,.02*Math.sin((t-a)*4+j)],s:bd(h.s*.7+.015*Math.sin((t-a)*6+j*2)),k:chinh?1.18:1.1};
    }};
  });
  return{
   sanKey:c.boi,
   san:async S=>SAN[c.boi](S),
   cam:t=>{
    const u=em(C((t-a)/dur,0,1));
    const xa=c.boi==='hoi'?7.5:5.6;
    return{p:[L(-.7,.5,u)*(goc-1||1),L(1.5,1.9,u),L(xa,xa-1.1,u)],n:[0,1.15,-1.4],f:35};
   },
   dv,khau:.012};
 });
}
