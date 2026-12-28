// BÀN ĐIỀU PHỐI. Trang này chỉ vẽ và gửi yêu cầu, mọi tính toán nằm ở máy chủ.
const $ = id => document.getElementById(id), SVG = 'http://www.w3.org/2000/svg';
const MAU = {xanh: '#00784A', bay: '#1B5AA6', muc: '#16261F', cam_bay: '#A3216B', canh_bao: '#B4480A'};
const PTIT = [20.9735, 105.7895], VAN_PHU = [20.9600, 105.7640], BENH_VIEN = [20.9725, 105.7760], AEON = [20.9880, 105.7520], YEN_NGHIA = [20.9515, 105.7480];
const don = {can_nang_kg: 0.5, nguoi_gui: PTIT, nguoi_nhan: AEON};       // nguoi_gui là cửa hàng có hàng
const VI_DU = [
  ['Thuốc 0,5 kg, đi trung tâm PTIT', 0.5, PTIT, AEON],
  ['Cửa hàng khác, đi trung tâm Văn Phú', 0.5, VAN_PHU, AEON],
  ['Khách ở gần cửa hàng, xe máy nhanh hơn', 0.5, PTIT, BENH_VIEN],
  ['Hàng 3 kg, quá nặng', 3, PTIT, BENH_VIEN],
  ['Người nhận ở xa tủ', 0.5, PTIT, [20.9640, 105.7850]],
  ['Cửa hàng xa mọi trung tâm', 0.5, [20.9480, 105.7950], BENH_VIEN],
  ['Bay quá xa', 0.5, PTIT, YEN_NGHIA]];
let khung, cach_cam = 0, diem = {}, tt = {drone: [], don: [], o_tu: []};     // tt: trạng thái mới nhất từ máy chủ
let dat_gi = null, luot = 0, don_mo = null, drone_mo = 'D1', o_mo = '';

// ---- Việc lặt vặt ----
const so = (v, le = 1) => (+v).toLocaleString('vi', {maximumFractionDigits: le});
function the(loai, chu = '', lop = '') { const e = document.createElement(loai); e.textContent = chu; e.className = lop; return e; }
function ve(loai, thuoc_tinh, chu) {
  const e = document.createElementNS(SVG, loai);
  for (const k in thuoc_tinh) e.setAttribute(k, thuoc_tinh[k]);
  if (chu) e.textContent = chu;
  return e;
}
async function goi(cach, duong, than) {
  const r = await fetch(duong, {method: cach, headers: {'Content-Type': 'application/json'}, body: than && JSON.stringify(than)});
  return r.json();
}
// Đổi vị trí thật sang chỗ trên hình, và ngược lại
const x = p => (p[1] - khung[1]) / (khung[3] - khung[1]) * 1000;
const y = p => (khung[2] - p[0]) / (khung[2] - khung[0]) * 820;
const nguoc = (a, b) => [khung[2] - b / 820 * (khung[2] - khung[0]), khung[1] + a / 1000 * (khung[3] - khung[1])];
const diem_anh = m => m / 111320 / (khung[2] - khung[0]) * 820;
const noi = ds => (ds || []).map(p => x(p).toFixed(1) + ',' + y(p).toFixed(1)).join(' ');
const chu_vien = {stroke: '#fff', 'stroke-width': 5, 'paint-order': 'stroke'};

