(()=>{const nz=s=>(s||'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');
const W={cero:0,un:1,uno:1,una:1,dos:2,tres:3,cuatro:4,cinco:5,seis:6,siete:7,ocho:8,nueve:9,diez:10,once:11,doce:12,trece:13,catorce:14,quince:15,dieciseis:16,diecisiete:17,dieciocho:18,diecinueve:19,veinte:20,veintiun:21,veintiuno:21,veintiuna:21,veintidos:22,veintitres:23,veinticuatro:24,veinticinco:25,veintiseis:26,veintisiete:27,veintiocho:28,veintinueve:29,treinta:30,cuarenta:40,cincuenta:50,sesenta:60,setenta:70,ochenta:80,noventa:90,cien:100,ciento:100,doscientos:200,trescientos:300,cuatrocientos:400,quinientos:500,seiscientos:600,setecientos:700,ochocientos:800,novecientos:900,primero:1};
const num=s=>{let t=0,c=0,ok=false;for(const w of nz(s).match(/[a-z0-9]+/g)||[]){if(/^\d+$/.test(w)){c+=+w;ok=true}else if(w in W){c+=W[w];ok=true}else if(w=='mil'){c=Math.floor(c/1000)*1000+(c%1000||1)*1000;ok=true}else if(/^millon/.test(w)){t+=(c||1)*1e6;c=0;ok=true}}return ok?t+c:null};
const M='enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split(' ');
const DIA='(?:treinta y uno|treinta|veinti[a-zéó]+|veinte|dieci[a-zé]+|primero|uno|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce|trece|catorce|quince|\\d{1,2})';
const get=(re,s)=>((s.match(re)||[])[1]||'').replace(/^[ .,:]+|[ .,:]+$/g,'');
const P={'san jose':'San José',alajuela:'Alajuela',cartago:'Cartago',heredia:'Heredia',guanacaste:'Guanacaste',puntarenas:'Puntarenas',limon:'Limón'};
const parts=document.body.innerText.split(/Referencia N°:?\s*(\d{10})/), out={};
for(let i=1;i<parts.length;i+=2){const ref=parts[i], f=parts[i-1].replace(/^\s*, publicaci[oó]n[^\n]*?de \d+/,'').replace(/\s+/g,' ');
 const bases=[...f.matchAll(/base de(?: la suma de)? (.{3,200}?) (COLONES|D[OÓ]LARES)(?: CON (.{2,90}?) (?:C[EÉ]NTIMOS|CENTAVOS))?/gi)];
 if(!bases.length||!/remat/i.test(f)||/veh[ií]culo|motocicleta/i.test(f.slice(0,700)))continue;
 let prov=get(/provincia de (San Jos[eé]|Alajuela|Cartago|Heredia|Guanacaste|Puntarenas|Lim[oó]n)/i,f)||get(/partido de (San Jos[eé]|Alajuela|Cartago|Heredia|Guanacaste|Puntarenas|Lim[oó]n)/i,f);
 prov=P[nz(prov)];if(!['San José','Alajuela','Cartago','Heredia'].includes(prov))continue;
 const montos=bases.map(b=>num(b[1])+(num(b[3])||0)/100);
 const fechas=[];for(const m of f.matchAll(new RegExp('\\b(?:del|de|el)\\s+(?:d[ií]a\\s+)?('+DIA+')\\s+de\\s+('+M.join('|')+'|setiembre)\\s+(?:del?\\s+)?(?:año\\s+)?(dos mil(?: veinti[a-zéó]+| treinta(?: y [a-z]+)?)?|20\\d\\d)\\b','gi'))){
  const mes=nz(m[2])=='setiembre'?9:M.indexOf(nz(m[2]))+1,x=num(m[3])+'-'+String(mes).padStart(2,'0')+'-'+String(num(m[1])).padStart(2,'0');
  if(/matr|emisi/i.test(m[0]))continue;if(x>='2027'&&!fechas.includes(x))fechas.push(x);if(fechas.length==3)break}
 const nat=get(/(?:la cual|el cual|que) es (?:terreno )?(?:NATURALEZA:? )?([^.]{3,90})/i,f).split(/\.? ?Situad/i)[0].slice(0,60);
 const canton=get(/cant[oó]n:?\s*(?:\(?\d+\)?\s*-?\s*)?([A-ZÁÉÍÓÚÑa-záéíóúñ ]+?)(?=,| de la|;|\.)/i,f).toLowerCase().replace(/(^|\s)\S/g,c=>c.toUpperCase());
 const finca=num(get(/matr[ií]cula(?: de folio real)?(?: n[uú]mero| N[°º])?\s*:?\s*([^,;]+?)(?=,|;| derecho| la cual|-)/i,f))||'';
 const ok2=montos.length>1&&Math.abs(montos[1]-montos[0]*.75)<2?1:0;
 out[ref]=[ref,get(/(\d\d-\d{6}-\d{4}-[A-Z]{2})/,f),finca,montos[0],/COL/i.test(bases[0][2])?'CRC':'USD',fechas.join(','),prov,canton,num(get(/MIDE:? ([^.;]+?) ?(?:METROS|M2)/i,f))||0,nat,get(/((?:libre de|soportando)[^;]{0,2000}?)(?=;| s[aá]quese)/i,f).slice(0,110),get(/[A-Z]{2}\.?,?\s*((?:JUZGADO|TRIBUNAL)[^.]{5,130})/,f),ok2].map(v=>String(v).replace(/\|/g,' ')).join('|')}
const L=Object.values(out), t='@@INI@@\n'+L.join('\n')+'\n@@FIN@@';
(document.querySelector('article')||document.body).textContent=t+' .'.repeat(45000);
return [L.length,t.length]})()
