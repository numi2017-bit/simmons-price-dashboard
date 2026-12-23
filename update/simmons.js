// 시몬스 공홈: 페이지를 연 뒤 그 페이지가 쓰는 공개 상품 API로 사이즈별 가격을 읽는다. 사용: node simmons.js pages.json out.json
const {chromium}=require('playwright'),fs=require('fs');const [,,list,outf]=process.argv;
(async()=>{const b=await chromium.launch(),p=await b.newPage(),L=JSON.parse(fs.readFileSync(list)).filter(x=>x.k==='sm'),out={};let H;
p.on('request',r=>{const h=r.headers();if(/shop-api\.e-ncp\.com/.test(r.url())&&h.clientid)H=h});
await p.goto(L[0].u,{waitUntil:'domcontentloaded',timeout:30000}).catch(()=>{});for(let i=0;i<50&&!H;i++)await p.waitForTimeout(400);
if(!H){console.log('시몬스 페이지 열기 실패');await b.close();process.exit(2)}
await p.waitForTimeout(3000);
const g=async(id,s)=>{const r=await p.request.get('https://shop-api.e-ncp.com/products/'+id+s,{headers:H,timeout:15000});if(!r.ok())throw r.status();return r.json()};
// 접속 직후 첫 요청이 잠깐 거절되는 일이 있어, 실패한 상품만 두 번 더 읽는다
for(let n=0;n<3;n++){const R=L.filter(x=>!out[x.id]);if(!R.length)break;if(n)await p.waitForTimeout(4000);for(const x of R){try{const id=x.id.slice(2),a=await g(id,''),o=await g(id,'/options');out[x.id]={name:a.baseInfo?.productName,price:a.price,opt:o}}catch(e){if(n===2)console.log(x.id,String(e).slice(0,80))}await p.waitForTimeout(300)}}
if(Object.keys(out).length)fs.writeFileSync(outf,JSON.stringify(out));console.log('시몬스',Object.keys(out).length+'/'+L.length);await b.close()})()