// ---- Bản đồ ----
async function mo_ban_do() {
  const d = await goi('GET', '/ban-do');
  khung = d.nen.khung; cach_cam = d.cach_vung_cam_m; diem = Object.fromEntries(d.diem.map(t => [t.ma, t]));
  const KIEU = {nuoc: ['#C5DBE8', '#C5DBE8', 1], song: ['none', '#ADCDE0', 6], nho: ['none', '#D5DDD7', 3], lon: ['none', '#FFFFFF', 7]};
  $('bd').append(ve('defs', {}));
  $('bd').querySelector('defs').innerHTML = `<pattern id="gach" width="12" height="12" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="12" height="12" fill="${MAU.cam_bay}" fill-opacity=".1"/><path d="M0 0V12" stroke="${MAU.cam_bay}" stroke-width="3" stroke-opacity=".55"/></pattern>`;
  for (const loai of ['nuoc', 'song', 'nho', 'lon']) for (const [k, net] of d.nen.net) if (k === loai)
    $('bd').append(ve('polyline', {points: noi(net), fill: KIEU[k][0], stroke: KIEU[k][1], 'stroke-width': KIEU[k][2]}));
  for (const id of ['cam', 'du_kien', 'duong_bay', 'cac_diem', 'shipper', 'may']) $('bd').append(ve('g', {id, 'pointer-events': 'none'}));
  for (const t of d.diem) ve_diem(t, d.ban_kinh_m);
  ve_cam(d.vung_cam);
  $('khach').replaceChildren(...d.khach.map(k => new Option(`${k.ho_ten}, số đuôi ${k.duoi_sdt}`, k.id)));
  $('tu').replaceChildren(...d.diem.filter(t => t.loai === 'tu').map(t => new Option(t.ten, t.ma))); $('tu').value = 'T1';
  $('vd').replaceChildren(...VI_DU.map((v, i) => new Option(v[0], i)));
  $('nhanh').textContent = `Thời gian chạy nhanh gấp ${d.nhanh_gap} lần.`;
  xet(); theo_doi();
}
// Trung tâm là hình tròn chữ T. Mỗi tủ là một ô vuông chia bốn ngăn. Ngăn tô đặc là có hàng, viền xanh dương là đang giữ chỗ
function ve_diem(t, ban_kinh) {
  const cx = x(t.vi_tri), cy = y(t.vi_tri), r = t.loai === 'tram' ? 20 : diem_anh(ban_kinh), g = ve('g', {}), phai = cx > 700, tren = t.loai === 'tram' ? phai : cy - r > 40;
  if (t.loai === 'tu') g.append(ve('circle', {cx, cy, r, fill: MAU.xanh, 'fill-opacity': .07, stroke: MAU.xanh, 'stroke-opacity': .55, 'stroke-width': 2, 'stroke-dasharray': '3 6'}));
  g.append(ve('rect', {x: cx - 18, y: cy - 18, width: 36, height: 36, fill: t.loai === 'tram' ? MAU.xanh : '#fff', stroke: MAU.xanh, 'stroke-width': 4, rx: t.loai === 'tram' ? 18 : 2}));
  if (t.loai === 'tram') g.append(ve('text', {x: cx, y: cy + 8, 'text-anchor': 'middle', 'font-size': 23, 'font-weight': 700, fill: '#fff'}, 'T'));
  else for (let i = 0; i < 4; i++) g.append(ve('rect', {id: `ngan_${t.ma}_${i + 1}`, x: cx - 12 + i % 2 * 13, y: cy - 12 + (i >> 1) * 13, width: 11, height: 11, fill: '#DDE4E0'}));
  g.append(ve('text', {x: phai ? cx + 60 : cx, y: tren ? cy - r - 12 : cy + r + 28, 'text-anchor': phai ? 'end' : 'middle', 'font-size': 23, 'font-weight': 600, fill: MAU.muc, ...chu_vien}, t.ten));
  $('cac_diem').append(g);
}
function ve_cam(ds) {
  $('cam').replaceChildren(...ds.flatMap(v => {
    const cx = x(v.tam), cy = y(v.tam);
    return [ve('circle', {cx, cy, r: diem_anh(v.ban_kinh_m + cach_cam), fill: 'none', stroke: MAU.cam_bay, 'stroke-width': 2, 'stroke-dasharray': '7 6'}),
      ve('circle', {cx, cy, r: diem_anh(v.ban_kinh_m), fill: 'url(#gach)', stroke: MAU.cam_bay, 'stroke-width': 3}),
      ve('text', {x: cx, y: cy + 7, 'text-anchor': 'middle', 'font-size': 21, 'font-weight': 700, fill: '#7E1450', ...chu_vien}, 'Cấm bay')];
  }));
}
// Nhãn cạnh drone, giống nhãn trên màn hình ra-đa: tên, pin, còn mấy phút
function ve_may_bay() {
  for (const d of tt.drone) {
    let g = $('bay_' + d.ma), dg = $('dg_' + d.ma);
    if (!g) {
      dg = ve('polyline', {id: 'dg_' + d.ma, fill: 'none', stroke: MAU.bay, 'stroke-width': 5, 'stroke-linejoin': 'round', 'stroke-dasharray': '2 9', 'stroke-linecap': 'round'});
      g = ve('g', {id: 'bay_' + d.ma, class: 'may_bay'});
      for (const [a, b] of [[-13, -13], [13, -13], [-13, 13], [13, 13]]) g.append(ve('line', {x1: 0, y1: 0, x2: a, y2: b, stroke: MAU.muc, 'stroke-width': 4}), ve('circle', {cx: a, cy: b, r: 8, fill: '#fff', stroke: MAU.muc, 'stroke-width': 3}));
      g.append(ve('circle', {r: 7, fill: MAU.muc}), ve('path', {class: 'day', stroke: MAU.muc, 'stroke-width': 2}), ve('rect', {class: 'nhan', height: 56, rx: 3}),
        ve('text', {class: 'c1', 'font-size': 20, 'font-weight': 700, fill: '#fff'}), ve('text', {class: 'c2', 'font-size': 19, fill: '#fff'}));
      $('duong_bay').append(dg); $('may').append(g);
    }
    const thay = (d.viec && !d.cho_hang) || d.hong; g.style.display = thay ? '' : 'none';       // đang đỗ thì xem ở dải đội drone, khỏi vẽ
    dg.setAttribute('points', noi(d.duong));
    if (!thay) continue;
    const c1 = g.querySelector('.c1'), c2 = g.querySelector('.c2'), nhan = g.querySelector('.nhan');
    c1.textContent = d.ten;
    c2.textContent = d.hong ? 'cần người tới lấy' : d.mat_song ? 'mất sóng' : `pin ${Math.round(d.pin)}%` + (d.phut_con ? `, còn ${so(d.phut_con)} phút` : '');
    const rong = Math.max(c1.getComputedTextLength(), c2.getComputedTextLength()) + 20, trai = x(d.vi_tri) + rong + 50 > 990, cao = y(d.vi_tri) < 150 ? 24 : -80, bx = trai ? -34 - rong : 34;
    nhan.setAttribute('x', bx); nhan.setAttribute('y', cao); nhan.setAttribute('width', rong); nhan.setAttribute('fill', d.hong || d.mat_song || d.cho_doi ? MAU.canh_bao : MAU.muc);
    c1.setAttribute('x', bx + 10); c1.setAttribute('y', cao + 22); c2.setAttribute('x', bx + 10); c2.setAttribute('y', cao + 46);
    g.querySelector('.day').setAttribute('d', `M0 0L${trai ? -34 : 34} ${cao < 0 ? -40 : 40}`);
    g.style.transform = `translate(${x(d.vi_tri)}px, ${y(d.vi_tri)}px)`;
  }
}
// Shipper đang chạy từ cửa hàng tới trung tâm
function ve_shipper() {
  $('shipper').replaceChildren(...tt.drone.filter(d => d.shipper).flatMap(d => {
    const s = d.shipper, cx = x(s.vi_tri), cy = y(s.vi_tri);
    return [ve('line', {x1: x(s.cua_hang), y1: y(s.cua_hang), x2: x(s.trung_tam), y2: y(s.trung_tam), stroke: MAU.canh_bao, 'stroke-width': 4, 'stroke-dasharray': '10 7'}),
      ve('circle', {cx: x(s.cua_hang), cy: y(s.cua_hang), r: 8, fill: '#fff', stroke: MAU.canh_bao, 'stroke-width': 4}),
      ve('circle', {cx, cy, r: 13, fill: MAU.canh_bao, stroke: '#fff', 'stroke-width': 3}),
      ve('text', {x: cx + 22, y: cy + 7, 'text-anchor': 'start', 'font-size': 19, 'font-weight': 700, fill: MAU.canh_bao, ...chu_vien}, `Shipper, ${so(s.phut)} phút`)];
  }));
}
$('bd').onclick = async e => {
  if (!dat_gi) return;
  const p = new DOMPoint(e.clientX, e.clientY).matrixTransform($('bd').getScreenCTM().inverse()), cho = nguoc(p.x, p.y);
  if (dat_gi === 'cam') doi_cam('POST', {tam: cho, ban_kinh_m: +$('bk').value});
  else { don[dat_gi] = cho; xet(); }
};
function chon_dat(v) {
  dat_gi = dat_gi === v ? null : v;
  for (const [id, k] of [['b_gui', 'nguoi_gui'], ['b_nhan', 'nguoi_nhan'], ['b_cam', 'cam']]) $(id).setAttribute('aria-pressed', dat_gi === k);
  $('khung_bd').classList.toggle('dat_diem', !!dat_gi); $('hang_cam').hidden = dat_gi !== 'cam';
  if (dat_gi && dat_gi !== 'cam') mo_ngan('don');
}
async function doi_cam(cach, than) {
  const k = await goi(cach, '/vung-cam', than);
  if (k.loi) return alert(k.loi);
  ve_cam(k); xet();
}

