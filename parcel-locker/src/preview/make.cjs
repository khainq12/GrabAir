const es=require('esbuild'),fs=require('fs');
es.buildSync({entryPoints:['view.js'],bundle:true,minify:true,legalComments:'inline',outfile:'app.js',platform:'browser'});
const code=fs.readFileSync('app.js','utf8').replace(/[ \t]+$/gm,'').replace(/<\/script/gi,'<\\/script');
const license=fs.readFileSync('node_modules/three/LICENSE','utf8').trim();
const page=`<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>GrabAir | GA06</title>
<!--
${license}
-->
<style>*{box-sizing:border-box}body{margin:0;background:#f5f4f0;color:#252627;font:15px/1.5 Segoe UI,Arial,sans-serif;display:flex;flex-direction:column;height:100dvh}header,footer{background:white;padding:12px 3vw}header{border-bottom:1px solid #ddd9d2;display:flex;gap:14px;align-items:center;flex-wrap:wrap}strong{font-size:22px;letter-spacing:-.7px}strong span{color:#9c662e}nav,.tools{display:flex;flex-wrap:wrap;gap:5px;align-items:center}button,select,label{font:inherit;font-weight:600;color:inherit;font-size:14px;border:1px solid #ccc9c2;border-radius:7px;background:white;padding:7px 12px}button,label,input{cursor:pointer}button:hover,.on{background:#282928;color:white}#stage{flex:1;position:relative;min-height:300px;overflow:hidden;background:#f5f4f0}canvas{display:block}#params{position:absolute;top:10px;left:3vw;color:#383838;font-size:15px;background:#ffffffea;padding:4px 9px;border-radius:4px;pointer-events:none}.tools{padding:8px 3vw}footer{display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px}small{color:#565451}input{accent-color:#54514b}#info{font-weight:600}@media(max-width:700px){button,select,label{font-size:12px;padding:6px}header{gap:5px}strong{font-size:18px}small{font-size:11px}}</style>
<header><strong>Grab<span>Air</span></strong><nav>
<button data-v="full">Toàn tủ</button><button data-v="cut">Bên trong</button><button data-v="fork">Khe luồn càng</button><button data-v="lift">Thang & càng</button><button data-v="top">Bệ đáp</button><button data-v="box">Hộp hai khe</button><button data-v="fold">Gấp hộp</button><button data-v="drive">Điện</button>
</nav></header>
<div class="tools">
<select id="foldStep" hidden aria-label="Bước gấp hộp"></select>
<select id="flow" aria-label="Quy trình"><option value="dispatch">Tủ → Drone</option><option value="receive">Drone → Tủ</option><option value="center">Căn tâm</option></select>
<select id="pose" aria-label="Ngăn"><option>A1</option><option>A2</option><option selected>A3</option><option>B1</option><option>B2</option><option>B3</option></select>
<button id="play">Chạy</button><button id="reset">Từ đầu</button>
<input id="seek" type="range" min="0" max="1000" value="0" style="flex:1;min-width:120px" aria-label="Tiến trình">
<span id="clock"></span><button id="fit">Đặt lại góc nhìn</button></div>
<div id="stage"><span id="params"></span></div><footer><span id="info"></span><small>R0 · Mô phỏng</small></footer>
<script>${code}</script></html>`;
fs.writeFileSync('../../Parcel-Locker.html',page);
console.log('viewer',page.length);
