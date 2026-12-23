// 비밀번호 잠금. 비밀번호는 환경 변수 DASH_PW 로만 받는다(저장소에 적지 않는다).
// node update/lock.js open : data.enc → plain/index.html, update/items.json, update/simmons.json
// node update/lock.js close: 위 세 파일 → data.enc, index.html(잠금 화면)
const fs=require('fs'),path=require('path'),zlib=require('zlib'),c=require('crypto');
const R=path.resolve(__dirname,'..'),f=n=>path.join(R,n),N=1000000,PW=process.env.DASH_PW;if(!PW){console.error('DASH_PW 없음');process.exit(1)}
const F=['plain/index.html','update/items.json','update/simmons.json'],key=s=>c.pbkdf2Sync(PW,s,N,32,'sha256');
const enc=b=>{const s=c.randomBytes(16),i=c.randomBytes(12),x=c.createCipheriv('aes-256-gcm',key(s),i);const e=Buffer.concat([x.update(zlib.gzipSync(b,{level:9})),x.final(),x.getAuthTag()]);return Buffer.concat([s,i,e])};
const dec=b=>{const x=c.createDecipheriv('aes-256-gcm',key(b.subarray(0,16)),b.subarray(16,28));x.setAuthTag(b.subarray(-16));return zlib.gunzipSync(Buffer.concat([x.update(b.subarray(28,-16)),x.final()]))};
if(process.argv[2]==='open'){const d=JSON.parse(dec(fs.readFileSync(f('data.enc'))));fs.mkdirSync(f('plain'),{recursive:true});for(const n of F)fs.writeFileSync(f(n),d[n]);console.log('열기 완료')}
else if(process.argv[2]==='close'){const d={};for(const n of F)d[n]=fs.readFileSync(f(n),'utf8');fs.writeFileSync(f('data.enc'),enc(JSON.stringify(d)));
fs.writeFileSync(f('index.html'),fs.readFileSync(path.join(__dirname,'lock.html'),'utf8').replace('__N__',N).replace('__DATA__',()=>enc(d[F[0]]).toString('base64')));console.log('잠금 완료')}
else{console.error('open 또는 close');process.exit(1)}