// ---- Tạo đơn: hỏi thử trước, bấm nút mới cho bay ----
async function xet() {
  $('kg').value = don.can_nang_kg; $('kg_so').textContent = so(don.can_nang_kg) + ' kg';
  const lan = ++luot, k = await goi('POST', '/don', don);
  if (lan !== luot) return;                                // đã có lần bấm mới hơn, bỏ kết quả cũ
  const g = $('du_kien'), A = k.noi_gui.vi_tri, B = k.noi_nhan.vi_tri, mau = k.nhan ? MAU.xanh : MAU.canh_bao;
  const vong = k.duong && k.bay_km > k.bay_thang_km;
  g.replaceChildren(ve('line', {x1: x(don.nguoi_gui), y1: y(don.nguoi_gui), x2: x(A), y2: y(A), stroke: MAU.canh_bao, 'stroke-width': 5, 'stroke-dasharray': '10 7'}));
  if (vong || !k.duong) g.append(ve('line', {x1: x(A), y1: y(A), x2: x(B), y2: y(B), stroke: '#7A8A81', 'stroke-width': 3, 'stroke-dasharray': '4 8'}));
  if (k.duong) g.append(ve('polyline', {points: noi(k.duong), fill: 'none', stroke: mau, 'stroke-width': 5, 'stroke-linejoin': 'round', 'stroke-dasharray': k.nhan ? '' : '12 10'}));
  for (const [p, chu] of [[don.nguoi_gui, 'Cửa hàng'], [don.nguoi_nhan, 'Nhận']])
    g.append(ve('path', {d: `M${x(p)} ${y(p)}l-10-20a11.5 11.5 0 1 1 20 0z`, fill: MAU.muc, stroke: '#fff', 'stroke-width': 2}), ve('text', {x: x(p) + (chu === 'Cửa hàng' ? -16 : 16), y: y(p) - 14, 'text-anchor': chu === 'Cửa hàng' ? 'end' : 'start', 'font-size': 21, 'font-weight': 700, fill: MAU.muc, ...chu_vien}, chu));
  const het_drone = k.xet_drone.length > 0;
  $('kq').textContent = k.nhan ? 'Giao được bằng drone' : het_drone ? 'Chưa có drone đi được' : 'Không giao bằng drone, để shipper giao thẳng';
  $('kq').className = k.nhan ? 'dat' : 'hong';
  $('tom').textContent = k.nhan ? `Shipper lấy hàng đưa tới ${k.noi_gui.ten}: ${so(k.km_shipper)} km, ${so(k.phut_shipper)} phút. ${k.drone.ten} ${k.drone.km_toi ? `bay ${so(k.drone.km_toi)} km về đó chờ, rồi` : 'đang ở sẵn đó,'} bay tới tủ: ${so(k.bay_km)} km, ${so(k.phut_bay)} phút. Tính từ lúc shipper cầm hàng, cả đơn khoảng ${so(k.phut_tong)} phút. Shipper chạy thẳng tới khách mất khoảng ${so(k.phut_xe_may)} phút.` + (k.phut_xe_may <= k.phut_tong ? ' Đơn này để xe máy giao thì nhanh hơn.' : '') + (vong ? ` Bay thẳng ${so(k.bay_thang_km)} km nhưng vướng vùng cấm.` : '')
    : het_drone ? 'Chờ drone về hoặc sạc thêm, gấp thì để shipper giao thẳng.' : 'Lý do là dòng có dấu ✗ bên dưới.';
  $('giao').disabled = !k.nhan;
  const dong = (dat, ten, ct) => { const e = the('div', '', 'dong'); e.append(the('b', dat ? '✓' : '✗', dat ? 'dat' : 'hong'), the('b', ten), the('span', ct)); return e; };
  $('dk').replaceChildren(...k.dieu_kien.map(d => dong(d.dat, d.ten, d.chi_tiet)));
  $('xet').hidden = !het_drone;
  $('ds_xet').replaceChildren(...k.xet_drone.map(r => {
    const chon = k.drone && k.drone.ma === r.ma, ten = tt.drone.find(d => d.ma === r.ma)?.ten || r.ma;
    const ct = r.pin_can == null ? '' : `Cả chuyến cần ${Math.round(r.pin_can)}% pin, ` + (r.pin_con >= 0 ? `về trung tâm còn ${Math.round(r.pin_con)}%` : 'hết pin giữa đường');
    return dong(!r.ly_do, ten + (chon ? ', được chọn' : r.ly_do ? `, ${r.ly_do}` : ', đi được nhưng xa hơn hoặc ít pin hơn'), ct);
  }));
}
$('giao').onclick = async () => {
  $('giao').disabled = true;
  const k = await goi('POST', '/giao', {...don, khach: +$('khach').value});
  if (k.so_don) don_mo = k.so_don;
  xet();
};

