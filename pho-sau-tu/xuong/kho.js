// Mục lục mọi tài sản hình của Phố Sáu Tư: KHO['Đạo cụ'].mon['Bánh mì']() ...
import {DO} from './do.js';import './do2.js';import './do3.js';import {NV2,BH} from './nv2.js';
const tinh=(mon,o={})=>({mon,...o,ve:async(t,{chup,dem,khac})=>{const g=await mon[t](),d=dem(g),r=chup(g,undefined,undefined,o);return{anh:[r.cv],so:{...d,co:r.co,phu:khac(r.cv)}}}});
export const KHO={'Đạo cụ':tinh(DO),'Nhân vật':tinh(NV2,{huong:[.22,.2,1]}),'Biến hình':tinh(BH,{huong:[.2,.2,1]})};
