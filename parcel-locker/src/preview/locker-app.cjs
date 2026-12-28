const fs=require('fs'),es=require('esbuild')
const code=es.buildSync({entryPoints:['locker-app.js'],bundle:true,minify:true,legalComments:'inline',write:false,platform:'browser'}).outputFiles[0].text.replace(/[ \t]+$/gm,'').replace(/<\/script/gi,'<\\/script')
fs.writeFileSync('../../Tu-va-app.html',`<!doctype html>
<html lang="vi"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<!-- jsQR (Apache-2.0), https://github.com/cozmo/jsQR
${fs.readFileSync('node_modules/jsqr/LICENSE','utf8')} -->
<!-- ${fs.readFileSync('node_modules/three/LICENSE','utf8')} -->
<title>GrabAir · Gửi và nhận</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f7f7f3;color:#20343a;font:16px 'Segoe UI',Arial,sans-serif;display:flex;flex-direction:column;height:100dvh}header,footer{padding:12px 3vw;display:flex;flex-wrap:wrap;align-items:center;gap:10px;background:white}header{border-bottom:1px solid #dcdfdc}footer{border-top:1px solid #dcdfdc}b{margin-right:auto;font-size:23px;letter-spacing:-.6px}b span{color:#087663}button,select{background:white;border:1px solid #caced0;color:inherit;border-radius:7px;font:600 15px 'Segoe UI',Arial;padding:8px 16px;cursor:pointer}button:hover,.active,#play{background:#006e5b;color:white;border-color:#006e5b}#stage{position:relative;flex:1;min-height:240px}canvas{display:block}
#stage:after{content:"";position:absolute;left:50%;width:1px;background:#cfd3cf;top:3%;bottom:3%}
#seek{flex:1;min-width:80px;accent-color:#00735e}#play{min-width:75px}#status{min-width:180px;font-weight:600}nav{display:grid;grid-template-columns:1fr 1fr;text-align:center;padding:10px 0;font-weight:600}
@media(max-width:650px){body{justify-content:center}#stage{min-height:0;flex:none;aspect-ratio:1.57}button,select{font-size:13px;padding:6px 10px}header,footer{gap:5px}nav{font-size:13px}#status{width:100%;text-align:center}}

:root{--tim:#4B3AA8;--muc:#1E1B33;--mo:#625E78;--vien:#DEDCE8}
*{box-sizing:border-box}[hidden]{display:none!important}
.may{background:#fff;border:9px solid var(--muc);border-radius:38px;height:min(790px,calc(100vh - 56px));overflow:auto;scrollbar-width:none}
.dau{background:var(--tim);color:#fff;padding:20px 20px 16px;border-radius:28px 28px 0 0}.dau h1{font-size:20px}.dau p{opacity:.9;font-size:14px}
.than{padding:18px 20px 24px}
.mon{display:flex;justify-content:space-between;padding-bottom:16px;border-bottom:1px solid var(--vien)}
h2{font-size:17px;margin:18px 0 8px}.mo{color:var(--mo);font-size:14px}
.cach{display:flex;gap:12px;width:100%;text-align:left;background:#fff;border:2px solid var(--vien);border-radius:12px;padding:13px 14px;margin-bottom:9px;color:inherit}
.cach i{flex:none;width:20px;height:20px;border:2px solid #9893B0;border-radius:50%;margin-top:2px}.cach[aria-checked=true]{border-color:var(--tim)}.cach[aria-checked=true] i{border:6px solid var(--tim)}
.cach:disabled{opacity:.6;cursor:default}
.chinh{width:100%;background:var(--tim);color:#fff;border:0;border-radius:12px;padding:13px;font-weight:600;margin-top:14px}.chinh:disabled{background:#B5B1C9;cursor:default}
.phu{width:100%;background:#fff;color:var(--tim);border:2px solid var(--tim);border-radius:12px;padding:11px;font-weight:600;margin-top:12px}
#lon{font-size:23px;font-weight:700;line-height:1.25}
.moc{list-style:none;margin:18px 0 0;padding:0}.moc li{padding:0 0 16px 28px;position:relative;color:var(--mo)}
.moc li:before{content:"";position:absolute;left:3px;top:5px;width:13px;height:13px;border-radius:50%;background:#D3D0E0;z-index:1}.moc li:after{content:"";position:absolute;left:8.5px;top:10px;bottom:-6px;width:2px;background:#D3D0E0}.moc li:last-child:after{display:none}
.moc .roi{color:var(--muc)}.moc .roi:before,.moc .roi:after{background:var(--tim)}.moc .dang{font-weight:600;color:var(--muc)}.moc .dang:before{background:#fff;border:4px solid var(--tim)}
.qr{text-align:center;margin-top:16px}.qr img{width:210px;height:210px;image-rendering:pixelated;display:block;margin:0 auto 6px}
#loi,.loi{color:#A1350B;margin-top:12px;font-weight:600}
#panels{display:flex;width:100%;flex:1;min-height:200px;overflow:hidden}
#stage{min-height:0;min-width:0}
#right{background:#f7f7f3;display:grid;place-items:center;width:23%;position:relative}
#mobile{font:18px/1.43 "Segoe UI",Arial,sans-serif;color:var(--muc);position:absolute;width:356px;height:682px;overflow:hidden;text-align:left;pointer-events:none;transform-origin:center center}
#mobile h1,#mobile h2,#mobile p{margin:0}#mobile h1{font-size:22px}#mobile h2{margin:22px 0 11px;font-size:18px}
#mobile .mo,#mobile .dau p{font-size:16px}#mobile b{font-size:18px;letter-spacing:0;color:inherit}#mobile .chinh{text-align:center}#mobile .chinh.pressed{background:#251b78;transform:scale(.95)}
#mobile .cach{padding:14px 11px;gap:10px}#mobile .moc{margin-top:24px}#mobile .moc li{font-size:17px;padding-bottom:17px}#mobile .moc li.dang:before{left:0}
#mobile .qr{margin-top:11px}#demoqr{width:184px;height:184px;image-rendering:pixelated}
#mobile b{margin-right:0}#demoqr{margin:0 auto 7px}#mobile .moc li.dang:before{box-sizing:border-box;left:1px;width:17px;height:17px;top:4px}
#done{text-align:center;padding:27px 0 10px}
#waiting{background:#efedf9;border-radius:10px;font-weight:600;color:var(--tim);padding:14px;margin:28px 0}
#air{margin:24px 0}
#mobile:after{position:absolute;content:'';left:37%;right:37%;height:5px;bottom:9px;background:#272439;border-radius:5px}
#right::before{position:absolute;left:0;top:3%;bottom:3%;width:1px;background:#d5d8d3;content:''}
nav{display:grid;grid-template-columns:38.5% 38.5% 23%}
@media(max-width:760px){#panels{flex:none;aspect-ratio:1.8;min-height:0}#stage{flex:1;aspect-ratio:auto}nav{font-size:11px}}
@media(max-width:760px) and (orientation:portrait){
 body{justify-content:flex-start} #panels{display:grid;grid-template-rows:min(56vw,36dvh) 1fr;grid-template-columns:100%;flex:1;min-height:480px;aspect-ratio:auto}
 #stage,#right{width:100%;height:100%;min-height:0}#right{border-top:1px solid #dadcd8}#right:before,nav{display:none}
}
@media(orientation:landscape) and (max-height:510px){
 header,footer{padding:5px 2vw;gap:6px}header b{font-size:18px}button,select{font-size:13px;padding:5px 9px}
 #panels{min-height:210px;flex:1;aspect-ratio:auto}nav{font-size:12px;padding:4px 0}#status{width:auto;min-width:120px;font-size:13px}
}
#weighPanel{margin-top:25px}
#mobile .weight-block{border-top:1px solid var(--vien);border-bottom:1px solid var(--vien);padding:19px 0}
.weight-label,.limitLabel{font-size:16px;color:var(--mo)}
#weighReading{font-size:42px;letter-spacing:-1px;font-weight:700;font-variant-numeric:tabular-nums;margin:1px 0 14px}
.ruler{position:relative;display:flex;height:12px;background:#e8e6ee;border-radius:4px;margin-bottom:14px}
.ruler i{position:absolute;top:-6px;height:24px;width:2px;background:#312b3f}
#inRange{background:#796cb8;border-radius:4px 0 0 4px}
#excess{background:#c13821;border-radius:0 4px 4px 0}
#weighPanel.over #weighReading{color:#bb351c}
#weighAction{margin:20px 0 9px;font-size:19px;line-height:1.3;font-weight:650}
#weighNext{font-size:17px;color:var(--mo)}
#mobile #weighPanel.over #weighAction{color:#922810}
#over.active{background:#aa361f;border-color:#aa361f}
header{row-gap:6px}header .jumps{display:flex;gap:8px;margin-left:10px}
header .jumps button{font-size:14px;padding:7px 10px;border:0;background:#edf3f1;color:#005f50}
header .jumps button:hover{background:#dfedeb}
@media(max-width:870px){header{gap:5px}header .jumps{margin-left:0}header .jumps button,header button{font-size:13px;padding:6px 9px}}
@media(max-width:660px){header{padding:8px 9px}header b{font-size:18px}header .jumps{width:100%;justify-content:flex-end}header button,header .jumps button{font-size:12px;padding:6px 8px}}
@media(max-height:510px) and (orientation:landscape){header .jumps{width:auto}header{padding:4px 6px}header b{font-size:16px}}

</style>
<header><b>Grab<span>Air</span></b><button id="send">Gửi hàng</button><button id="receive">Nhận hàng</button><button id="over">Quá tải</button><div class="jumps"><button id="skipScan">Xem quét mã gửi</button><button id="jumpLoad" hidden>Xem cân kiện</button></div></header>
<div id="panels"><div id="stage"></div><section id="right"><div id="mobile" class="may">
  <div class="dau"><h1>Ứng dụng mẫu</h1><p>Khách thử C</p></div>
  <div class="than" id="dat_hang">
    <div class="mon"><div><b>Thuốc theo đơn</b><div class="mo">Nhà thuốc mẫu</div></div><b>0,50 kg</b></div>
    <h2>Cách giao hàng</h2>
    <div class="cach" aria-checked="true"><i></i><span><b>Drone GrabAir, nhận tại tủ</b><span class="mo" style="display:block">Tủ Bệnh viện Hà Đông</span></span></div>
    <div class="cach" aria-checked="false"><i></i><span><b>Shipper xe máy, tận cửa</b><span class="mo" style="display:block">Dịch vụ sẵn có của ứng dụng</span></span></div>
    <div class="chinh" id="dat">Đặt hàng</div>
  </div>
  <div class="than" id="theo_doi" hidden>
    <p id="lon"></p><p class="mo" id="phu" style="margin-top:6px"></p>
    <section id="weighPanel" hidden>
  <div class="weight-block">
    <div class="weight-label">Khối lượng cả hộp</div>
    <div id="weighReading" aria-live="polite"></div>
    <div class="ruler"><div id="inRange"></div><div id="excess"></div><i></i></div>
    <div class="limitLabel">Tối đa <strong id="loadCap"></strong></div>
  </div>
  <div id="weighAction"></div>
  <div id="weighNext"></div>
</section>
<div id="waiting"></div>
    <div id="air"><svg viewBox="0 0 300 116"><path d="M20 86 Q150 -14 280 86" fill="none" stroke="#9588c9" stroke-width="3" stroke-dasharray="7 5"/><g fill="#4b3aa8"><circle cx="20" cy="86" r="8"/><circle cx="280" cy="86" r="8"/><rect x="133" y="26" width="34" height="20" rx="7"/><path d="M135 38L116 27V18H122V25L138 33M165 38L184 27V18H178V25L162 33M141 43L136 57H141L147 43M159 43L164 57H159L153 43"/></g><path d="M100 17H138M162 17H200" stroke="#4b3aa8" stroke-linecap="round" stroke-width="4"/><rect x="144" y="45" height="12" width="12" fill="#cf8c42"/></svg></div>
    <div class="qr" id="khung_qr" hidden><canvas width="250" height="250" id="demoqr"></canvas><p class="mo">Đưa mã này vào máy quét ở tủ.<br>Mã dùng một lần.</p></div>
    <div id="done"><svg width="94" height="94" viewBox="0 0 90 90"><circle cx="45" cy="45" r="44" fill="#e3f5eb"/><path d="M24 46l14 14 29-32" fill="none" stroke="#00704a" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/></svg></div>
    <ul class="moc" id="moc"><li>GrabAir nhận đơn</li><li>Drone bay tới tủ</li><li>Bạn quét QR lấy hàng</li></ul>
    <div class="chinh" id="moi">Đặt đơn mới</div>
  </div></div></section>
</div><nav><span>Toàn cảnh</span><span>Bên trong tủ</span><span>Ứng dụng</span></nav>
<footer><button id="play">Chạy</button><button id="start">Từ đầu</button><input id="seek" aria-label="Tiến trình" type="range" min="0"><select id="speed" aria-label="Tốc độ"><option>1</option><option value="1.5">1,5×</option><option value="2.5" selected>2,5×</option><option value="3.5">3,5×</option></select><span id="status"></span></footer>
<script>${code}</script></html>`)