// ---- Danh sách đơn ----
const TT = {'Shipper đang lấy hàng': ['Shipper đang lấy hàng', 'bay', 1], 'Đang đi giao': ['Drone đang giao', 'bay', 2], 'Chờ lấy': ['Chờ khách lấy', 'cho', 3], 'Đã lấy': ['Khách đã lấy', '', 5], 'Shipper đang giao': ['Shipper đang mang tới nhà', 'bay', 4],
  'Đã giao tận nhà': ['Đã giao tận nhà', '', 5], 'Chuyển cho shipper': ['Chuyển cho shipper', 'nho_shipper', 0], 'Đã huỷ': ['Đã huỷ', '', 0],
  'Chờ thu hồi': ['Chờ nhân viên thu hồi', 'nho_shipper', 0], 'Đã thu hồi': ['Đã thu hồi về trung tâm', '', 0]};
const trong_tu = o => ['Chờ lấy', 'Chờ thu hồi'].includes(o.trang_thai);
function ve_cac_don() {
  if (!tt.don.length) return $('cac_don').replaceChildren(the('p', 'Chưa có đơn nào. Bấm "Giao đơn này" ở cột bên phải để cho drone bay.', 'trong'));
  $('cac_don').replaceChildren(...tt.don.map(n => {
    const [chu, lop, buoc] = TT[n.trang_thai], e = the('div', '', 'don' + (don_mo === n.so ? ' mo' : '')), b = the('button'), dau = the('div', '', 'dau');
    dau.append(the('b', 'Đơn ' + n.so), the('span', chu, 'tt ' + lop));
    b.append(dau, the('div', `${n.tu} tới ${n.den}`, 'nho')); b.setAttribute('aria-expanded', don_mo === n.so);
    if (buoc) {                         // năm đoạn: nhận đơn, shipper tới trung tâm, bay, ở tủ, tới tay khách
      const v = the('div', '', 'buoc');
      for (let i = 0; i < 5; i++) v.append(the('i', '', i < buoc ? 'roi' : i === buoc && buoc !== 5 ? 'dang' : ''));
      b.append(v);
    }
    b.onclick = () => { don_mo = don_mo === n.so ? null : n.so; ve_cac_don(); };
    e.append(b); if (don_mo === n.so) e.append(chi_tiet(n));
    return e;
  }));
}
function chi_tiet(n) {
  const e = the('div', '', 'ct'), cau = [`Cho ${n.khach}, ${so(n.can_nang_kg)} kg, ${n.drone} chở.`];
  if (n.ma_don_ben_ho) cau.push(`Đặt từ ứng dụng đối tác, mã ${n.ma_don_ben_ho}.`);
  if (n.phut_giao != null) cau.push(`Từ lúc đặt tới lúc hàng vào tủ: ${so(n.phut_giao)} phút.`);
  if (n.ly_do) cau.push(`Lý do: ${n.ly_do}.`);
  if (n.trang_thai === 'Chờ lấy') cau.push(`Phải lấy trước ${n.han_gio}${n.da_gia_han ? ', đã gia hạn một lần' : ''}.`);
  if (n.tan_nha) cau.push(`Có đặt giao tận nhà: ${n.dia_chi}.`);
  e.append(the('p', cau.join(' '), 'nho'));
  if (trong_tu(n)) for (const q of n.quyen) {                          // mỗi người một QR
    if ((q.vai_tro === 'nhan_vien') !== (n.trang_thai === 'Chờ thu hồi')) continue;   // quá giờ thì chỉ nhân viên lấy được
    const ph = the('div', '', 'phieu'), a = the('img'), c = the('div'), nut = the('button', 'Đưa vào máy quét');
    a.src = '/qr/' + q.id; a.alt = 'QR của ' + q.ho_ten; nut.onclick = () => { $('tu').value = n.diem_nhan; mo_ngan('tu'); quet(q.ma_qr); };
    c.append(the('b', q.ho_ten), the('div', `Mở ô ${n.so_o}, ${n.den}`, 'nho'), nut); ph.append(a, c); e.append(ph);
  }
  const nut = (chu, viec) => { const k = the('button', chu); k.onclick = async () => { const r = await goi('POST', `/don/${n.so}/${viec}`); if (r.loi) alert(r.loi); }; e.append(k); };
  const con_cuu = trong_tu(n) && n.han_gio;                            // đơn đã huỷ thì không có hạn lấy
  if (con_cuu && !n.da_gia_han) nut('Gia hạn thêm giờ lấy', 'gia-han');
  if (n.trang_thai === 'Shipper đang lấy hàng') nut('Shipper đã đưa hàng tới', 'toi-trung-tam');
  if (!n.tan_nha && (con_cuu || ['Shipper đang lấy hàng', 'Đang đi giao'].includes(n.trang_thai))) nut('Đặt thêm giao tận nhà', 'dat');
  if (n.trang_thai === 'Shipper đang giao') nut('Shipper báo đã giao xong', 'xong');
  return e;
}

