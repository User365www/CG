const $=id=>document.getElementById(id),canvas=$("canvas"),ctx=canvas.getContext("2d");
let last=null,bounds=[-10,10,-10,10];
function parseRows(id,count){
 return $(id).value.trim().split(/\n+/).filter(Boolean).map((line,i)=>{
  const a=line.trim().split(/[,\s]+/).map(Number);
  if(a.length!==count||a.some(v=>!Number.isFinite(v)))throw Error(`Строка ${i+1}: нужно ${count} чисел.`);
  return a;
 });
}
function getSegments(){return parseRows("segments",4)}
function getShape(){
 if($("mode").value==="rectangle")return {window:["xmin","ymin","xmax","ymax"].map(id=>Number($(id).value))};
 return {polygon:parseRows("polygon",2)};
}
function mapPoint(x,y){
 const [xmin,xmax,ymin,ymax]=bounds,pad=35;
 const s=Math.min((canvas.width-2*pad)/(xmax-xmin),(canvas.height-2*pad)/(ymax-ymin));
 const w=(xmax-xmin)*s,h=(ymax-ymin)*s,ox=(canvas.width-w)/2,oy=(canvas.height-h)/2;
 return [ox+(x-xmin)*s,canvas.height-(oy+(y-ymin)*s)];
}
function nice(v){const p=10**Math.floor(Math.log10(v||1)),n=v/p;return (n<1.5?1:n<3.5?2:n<7.5?5:10)*p}
function line(a,b,color,width=2){
 const p=mapPoint(...a),q=mapPoint(...b);ctx.beginPath();ctx.strokeStyle=color;ctx.lineWidth=width;ctx.moveTo(...p);ctx.lineTo(...q);ctx.stroke();
}
function draw(){
 let seg=[],shape={};try{seg=getSegments();shape=getShape()}catch(e){}
 const pts=[];seg.forEach(s=>pts.push([s[0],s[1]],[s[2],s[3]]));
 if(shape.window){const [a,b,c,d]=shape.window;pts.push([a,b],[c,d])}
 if(shape.polygon)pts.push(...shape.polygon);
 if(!pts.length)pts.push([-5,-5],[5,5]);
 let xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1]),xmin=Math.min(...xs),xmax=Math.max(...xs),ymin=Math.min(...ys),ymax=Math.max(...ys);
 if(xmin===xmax){xmin--;xmax++}if(ymin===ymax){ymin--;ymax++}
 let px=(xmax-xmin)*.12,py=(ymax-ymin)*.12;bounds=[xmin-px,xmax+px,ymin-py,ymax+py];
 ctx.clearRect(0,0,canvas.width,canvas.height);
 const step=nice(Math.max(bounds[1]-bounds[0],bounds[3]-bounds[2])/12);
 ctx.strokeStyle="#e8e8e8";ctx.lineWidth=1;
 for(let x=Math.ceil(bounds[0]/step)*step;x<=bounds[1];x+=step){let p=mapPoint(x,0);ctx.beginPath();ctx.moveTo(p[0],0);ctx.lineTo(p[0],canvas.height);ctx.stroke();ctx.fillStyle="#555";ctx.font="12px Arial";ctx.fillText(Number(x.toFixed(4)),p[0]+3,canvas.height/2+14)}
 for(let y=Math.ceil(bounds[2]/step)*step;y<=bounds[3];y+=step){let p=mapPoint(0,y);ctx.beginPath();ctx.moveTo(0,p[1]);ctx.lineTo(canvas.width,p[1]);ctx.stroke();ctx.fillStyle="#555";ctx.font="12px Arial";ctx.fillText(Number(y.toFixed(4)),canvas.width/2+5,p[1]-3)}
 const o=mapPoint(0,0);ctx.strokeStyle="#555";ctx.lineWidth=1.5;ctx.beginPath();ctx.moveTo(0,o[1]);ctx.lineTo(canvas.width,o[1]);ctx.moveTo(o[0],0);ctx.lineTo(o[0],canvas.height);ctx.stroke();
 ctx.beginPath();ctx.strokeStyle="#d13c35";ctx.fillStyle="rgba(209,60,53,.07)";ctx.lineWidth=2.5;
 if(shape.window){const [a,b,c,d]=shape.window,poly=[[a,b],[c,b],[c,d],[a,d]];poly.forEach((v,i)=>{let p=mapPoint(...v);i?ctx.lineTo(...p):ctx.moveTo(...p)});ctx.closePath();ctx.fill();ctx.stroke()}
 else if(shape.polygon?.length>=3){shape.polygon.forEach((v,i)=>{let p=mapPoint(...v);i?ctx.lineTo(...p):ctx.moveTo(...p)});ctx.closePath();ctx.fill();ctx.stroke()}
 seg.forEach(s=>line([s[0],s[1]],[s[2],s[3]],"#2868a8",2));
 if(last)last.results.forEach(r=>{if(r)line(r[0],r[1],"#208548",4)});
}
async function execute(){
 try{
  const segments=getSegments(),shape=getShape(),mode=$("mode").value;
  const r=await fetch("/clip",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({segments,mode,...shape})});
  const data=await r.json();if(!r.ok)throw Error(data.error||"Ошибка отсечения");
  last=data;draw();$("status").textContent="Отсечение выполнено.";
  $("summary").textContent=`Всего отрезков: ${data.total}. Видимых: ${data.visible}. Полностью отброшено: ${data.total-data.visible}.`;
 }catch(e){$("status").textContent=e.message;$("summary").textContent=""}
}
$("clip").onclick=execute;
$("mode").onchange=()=>{$("rectangleFields").hidden=$("mode").value!=="rectangle";$("polygonFields").hidden=$("mode").value!=="polygon";last=null;draw()};
$("example").onclick=()=>{$("segments").value="-8 0 8 0\n-7 -5 7 5\n-2 -7 -2 7\n-8 5 -6 7\n1 1 7 7\n-10 -2 10 -2";$("xmin").value=-5;$("ymin").value=-4;$("xmax").value=5;$("ymax").value=4;$("polygon").value="-4 -3\n4 -3\n5 2\n0 5\n-5 2";last=null;draw();$("status").textContent="Пример восстановлен.";$("summary").textContent=""};
["segments","xmin","ymin","xmax","ymax","polygon"].forEach(id=>$(id).addEventListener("input",()=>{last=null;draw()}));
$("file").onchange=async e=>{const f=e.target.files[0];if(!f)return;try{const r=await fetch("/parse",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({text:await f.text()})});const d=await r.json();if(!r.ok)throw Error(d.error);$("segments").value=d.segments.map(s=>s.join(" ")).join("\n");["xmin","ymin","xmax","ymax"].forEach((id,i)=>$(id).value=d.window[i]);$("mode").value="rectangle";$("mode").onchange();$("status").textContent=`Загружено отрезков: ${d.segments.length}`;}catch(err){$("status").textContent="Ошибка файла: "+err.message}};
draw();
