const es=require('esbuild'),fs=require('fs');

const build=s=>es.buildSync({entryPoints:[s],bundle:true,minify:true,legalComments:'inline',write:false,platform:'browser'}).outputFiles[0].text.replace(/[ \t]+$/gm,'').replace(/<\/script/gi,'<\\/script');
const code=build('delivery.js')
const license=fs.readFileSync('node_modules/three/LICENSE','utf8').trim()
const page=`<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<!-- ${license} -->
<title>GrabAir · Giao nhận</title>
<style>
*{box-sizing:border-box}body{background:#f7f7f3;color:#233237;margin:0;display:flex;flex-direction:column;height:100dvh;font:15px/1.4 'Segoe UI',sans-serif}
header,footer,nav{display:flex;align-items:center;flex-wrap:wrap;gap:9px}
header,footer{padding:12px 2.5vw;background:white}header{border-bottom:1px solid #dfdfd9}footer{border-top:1px solid #dfdfd9}
b{font-size:23px;letter-spacing:-.7px;margin-right:auto}b span{color:#007d66}
button,select{border:1px solid #d4d6d2;background:white;color:inherit;border-radius:7px;font:600 14px 'Segoe UI';padding:8px 12px;cursor:pointer}
button:hover,#play{background:#006b59;color:white}#play{min-width:72px}
nav{justify-content:center;gap:6px;padding:6px 2vw 10px}nav button{background:transparent;border:0}label{font-weight:600;font-size:14px}
input{accent-color:#007766;cursor:pointer}
#stage{flex:1;position:relative;min-height:320px;overflow:hidden}#stageName{position:absolute;top:14px;left:2.6vw;font-weight:600;font-size:17px;pointer-events:none;background:#f7f7f3e0;padding:4px 10px;border-radius:4px}
#scrub{flex:1;min-width:100px}#clock{min-width:44px;font-variant-numeric:tabular-nums}
@media(max-width:700px){header,footer,nav{gap:4px}button,select,label{font-size:12px;padding:6px}b{font-size:18px}#stageName{font-size:14px}#play{min-width:60px}}
</style>
<header><b>Grab<span>Air</span></b>
<label>Gửi <select id="source"><option>A1</option><option>A2</option><option selected>A3</option><option>B1</option><option>B2</option><option>B3</option></select></label>
<label>Nhận <select id="target" ><option>A1</option><option>A2</option><option>A3</option><option>B1</option><option selected>B2</option><option>B3</option></select></label>
<select id="camera" aria-label="Góc nhìn"><option value="follow">Theo kiện</option><option value="world">Toàn tuyến</option><option value="drone">Drone</option><option value="grip">Hai móc</option><option value="tray">Mặt đặt hộp</option><option value="bottom">Mặt dưới khay</option></select>
<label><input id="guard" type="checkbox" checked>Tấm chữ U</label>
<label><input id="cut" type="checkbox">Tháo vỏ</label>
</header><div id="stage"><span id="stageName"></span></div>
<nav><button data-t="1.4">Hạ cánh</button><button data-t="11.4">Đặt hộp</button><button data-t="32.4" data-k="grip">Kẹp hộp</button><button data-t="43.8">D1 về trạm</button><button data-t="53">D2 giao hàng</button><button data-t="68.2" data-k="grip">Nhả hộp</button><button data-t="92">Lấy hàng</button></nav>
<footer><button id="play">Chạy</button><button id="home">Từ đầu</button><input type="range" id="scrub" min="0" step="1" aria-label="Tiến trình"><span id="clock"></span><select id="speed" aria-label="Tốc độ"><option value=".6">0,6×</option><option value="1">1×</option><option value="2" selected>2×</option><option value="3">3×</option></select></footer>
<script>${code}</script></html>`
fs.writeFileSync('../../Giao-nhan.html',page)