// ---- Tủ hàng ----
function ve_tu() {
  for (const o of tt.o_tu) {                                           // các ngăn trên bản đồ
    const n = $(`ngan_${o.ma_diem}_${o.so_o}`), co = trong_tu(o);
    if (n) { n.setAttribute('fill', co ? (o.trang_thai === 'Chờ thu hồi' ? MAU.canh_bao : MAU.xanh) : '#DDE4E0'); n.setAttribute('stroke', o.so_don && !co ? MAU.bay : 'none'); n.setAttribute('stroke-width', 3); }
  }
  $('cac_o').replaceChildren(...tt.o_tu.filter(o => o.ma_diem === $('tu').value).map(o => {
    const mo = o_mo === o.ma_diem + o.so_o, co = o.trang_thai === 'Chờ lấy', qua = o.trang_thai === 'Chờ thu hồi', e = the('div', '', 'o_tu' + (mo ? ' mo_cua' : qua ? ' qua' : co ? ' co' : o.so_don ? ' giu' : ''));
    e.append(the('b', 'Ô ' + o.so_o, 'so'), mo ? 'Đã mở cửa' : o.hong ? 'Hỏng' : qua ? `Chờ thu hồi, đơn ${o.so_don}` : co ? `Có hàng, đơn ${o.so_don}` : o.so_don ? `Giữ chỗ cho đơn ${o.so_don}` : 'Trống');
    return e;
  }));
}
async function quet(ma) {                                              // đưa một mã vào máy quét của tủ đang chọn
  const k = await goi('POST', '/mo-tu', {tu: $('tu').value, ma});
  $('mo_kq').textContent = (k.mo ? '✓ ' : '✗ ') + (k.cau || k.loi); $('mo_kq').className = k.mo ? 'dat' : 'hong';
  if (k.mo) { o_mo = $('tu').value + k.so_o; ve_tu(); setTimeout(() => { o_mo = ''; ve_tu(); }, 5000); }
}
let luong = null;                                                      // camera: cứ 0,4 giây chụp một tấm, nhờ máy chủ đọc
function tat_cam() { if (luong) luong.getTracks().forEach(t => t.stop()); luong = null; $('hinh').hidden = true; $('cam_bat').textContent = 'Quét QR bằng camera'; }
async function bat_cam() {
  try { luong = await navigator.mediaDevices.getUserMedia({video: {width: 640, height: 480}}); }
  catch (e) { $('mo_kq').textContent = '✗ Không mở được camera. Hãy cho phép trình duyệt dùng camera'; $('mo_kq').className = 'hong'; return; }
  $('hinh').srcObject = luong; $('hinh').hidden = false; await $('hinh').play(); $('cam_bat').textContent = 'Tắt camera';
  const giay = document.createElement('canvas');
  while (luong) {
    giay.width = $('hinh').videoWidth; giay.height = $('hinh').videoHeight; giay.getContext('2d').drawImage($('hinh'), 0, 0);
    const anh = await (await fetch(giay.toDataURL('image/jpeg', .9))).blob(), k = await (await fetch('/doc-qr', {method: 'POST', body: anh})).json();
    if (k.ma && luong) { tat_cam(); quet(k.ma); }
    await new Promise(r => setTimeout(r, 400));
  }
}

