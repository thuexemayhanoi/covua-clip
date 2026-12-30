// Nền chung của Phố Sáu Tư: vật liệu, khối hình, mặt biểu cảm, đồ cầm tay. Hình học tự viết, không dùng lưới ngoài. Người ở nguoi.js.
import * as THREE from 'three';
// add nhận cả mảng lồng nhau và bỏ qua chỗ trống, để viết món nhiều mảnh cho gọn
{const f=THREE.Object3D.prototype.add;THREE.Object3D.prototype.add=function(...a){for(const o of a.flat(9))if(o)f.call(this,o);return this}}
export const PI=Math.PI, V=(x,y,z=0)=>new THREE.Vector3(x,y,z), L=THREE.MathUtils.lerp, C=THREE.MathUtils.clamp;
let sd=7; export const rnd=()=>{sd=(sd*16807)%2147483647;return sd/2147483647}; export const seed=s=>{sd=s};
// ---- vật liệu có vân, tính theo toạ độ gốc của lưới nên không trôi khi nhân vật cử động
const VAN={
 vai:['float a=sin((p.x+p.z)*260.)*sin(p.y*260.);float n=nz(p*13.),k=nz(p*5.+3.);h=a*.16*fd+n*1.5;c=.76+.40*k+.05*a*fd;r=0.;',.0035],
 da:['float n=nz(p*24.)*.6+nz(p*61.)*.4*fd,k=nz(p*8.+1.7);h=n*1.3;c=.76+.38*k-.1*smoothstep(.62,.72,nz(p*17.));r=-.1+.32*n;',.0045],
 thep:['float n=nz(p*12.),k=nz(p*6.+9.),x=nz(vec3(p.x*24.,p.y*170.,p.z*24.));h=n*1.2+x*.12*fd;c=.74+.42*k-.2*smoothstep(.66,.8,nz(p*21.));r=-.06+.26*nz(p*15.)+.08*x*fd;',.0045],
 nguoi:['float n=nz(p*95.),k=nz(p*9.+2.);h=n*.25*fd;c=.93+.12*k;r=.07*n;',.0016],
 go:['float n=nz(p*vec3(11.,1.6,11.)),g=fract(n*7.);g=smoothstep(0.,.5,g)*(1.-smoothstep(.72,1.,g));h=g*.5;c=.74+.34*g*.6+.14*nz(p*4.);r=.05*g;',.003],
 xich:['vec2 q=vec2(atan(p.x,p.z)*13.,p.y*78.);q.x+=.5*floor(mod(q.y,2.));vec2 f=fract(q)-.5;float d=1.-smoothstep(.05,.17,abs(length(f)-.34));h=d*1.2*fd;c=mix(.55,.28+.86*d,fd);r=.1;',.006],
 kim:['float n=nz(p*10.),k=nz(p*5.+9.),x=nz(vec3(p.x*24.,p.y*170.,p.z*24.));h=n*.5+x*.06*fd;c=.88+.2*k+.04*n;r=-.04+.12*n;',.003],
 son:['float n=nz(p*9.),k=nz(p*4.+7.);h=n*.9;c=.84+.2*k+.06*n;r=-.05+.14*n;',.004],
 toc:['float x=nz(vec3(p.x*120.,p.y*14.,p.z*120.));h=x*1.1*fd;c=.72+.5*x;r=.05;',.004],
};
const GLSL=k=>`varying vec3 vG;float h1(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float nz(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h1(i),h1(i+vec3(1,0,0)),f.x),mix(h1(i+vec3(0,1,0)),h1(i+vec3(1,1,0)),f.x),f.y),mix(mix(h1(i+vec3(0,0,1)),h1(i+vec3(1,0,1)),f.x),mix(h1(i+vec3(0,1,1)),h1(i+vec3(1,1,1)),f.x),f.y),f.z);}
void van(vec3 p,float fd,out float h,out float c,out float r){${VAN[k][0]}}`;
export const ct=(k,color,o={})=>{const m=new THREE.MeshPhysicalMaterial({color,roughness:.6,metalness:0,envMapIntensity:.8,...o});m.userData.goc=1;m.customProgramCacheKey=()=>'van-'+k;m.onBeforeCompile=s=>{
 s.vertexShader='attribute vec3 goc;varying vec3 vG;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvG=goc;');
 s.fragmentShader=GLSL(k)+'\n'+s.fragmentShader.replace('#include <color_fragment>','#include <color_fragment>\nfloat kH,kC,kR;{float w=length(fwidth(vG));van(vG,1.-smoothstep(.0015,.007,w),kH,kC,kR);}diffuseColor.rgb*=kC;').replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\nroughnessFactor=clamp(roughnessFactor+kR,.05,1.);').replace('#include <normal_fragment_maps>',`#include <normal_fragment_maps>
 {vec3 sx=dFdx(-vViewPosition),sy=dFdy(-vViewPosition),r1=cross(sy,normal),r2=cross(normal,sx);float dt=dot(sx,r1)*faceDirection;vec3 gd=sign(dt)*(dFdx(kH)*${VAN[k][1]}*r1+dFdy(kH)*${VAN[k][1]}*r2);normal=normalize(abs(dt)*normal-gd);}`)};return m};
const std=(color,o={})=>new THREE.MeshPhysicalMaterial({color,roughness:.5,metalness:0,envMapIntensity:.75,...o});
// màu trầm: giảm rực và hạ sáng một chút để đồ vật không giống nhựa
const tram=(c,s=.92,l=.8)=>{const q=new THREE.Color(c),h={},K=THREE.SRGBColorSpace;q.getHSL(h,K);return q.setHSL(h.h,h.s*s,h.l*(h.l>.86?.94:h.l>.7?.88:l),K)};
const son=(c,o={})=>o.transparent||o.map?std(tram(c),{roughness:.5,...o}):ct('son',tram(c),{roughness:.5,clearcoat:.16,clearcoatRoughness:.4,...o});
const kl=(c,o={})=>ct('kim',tram(c,.85,.9),{metalness:1,roughness:.33,envMapIntensity:1.1,...o});
const vai=(c,o={})=>o.map||o.transparent?std(tram(c),{roughness:.85,side:THREE.DoubleSide,...o}):ct('vai',tram(c),{roughness:.88,sheen:.5,sheenRoughness:.5,sheenColor:tram(c).lerp(new THREE.Color(0xffffff),.35),side:THREE.DoubleSide,...o});
export const M={
 w:{than:ct('da',0xd3c4a0,{roughness:.8}),dau:ct('da',0xddcfae,{roughness:.8}),vien:kl(0xe6ab3c),nhan:son(0xb03228),ao:vai(0xc9302a),gang:son(0xfff8ea),toc:son(0x7a4a2a,{roughness:.6}),may:son(0x7a4a25,{roughness:.7})},
 b:{than:ct('da',0x40355a,{roughness:.72}),dau:ct('da',0x51446f,{roughness:.72}),vien:kl(0xd08747),nhan:son(0x7546b0),ao:vai(0x7a3fc0),gang:son(0xd9c6f2),toc:son(0x241a38,{roughness:.55}),may:son(0x1d142e,{roughness:.7})},
 trang:son(0xffffff,{roughness:.2,clearcoat:1}),den:son(0x17110f,{roughness:.12,clearcoat:1}),nau:son(0x7b4420,{roughness:.2,clearcoat:1}),tim:son(0x5a2aa0,{roughness:.2,clearcoat:1}),
 lap:new THREE.MeshBasicMaterial({color:0xffffff}),ma:std(0xff8d80,{transparent:true,opacity:.5,roughness:.8,depthWrite:false}),mab:std(0xff7fb0,{transparent:true,opacity:.42,roughness:.8,depthWrite:false}),
 mieng:std(0x6d1420,{roughness:.6}),luoi:son(0xff7d7d),rang:son(0xffffff,{roughness:.25}),net:son(0x3a1c14,{roughness:.5}),
 go:ct('go',0x9a6a3c,{roughness:.66,clearcoat:.1}),goT:ct('go',0x5e3a20,{roughness:.7}),la:std(0x5fae45,{roughness:.7}),la2:std(0x7cc957,{roughness:.7}),hong:son(0xff7fa5),vang:son(0xffcf3f),do:son(0xe2402f),
 giay:std(0xfffbf0,{roughness:.8}),nuoc:son(0x5cc8ff,{roughness:.08,clearcoat:1}),bong:std(0xffffff,{roughness:1,envMapIntensity:.9,emissive:0xbcd8ff,emissiveIntensity:.2}),su:son(0xfdfdfb,{roughness:.15,clearcoat:1}),tra:son(0x9a5a1e,{roughness:.1}),xanh:son(0x2f8f86),lam:son(0x2f86dc),thep:kl(0xc9d2dc),kinh:std(0xcfe9ff,{transparent:true,opacity:.22,roughness:.05,clearcoat:1,depthWrite:false}),
 sang:new THREE.MeshStandardMaterial({color:0xffe3a0,emissive:0xffc45a,emissiveIntensity:2.2}),khoi:std(0xffffff,{transparent:true,opacity:.28,roughness:1,depthWrite:false}),
};
export const mk=(g,m,p,r,s)=>{const o=new THREE.Mesh(g,m);if(p)o.position.set(...(p.isVector3?p.toArray():p));if(r)o.rotation.set(...r);if(s)typeof s==='number'?o.scale.setScalar(s):o.scale.set(...s);o.castShadow=o.receiveShadow=true;return o};
export const cau=(m,p,r,s,k=28)=>mk(new THREE.SphereGeometry(r,k,Math.round(k*.7)),m,p,null,s);
export const tron=(ds,m,k=56,n=40,cong=.5)=>{const c=new THREE.CatmullRomCurve3(ds.map(([r,y])=>V(r,y)),false,'catmullrom',cong).getPoints(n).map(p=>new THREE.Vector2(Math.max(0,p.x),p.y));return mk(new THREE.LatheGeometry(c,k),m)};
export const vong=(m,y,R,r,k=56)=>mk(new THREE.TorusGeometry(R,r,12,k),m,[0,y,0],[PI/2,0,0]);
export const ong=(pts,r,m,n=24,k=10)=>mk(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map(p=>p.isVector3?p:V(...p))),n,r,k),m);
export const hop=(w,h,d,m,p,r,b=.03)=>{const s=new THREE.Shape(),x=w/2-b,y=h/2-b,q=Math.min(b*1.6,x*.6,y*.6);s.moveTo(-x+q,-y);s.lineTo(x-q,-y);s.quadraticCurveTo(x,-y,x,-y+q);s.lineTo(x,y-q);s.quadraticCurveTo(x,y,x-q,y);s.lineTo(-x+q,y);s.quadraticCurveTo(-x,y,-x,y-q);s.lineTo(-x,-y+q);s.quadraticCurveTo(-x,-y,-x+q,-y);
 const g=new THREE.ExtrudeGeometry(s,{depth:Math.max(.001,d-2*b),bevelEnabled:true,bevelThickness:b,bevelSize:b,bevelSegments:3,curveSegments:5});g.translate(0,0,-(d-2*b)/2);return mk(g,m,p,r)};
export const noiCong=(ds,t)=>{if(ds.length<2)return ds[0];const n=ds.length-1,x=C(t,0,1)*n,i=Math.min(n-1,Math.floor(x)),u=x-i,a=ds[Math.max(0,i-1)],b=ds[i],c=ds[i+1],d=ds[Math.min(n,i+2)];return b.map((_,k)=>.5*(2*b[k]+(c[k]-a[k])*u+(2*a[k]-5*b[k]+4*c[k]-d[k])*u*u+(3*b[k]-a[k]-3*c[k]+d[k])*u*u*u))};
export const mu=(x,e)=>Math.sign(x)*Math.abs(x)**e;
// lưới từ hàm f(i/nx,j/ny); vongKin: nối cột cuối với cột đầu
export function luoi(f,nx,ny,m,vongKin){const p=[],id=[],c=vongKin?nx:nx+1;for(let i=0;i<c;i++)for(let j=0;j<=ny;j++)p.push(...f(i/nx,j/ny));for(let i=0;i<nx;i++)for(let j=0;j<ny;j++){const a=i*(ny+1)+j,b=((i+1)%c)*(ny+1)+j;id.push(a,b,a+1,b,b+1,a+1)}const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(p,3));g.setIndex(id);g.computeVertexNormals();return mk(g,m)}
// khối kéo: mỗi vòng [y,rx,rz,z,x]; ex>2 là vuông vai; fn sửa điểm; a0..a1 hở thì thành tấm
export const loft=(rs,m,{nu=34,nv=26,ex=2,fn,a0,a1}={})=>{const q=rs.map(r=>[r[0],r[1],r[2]??r[1],r[3]||0,r[4]||0]),h=a0!==undefined;return luoi((u,v)=>{const a=h?L(a0,a1,u):u*2*PI,[y,rx,rz,z,x]=noiCong(q,v),p=[x+Math.max(0,rx)*mu(Math.sin(a),2/ex),y,z+Math.max(0,rz)*mu(Math.cos(a),2/ex)];return fn?fn(p,a,v):p},nu,nv,m,!h)};
// ống thon: bán kính đổi dọc đường, dẹt theo det
export function vuot(ps,rs,m,{n=16,k=8,det=1,len}={}){const c=new THREE.CatmullRomCurve3(ps.map(p=>p.isVector3?p:V(...p))),R=rs.map(r=>[r]),D=[];let N=null;for(let i=0;i<=n;i++){const t=i/n,p=c.getPoint(t),T=c.getTangent(t);if(!N){N=len?V(...len):Math.abs(T.z)<.9?V(0,0,1):V(0,1,0)}N=N.clone().addScaledVector(T,-N.dot(T)).normalize();D.push([p,T,N,T.clone().cross(N),Math.max(.0004,noiCong(R,t)[0])])}
 const a=D[0],b=D[n];D.unshift([a[0].clone().addScaledVector(a[1],-a[4]*.5),a[1],a[2],a[3],a[4]*.55],[a[0],a[1],a[2],a[3],a[4]]);D.unshift([a[0].clone().addScaledVector(a[1],-a[4]*.7),a[1],a[2],a[3],.0001]);D.push([b[0].clone().addScaledVector(b[1],b[4]*.5),b[1],b[2],b[3],b[4]*.55],[b[0].clone().addScaledVector(b[1],b[4]*.7),b[1],b[2],b[3],.0001]);const ny=D.length-1;
 return luoi((u,v)=>{const[p,,N,B,r]=D[Math.round(v*ny)],q=u*2*PI;return[0,1,2].map(j=>p.getComponent(j)+N.getComponent(j)*Math.cos(q)*r*det+B.getComponent(j)*Math.sin(q)*r)},k,ny,m,1)}
const cung=(r0,r1,h,a0,a1)=>{const s=new THREE.Shape();s.absarc(0,0,r1,a0,a1,false);s.absarc(0,0,r0,a1,a0,true);s.closePath();const g=new THREE.ExtrudeGeometry(s,{depth:h,bevelEnabled:true,bevelThickness:.015,bevelSize:.012,bevelSegments:2,curveSegments:7});return g.rotateX(-PI/2)};
export const rangThanh=(g,m,y,r0,r1,h,n)=>{for(let i=0;i<n;i++){const a=PI/2+i/n*2*PI,w=PI/n*.6;g.add(mk(cung(r0,r1,h,a-w,a+w),m,[0,y,0]))}};
// ---- mặt cong để gắn mắt mũi
export const CAU=(c,rx,ry=rx,rz=rx)=>(u,v,l=0)=>{const a=u/rx,e=v/ry,n=V(Math.sin(a)*Math.cos(e),Math.sin(e),Math.cos(a)*Math.cos(e)),p=V(c[0]+n.x*rx,c[1]+n.y*ry,c[2]+n.z*rz),m=V(n.x/rx,n.y/ry,n.z/rz).normalize();return{p:p.addScaledVector(m,l),n:m}};
export const TRU=(c,r)=>(u,v,l=0)=>{const a=u/r;return{p:V(c[0]+Math.sin(a)*(r+l),c[1]+v,c[2]+Math.cos(a)*(r+l)),n:V(Math.sin(a),0,Math.cos(a))}};
export const PHANG=c=>(u,v,l=0)=>({p:V(c[0]+u,c[1]+v,c[2]+l),n:V(0,0,1)});
const huong=(o,n)=>{o.quaternion.setFromUnitVectors(V(0,0,1),n);return o};
function dai(S,w,tren,duoi,l,m,nx=26,ny=10){const g=new THREE.BufferGeometry(),p=[],n=[],id=[];for(let i=0;i<=nx;i++)for(let j=0;j<=ny;j++){const x=w*(2*i/nx-1),t=j/ny,q=S(x,L(tren(x),duoi(x),t),l);p.push(...q.p);n.push(...q.n)}
 for(let i=0;i<nx;i++)for(let j=0;j<ny;j++){const a=i*(ny+1)+j,b=a+ny+1;id.push(a,a+1,b,b,a+1,b+1)}g.setAttribute('position',new THREE.Float32BufferAttribute(p,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(n,3));g.setIndex(id);const o=mk(g,m);o.castShadow=false;return o}
export function mat(g,S,o){if(!o.ng&&!o.mi)o={...o,mi:[.24,.06]}; // o: k(cỡ) dx dy w h nhin[x,y] mi[tren,nghieng] may[nghieng,cao,cong] mieng[kieu,rong,cao,y] da phe
 const k=o.k||1,phe=o.phe||'w',P=M[phe],dx=o.dx*k,dy=(o.dy||0)*k,w=o.w*k*(o.ng?1:.84),h=o.h*k*(o.ng?1:.74),[nx,ny]=o.nhin||[0,0];
 for(const s of o.anMat?[]:[-1,1]){const kM=o.mat||((Array.isArray(o.mi?.[0])?o.mi[s<0?0:1]:o.mi)?.[0]>=.95?'nham':''),q=S(s*dx,dy,-.01*k),e=huong(new THREE.Group(),q.n);e.position.copy(q.p);const d=w*.42;
  if(kM!=='cuoi')e.add(cau(M.trang,[0,0,0],1,[w,h,d],34));if(kM==='nham'||kM==='cuoi'){if(kM==='nham')e.add(cau(o.da||P.dau,[0,0,-.004*k],1,[w*1.08,h*1.08,d*1.25],34));const u=kM==='nham'?-1:1,z=kM==='nham'?d*1.25:.03*k;e.add(ong([-1,-.5,0,.5,1].map(i=>[i*w*.82,u*h*.42*(1-i*i)-u*h*.12,z*Math.sqrt(Math.max(.05,1-(i*.72)**2))]),.017*k,o.net||(kM==='nham'?P.may:M.net),18,8))}
  const px=nx*w*.36-s*w*.08,py=ny*h*.36,pw=w*(o.dong||.62),z=d*Math.sqrt(Math.max(0,1-(px/w)**2-(py/h)**2)),nn=V(px/w/w,py/h/h,z/d/d).normalize();
  const t=huong(new THREE.Group(),nn);t.position.set(px,py,z);t.add(cau(o.mong||(phe==='w'?M.nau:M.tim),[0,0,-.012*k],1,[pw,pw*1.12,.035*k]));t.add(cau(M.den,[0,0,.002*k],1,[pw*.72,pw*.82,.034*k]));
  if(kM){t.clear();if(kM==='xoan')t.add(ong(Array.from({length:40},(_,i)=>{const a=i*.42*s,b=w*.86*i/39;return[Math.sin(a)*b,Math.cos(a)*b*1.08,.02*k-d*(1-Math.sqrt(1-(b/w)**2*.9))]}),.011*k,M.den,70,6));if(kM==='sao')t.add(mk(sao(w*.78,w*.34,.012*k),M.vang,[0,0,.0]));t.position.set(0,0,d);t.quaternion.identity()}else t.add(cau(M.lap,[pw*.3,pw*.42,.032*k],pw*.24,[1,1,.4],12));if(!kM)t.add(cau(M.lap,[-pw*.3,-pw*.36,.03*k],pw*.12,[1,1,.4],10));if(kM!=='nham'&&kM!=='cuoi')e.add(t);
  const mi=Array.isArray(o.mi?.[0])?o.mi[s<0?0:1]:o.mi;if(mi&&mi[0]>0&&!kM){const c=mk(new THREE.SphereGeometry(1,34,20,0,2*PI,0,mi[0]*PI),o.da||P.dau,[0,0,-.006*k],[.1,0,(mi[1]||0)*s],[w*1.1,h*1.1,d*1.32]);e.add(c)}
  if(o.ng&&!kM){const u=C(mi?.[0]??0,.0,.94),y=h*1.1*Math.cos(u*PI),r=Math.sqrt(Math.max(.02,1-(y/h/1.1)**2)),ng=(mi?.[1]||0)*s;e.add(vuot([-1,-.5,0,.5,1].map(i=>{const x=i*r*w*1.08,yy=y+(u<.1?-h*.9*i*i*.9:0)+i*r*w*ng*.9;return[x,yy-.002*k,d*1.36*Math.sqrt(Math.max(.03,1-(x/w/1.12)**2-(yy/h/1.12)**2))]}),[.006,.012,.013,.012,.006].map(q=>q*k*(o.ng.ke||1)),o.ng.vien||M.net,{n:14,k:6}))}
  if(o.ng?.bong)e.add(vuot([-1,0,1].map(i=>[i*w*.95,-h*(1.12-.35*i*i),d*.55*(1-.5*i*i)]),[.006,.017,.006].map(q=>q*k*o.ng.bong),o.da,{n:10,k:6}));
  g.add(e);
  if(o.may){const [ng,cao,cg=.03]=Array.isArray(o.may[0])?o.may[s<0?0:1]:o.may,yy=[-1,0,1].map(i=>dy+h+(cao+(o.ng?.022:0))*k+(1-i*i)*cg*k+i*s*ng*k*(o.ng?.8:1)),ha=o.ng?.tran?Math.max(0,Math.max(...yy)-o.ng.tran):0,b=[-1,0,1].map((i,q)=>S(s*dx+i*w*1.05,yy[q]-ha,.035*k).p);{const q=s<0?[b[2],b[1],b[0]]:b,e=o.ng?.day||.72;g.add(vuot(q,[.022,.046,.04,.008].map(r=>r*k*e),o.ng?.may||P.may,{n:14,k:8,det:.55}))}}
  if(o.hong){const u=s*(dx+w*.72),v=dy-h*1.12,r=(o.ma||.075)*k;g.add(Object.assign(dai((a,b,l)=>S(u+a,v+b,l),r,x=>r*.68*Math.sqrt(Math.max(0,1-(x/r)**2)),x=>-r*.68*Math.sqrt(Math.max(0,1-(x/r)**2)),.006*k,phe==='w'?M.ma:M.mab,16,6),{receiveShadow:false}))}}
 const [ki,mw,mh,my]=o.mieng||['cuoi',.1,.05,-.16],W=mw*k,H=mh*k,Y=my*k,T=(a,b,l)=>S(a,Y+b,l),tb=(f,r=.017)=>{const p=[];for(let i=0;i<=24;i++){const x=W*(i/12-1);p.push(T(x,f(x/W),.012*k).p)}if(o.ng){g.add(vuot([p[0],p[6],p[12],p[18],p[24]],[.004,.0095,.0105,.0095,.004].map(q=>q*k*(r/.017)),o.net||M.net,{n:20,k:7}));if(r>.012)g.add(vuot([6,12,18].map(i=>T(W*(i/12-1)*.9,f((i/12-1)*.9)-.021,.004*k).p),[.004,.012,.004].map(q=>q*k),o.moi||P.may,{n:10,k:7}));return}g.add(ong(p,r*k,o.net||M.net,20,8));for(const c of[p[0],p[24]])g.add(cau(o.net||M.net,c,r*k,null,8))};
 if(ki==='cuoi')tb(x=>H*(x*x-1));if(ki==='bum')tb(x=>-H*(x*x-1));if(ki==='meo')tb(x=>H*.4*Math.sin(x*6.2));if(ki==='lech')tb(x=>H*(x*.9+x*x-.8));
 if(ki==='ha'){const tr=x=>H*.12*(1-(x/W)**2)*-1,du=x=>-H*1.15*Math.sqrt(Math.max(0,1-(x/W)**2))-.001;g.add(dai(T,W*1.09,x=>tr(x)+H*.1,x=>-H*1.27*Math.sqrt(Math.max(0,1-(x/W/1.09)**2)),.004*k,o.moi||P.may));g.add(dai(T,W,tr,du,.011*k,M.mieng));
  g.add(dai(T,W*.6,x=>Math.max(du(x)+.001,-H*(.72-.18*(1-(x/W/.6)**2))),x=>du(x)*.985,.016*k,M.luoi,20,6));if(o.rang!==0)g.add(dai(T,W*.86,tr,x=>Math.max(du(x),tr(x)-H*.27),.018*k,M.rang,20,4))}
 if(ki==='gong'){const f=q=>x=>q*H*Math.max(0,1-Math.abs(x/W)**5)**.5;g.add(dai(T,W*1.1,x=>f(1.2)(x/1.1),x=>f(-1.2)(x/1.1),.004*k,o.moi||P.may),dai(T,W,f(1),f(-1),.011*k,M.rang));tb(()=>0,.007);for(let i=-3;i<=3;i++){const a=T(W*i/3.6,H*.88,.017*k).p,b=T(W*i/3.6,-H*.88,.017*k).p;g.add(ong([a,a.clone().lerp(b,.5),b],.0055*k,M.net,4,5))}}
 if(ki==='gon')tb(x=>H*.42*Math.sin(x*9.4),.015);
 if(ki==='o'){const f=q=>x=>q*H*Math.sqrt(Math.max(0,1-(x/W)**2));g.add(dai(T,W*1.16,x=>1.16*H*Math.sqrt(Math.max(0,1-(x/W/1.16)**2)),x=>-1.16*H*Math.sqrt(Math.max(0,1-(x/W/1.16)**2)),.004*k,o.moi||P.may));g.add(dai(T,W,f(1),f(-1),.011*k,M.mieng));g.add(dai(T,W*.55,x=>-H*.42,x=>f(-1)(x)*.98,.016*k,M.luoi,14,5))}
}
export function tay(g,phe,vaiP,ban,{r=.05,cong=[0,-.1,.02],nam=0,xoay=[0,0,0]}={}){const P=M[phe],a=V(...vaiP),b=V(...ban),m=a.clone().lerp(b,.5).add(V(...cong));g.add(ong([a,m,b],r,P.than,22,12));g.add(cau(P.than,a,r*1.25,null,16));
 const h=new THREE.Group();h.position.copy(b);h.rotation.set(...xoay);const s=Math.sign(ban[0]||1);h.add(cau(P.gang,[0,.01,0],r*1.75,[1,1.08,.92],20));if(nam)h.add(mk(new THREE.CapsuleGeometry(r*.6,r*1.5,6,12),P.gang,[0,r*2.1,r*.2]));else for(let i=-1;i<=1;i++)h.add(mk(new THREE.CapsuleGeometry(r*.52,r*.9,6,10),P.gang,[i*r*.92,r*1.75-Math.abs(i)*r*.25,0],[0,0,-i*.28]));
 h.add(mk(new THREE.CapsuleGeometry(r*.5,r*.7,6,10),P.gang,[-s*r*1.5,r*.55,r*.3],[0,0,s*.95]));const v=b.clone().sub(m).normalize(),cu=mk(new THREE.TorusGeometry(r*1.18,r*.38,8,20),P.vien,b.clone().addScaledVector(v,-r*1.5));cu.quaternion.setFromUnitVectors(V(0,0,1),v);g.add(cu,h);return h}
function de(g,phe,R=.46,cao=.17){const P=M[phe];g.add(tron([[0,0],[R*.93,0],[R,.02],[R*1.02,cao*.35],[R*.99,cao*.62],[R*.9,cao*.72],[R*.86,cao],[0,cao]],P.than,60,46,.15));g.add(vong(P.vien,cao*.74,R*.9,.024));g.add(vong(P.nhan,cao*.36,R*1.012,.016));for(let i=0;i<14;i++){const a=(i+.5)/14*2*PI;g.add(cau(P.vien,[Math.sin(a)*R*.99,cao*.56,Math.cos(a)*R*.99],.018,null,8))}}
function choang(g,m,y1,r1,y0,r0,goc=1.8,z=0){const nx=46,ny=18,p=[],id=[];for(let i=0;i<=nx;i++)for(let j=0;j<=ny;j++){const u=i/nx,v=j/ny,a=PI+(u-.5)*2*(goc-.3*v),r=L(r1,r0,v**.8)+.022*Math.sin(u*30)*(.2+v)+.02*v*Math.sin(u*9);p.push(Math.sin(a)*r,L(y1,y0,v)+.02*v*Math.sin(u*30+1),Math.cos(a)*r+z)}for(let i=0;i<nx;i++)for(let j=0;j<ny;j++){const a=i*(ny+1)+j,b=a+ny+1;id.push(a,b,a+1,b,b+1,a+1)}
 const q=new THREE.BufferGeometry();q.setAttribute('position',new THREE.Float32BufferAttribute(p,3));q.setIndex(id);q.computeVertexNormals();g.add(mk(q,m))}
const sao=(R,r,d)=>{const s=new THREE.Shape();for(let i=0;i<10;i++){const a=PI/2+i*PI/5,q=i%2?r:R;s[i?'lineTo':'moveTo'](Math.cos(a)*q,Math.sin(a)*q)}s.closePath();return new THREE.ExtrudeGeometry(s,{depth:d,bevelEnabled:true,bevelThickness:.012,bevelSize:.012,bevelSegments:2})};
const doi=(g,x,y,z,rx,ry,rz,k=1)=>{g.position.set(x,y,z);g.rotation.set(rx||0,ry||0,rz||0);g.scale.setScalar(k);return g};
export function gayDen(){const g=new THREE.Group();g.add(ong([[0,0,0],[0,.8,0],[0,1.45,0]],.022,M.w.vien));for(let i=0;i<4;i++){const a=i*PI/2+.4;g.add(ong([[0,1.42,0],[Math.sin(a)*.1,1.48,Math.cos(a)*.1],[Math.sin(a)*.085,1.62,Math.cos(a)*.085]],.013,M.w.vien,12,6))}g.add(cau(M.sang,[0,1.57,0],.088));return g}
export function kiemGo(){const g=new THREE.Group();g.add(hop(.075,.62,.035,M.go,[0,.42,0],null,.014),hop(.26,.055,.06,M.goT,[0,.1,0],null,.014),hop(.045,.16,.045,M.goT,[0,0,0],null,.012));g.add(mk(new THREE.ConeGeometry(.053,.1,4),M.go,[0,.77,0],[0,PI/4,0],[1,1,.45]));return g}
export function chenTra(k=1){const g=new THREE.Group();g.add(tron([[0,0],[.06,0],[.065,.012],[.05,.02],[.09,.05],[.115,.12],[.12,.16],[.108,.16],[.1,.11],[0,.1]],M.su,40,40,.3));g.add(mk(new THREE.CircleGeometry(.106,32),M.tra,[0,.135,0],[-PI/2,0,0]));g.add(vong(M.xanh,.152,.119,.006));g.add(mk(new THREE.TorusGeometry(.042,.012,8,20),M.su,[.135,.09,0]));g.add(tron([[0,-.01],[.12,-.005],[.17,.015],[.165,.02],[0,.005]],M.su,40,20,.2));for(let i=0;i<3;i++){const q=[];for(let j=0;j<=8;j++)q.push([(i-1)*.045+.03*Math.sin(j*.9+i*2),.17+j*.045,0]);g.add(Object.assign(ong(q,.012,M.khoi,20,6),{castShadow:false}))}g.scale.setScalar(k);return g}
export function thuoc(){const g=new THREE.Group();g.add(hop(.085,.95,.03,M.vang,[0,.38,0],null,.01));for(let i=0;i<17;i++)g.add(mk(new THREE.BoxGeometry(i%4?.022:.04,.007,.004),M.den,[.03-(i%4?0:.008),.0+i*.052,.017]));return g}
export function gio(){const g=new THREE.Group();g.add(tron([[0,0],[.15,0],[.17,.02],[.2,.2],[.21,.22],[.19,.23],[0,.2]],M.go,30,24,.2),vong(M.goT,.21,.2,.02,30),vong(M.goT,.11,.187,.012,30));g.add(ong([[-.19,.2,0],[-.12,.4,0],[.12,.4,0],[.19,.2,0]],.018,M.goT,18,8));for(const[x,z,m,k]of[[-.08,.03,M.la,.085],[.07,.06,M.do,.07],[.03,-.07,M.vang,.075],[-.1,-.07,M.la2,.07],[.11,-.03,M.la,.06]])g.add(cau(m,[x,.24,z],k,null,14));return g}
export const giot=(k=1)=>{const o=tron([[0,0],[.05,.015],[.07,.06],[.045,.12],[.012,.19],[0,.2]],M.nuoc,20,18,.5);o.scale.setScalar(k);const g=new THREE.Group();g.add(o);return g};
export {doi,std,son,kl,vai,choang,sao,cung};