// ---- Drone ----
function ve_doi() {                                                    // dải dưới bản đồ
  if (!$('doi').children.length) $('doi').append(...tt.drone.map(d => {
    const b = the('button', '', 'o_may'), dau = the('div', '', 'dau'), pin = the('div', '', 'pin');
    b.id = 'm_' + d.ma; dau.append(the('b', d.ten), the('span', '', 'so')); pin.append(the('i')); b.append(dau, pin, the('small'));
    b.onclick = () => { drone_mo = d.ma; mo_ngan('drone'); ve_doi(); };
    return b;
  }));
  for (const d of tt.drone) {
    const b = $('m_' + d.ma), i = b.querySelector('i');
    b.querySelector('.so').textContent = Math.round(d.pin) + '%'; i.style.width = d.pin + '%'; i.className = d.pin < 25 ? 'yeu' : '';
    b.querySelector('small').textContent = (d.mo_ta[0].toUpperCase() + d.mo_ta.slice(1)) + (d.ban && !d.viec && !d.hong && !d.mat_song ? ', đang bận' : '');
    b.classList.toggle('loi', loi_drone(d)); b.classList.toggle('chon', d.ma === drone_mo && !$('ngan_drone').hidden);
  }
}
const loi_drone = d => d.hong || d.mat_song || d.cho_doi;
let vet_drone = '';
function ve_ngan_drone() {
  const d = tt.drone.find(m => m.ma === drone_mo), g = $('ngan_drone'), dang_keo = g.querySelector('input[type=range]:active');
  const vet = JSON.stringify([d.ma, d.viec, d.hong, d.mat_song, d.ban, d.that, d.so_don]);
  if (vet !== vet_drone) {
    vet_drone = vet; g.replaceChildren();
    const dau = the('div', '', 'dau'), luu = () => goi('POST', '/drone', {ma: d.ma, pin: +pin.value, ban: ban.checked}).then(xet);
    dau.append(the('span', d.ten), the('span', '', 'so')); g.append(dau, the('p', '', 'nho'));
    g.append(the('p', d.that ? 'Nối qua cổng drone: vị trí và pin do máy tính trên drone gửi về.' : 'Drone ảo, máy chủ tự cho bay.', 'nho'));
    const pin = the('input'), l1 = the('label', 'Mức pin'), l2 = the('label', '', 'ngang'), ban = the('input');
    pin.type = 'range'; pin.id = 'd_pin'; l1.htmlFor = 'd_pin'; ban.type = 'checkbox'; ban.checked = d.ban;
    pin.oninput = () => { dau.lastChild.textContent = pin.value + '%'; }; pin.onchange = luu; ban.onchange = luu; l2.append(ban, 'Đang bận, không nhận đơn');
    if (!d.that && !d.viec && !d.hong) g.append(l1, pin, l2);
    if (!d.that && (d.viec || d.mat_song)) {
      const h = the('div', '', 'hai'), s = the('button', d.mat_song ? 'Có sóng lại' : 'Làm mất sóng'), p = the('button', 'Tụt 30% pin'), gay = loai => goi('POST', '/su-co', {ma: d.ma, loai});
      s.onclick = () => gay(d.mat_song ? 'co_song' : 'mat_song'); p.onclick = () => gay('tut_pin');
      h.append(s); if (d.viec) h.append(p); g.append(the('h3', 'Thử sự cố'), h);
    }
    if (d.that) g.append(the('p', 'Muốn thử mất sóng thì tắt chương trình trên drone.', 'nho'));
  }
  if (!dang_keo) { g.querySelector('.dau .so').textContent = Math.round(d.pin) + '%'; const p = $('d_pin'); if (p) p.value = d.pin; }
  g.querySelector('p').textContent = d.mo_ta[0].toUpperCase() + d.mo_ta.slice(1) + (d.so_don ? `. Nhận đơn ${d.so_don}` : '');
}
function ve_can_xu_ly() {
  const ds = tt.drone.filter(loi_drone).map(d => [`${d.ten}: ${d.mo_ta}`, () => { drone_mo = d.ma; mo_ngan('drone'); }])
    .concat(tt.don.filter(n => n.trang_thai === 'Chờ thu hồi').map(n => [`Đơn ${n.so}: ${n.ly_do}, cần người tới ${n.den} lấy hàng về`, () => { don_mo = n.so; $('tu').value = n.diem_nhan; mo_ngan('tu'); ve_tu(); ve_cac_don(); }]));
  const k = $('can_xu_ly'), vet = JSON.stringify(ds); k.hidden = !ds.length;
  if (!ds.length || k.dataset.vet === vet) return;
  k.dataset.vet = vet;
  k.replaceChildren(the('h3', 'Cần xử lý'), ...ds.map(([chu, lam]) => { const b = the('button', chu); b.onclick = lam; return b; }));
}

// ---- Ba ngăn bên phải ----
function mo_ngan(ten) {
  for (const t of ['don', 'tu', 'drone']) { $('ngan_' + t).hidden = t !== ten; $('t_' + t).setAttribute('aria-selected', t === ten); }
  $('du_kien').style.display = ten === 'don' ? '' : 'none';            // đường dự kiến chỉ hiện khi đang tạo đơn
  if (ten !== 'tu') tat_cam();
  if (tt.drone.length) { ve_doi(); ve_ngan_drone(); }
}

// ---- Cứ 0,3 giây hỏi máy chủ một lần ----
let vet_don = '', vet_o = '', vet_xet = '', cho_cu = null;
async function theo_doi() {
  try {
    tt = await goi('GET', '/trang-thai');
    document.body.classList.remove('mat_noi');
    ve_may_bay(); ve_shipper(); ve_doi(); ve_ngan_drone(); ve_can_xu_ly();
    const cho = tt.don.filter(n => n.trang_thai === 'Chờ lấy'), moi = cho_cu && cho.find(n => !cho_cu.includes(n.so));
    if (moi) { don_mo = moi.so; $('tu').value = moi.diem_nhan; vet_don = ''; }                // hàng vừa tới tủ thì mở sẵn đơn đó
    cho_cu = cho.map(n => n.so);
    $('n_bay').textContent = tt.drone.filter(d => d.viec && !d.cho_hang).length; $('n_tu').textContent = cho.length; $('n_trong').textContent = tt.o_tu.filter(o => !o.so_don && !o.hong).length;
    const v1 = JSON.stringify(tt.don); if (v1 !== vet_don) { vet_don = v1; ve_cac_don(); }
    const v2 = JSON.stringify(tt.o_tu); if (v2 !== vet_o) { vet_o = v2; ve_tu(); }
    // Drone rảnh thêm, bận đi, sạc lên hoặc tủ đổi thì xét lại đơn đang soạn
    const v3 = JSON.stringify([tt.drone.map(d => [d.ban, d.dang_o, d.hong, Math.floor(d.pin / 3)]), v2]); if (v3 !== vet_xet) { vet_xet = v3; xet(); }
  } catch (e) { $('can_xu_ly').hidden = false; $('can_xu_ly').dataset.vet = ''; $('can_xu_ly').replaceChildren(the('h3', 'Mất liên lạc với máy chủ'), the('p', 'Kiểm tra cửa sổ chạy may_chu.py còn mở không. Trang sẽ tự nối lại.')); }
  setTimeout(theo_doi, 300);
}

$('b_gui').onclick = () => chon_dat('nguoi_gui'); $('b_nhan').onclick = () => chon_dat('nguoi_nhan'); $('b_cam').onclick = () => chon_dat('cam');
$('bk').oninput = () => { $('bk_so').textContent = $('bk').value + ' m'; }; $('xoa').onclick = () => doi_cam('DELETE');
$('kg').oninput = () => { don.can_nang_kg = +$('kg').value; xet(); };
$('vd').onchange = () => { [, don.can_nang_kg, don.nguoi_gui, don.nguoi_nhan] = VI_DU[$('vd').value]; xet(); };
$('tu').onchange = () => { $('mo_kq').textContent = ''; ve_tu(); };
$('cam_bat').onclick = () => luong ? tat_cam() : bat_cam();
$('lai').onclick = async () => { $('mo_kq').textContent = ''; don_mo = null; await goi('POST', '/drone/dat-lai'); xet(); };
for (const t of ['don', 'tu', 'drone']) $('t_' + t).onclick = () => mo_ngan(t);
mo_ban_do().then(() => mo_ngan('don'));
