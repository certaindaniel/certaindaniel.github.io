// 產品頁上的互動試玩：首頁 → 選照片 → 修改頁 → 製作 → 成品。名稱照抄 App 的字串；畫面改了這裡要跟著改。
(() => {
  const root = document.getElementById('tp-demo');
  if (!root) return;
  const T = {
    en: { try: 'Try it here', home: 'Pick a style', trip: 'My Travel Story', back: 'Back', pick: 'Choose trip photos', add: 'Add 5 photos', music: 'Music', length: 'Length', by: 'Transport', make: 'Make Video', wait: 'Making your video', done: 'Your video', again: 'Try another style', ad: 'Ad',
      styles: ['Photo Journey', 'Dark Tech', 'Retro Polaroid', 'Minimal Glass'],
      songs: ['Sunny Day Trip', 'Fog Discovery', 'Island Getaway', 'Mountain Vista', 'Choose your own music', 'No music'], lens: ['15 s', '30 s', '60 s', '3 min', '5 min'], bys: ['Car', 'Walk', 'Plane', 'Train', 'Boat'] },
    'zh-hant': { try: '在這裡試玩', home: '挑一款', trip: '我的旅行故事', back: '返回', pick: '選旅行的照片', add: '加入 5 張', music: '音樂', length: '長度', by: '交通工具', make: '製作影片', wait: '正在做影片', done: '做好了', again: '換一款試試', ad: '看廣告',
      styles: ['照片旅程', '暗黑科技', '懷舊拍立得', '極簡玻璃'],
      songs: ['輕快踏青', '迷霧探索', '海島度假', '高山遼闊', '選自己的音樂', '無配樂'], lens: ['15 秒', '30 秒', '60 秒', '3 分鐘', '5 分鐘'], bys: ['汽車', '步行', '飛機', '火車', '船'] },
    'zh-hans': { try: '在这里试玩', home: '挑一款', trip: '我的旅行故事', back: '返回', pick: '选旅行的照片', add: '添加 5 张', music: '音乐', length: '长度', by: '交通工具', make: '制作视频', wait: '正在制作视频', done: '做好了', again: '换一款试试', ad: '看广告',
      styles: ['照片旅程', '暗黑科技', '怀旧拍立得', '极简玻璃'],
      songs: ['轻快踏青', '迷雾探索', '海岛度假', '高山辽阔', '选自己的音乐', '无配乐'], lens: ['15 秒', '30 秒', '60 秒', '3 分钟', '5 分钟'], bys: ['汽车', '步行', '飞机', '火车', '船'] },
  };
  const t = T[document.documentElement.lang] || T.en, dir = '/assets/trailpop/demo/';
  const photos = ['tokyo_station', 'tokyo_tower', 'tsukiji', 'sensoji', 'imperial_palace'].map(p => `<img src="${dir}${p}.webp" alt="" width="240" height="240">`);
  // 免費版要看廣告或只有 PRO 能用的選項，和 App 一致。
  const lists = { music: [t.songs, i => i === 4 ? t.ad : ''], length: [t.lens, i => i > 2 ? 'PRO' : i === 2 ? t.ad : ''], by: [t.bys, i => i > 2 ? t.ad : ''] };
  let s, timer;
  const reset = () => { clearTimeout(timer); s = { view: 'home', sheet: '', style: 0, music: 0, length: 1, by: 0 }; };
  const styleImg = i => `<img src="${dir}style-${i}.webp" alt="" width="400" height="605">`;
  const styles = on => t.styles.map((n, i) => `<button type="button" data-a="style:${i}"${on ? ` aria-pressed="${s.style === i}"` : ''}>${styleImg(i)}<b>${n}</b>${i ? `<small>${t.ad}</small>` : ''}</button>`).join('');
  const bar = n => `<div class="tpd-bar sm"><button type="button" class="tpd-back" data-a="home" aria-label="${t.back}">‹</button>${n}</div>`;
  const views = {
    home: () => `<div class="tpd-bar">${t.home}</div><div class="tpd-body tpd-home">${styles()}</div>`,
    edit: () => bar(t.trip) + `<div class="tpd-body"><div class="tpd-strip">${photos.join('')}</div><div class="tpd-sty">${styles(true)}</div>`
      + Object.keys(lists).map(k => `<button type="button" class="tpd-row" data-a="open:${k}"><span>${t[k]}</span><span>${lists[k][0][s[k]]} ›</span></button>`).join('')
      + `</div><button type="button" class="tpd-go" data-a="make">${t.make}</button>`,
    wait: () => `<div class="tpd-wait" role="status">${t.wait}<progress></progress></div>`,
    done: () => bar(t.done) + (s.style ? `<img class="tpd-out" src="${dir}style-${s.style}.webp" alt="${t.styles[s.style]}">`
      : `<video class="tpd-out" src="${dir}result.mp4" poster="${dir}poster.webp" controls autoplay muted playsinline></video>`)
      + `<button type="button" class="tpd-go" data-a="home">${t.again}</button>`,
  };
  const sheet = () => !s.sheet ? '' : `<div class="tpd-dim" data-a="open:"></div><div class="tpd-sheet" role="dialog" aria-label="${t[s.sheet]}"><strong>${t[s.sheet]}</strong>`
    + (s.sheet === 'pick' ? `<div class="tpd-pick">${photos.map(p => `<span>${p}</span>`).join('')}</div><button type="button" class="tpd-go" data-a="added">${t.add}</button>`
      : lists[s.sheet][0].map((n, i) => `<button type="button" class="tpd-row${s[s.sheet] === i ? ' on' : ''}" data-a="set:${i}"><span>${n}</span><span>${lists[s.sheet][1](i)}</span></button>`).join('')) + '</div>';
  root.innerHTML = `<h2>${t.try}</h2><div class="tpd-ph"></div>`;
  const phone = root.lastChild;
  const draw = focus => {
    phone.innerHTML = views[s.view]() + sheet();
    if (focus) (phone.querySelector('.tpd-sheet button') || phone.querySelector(`[data-a="${focus}"]`) || phone.querySelector('button'))?.focus({ preventScroll: true });
  };
  phone.addEventListener('click', ev => {
    const b = ev.target.closest('[data-a]');
    if (!b) return;
    const [a, v] = b.dataset.a.split(':');
    let focus = b.dataset.a;
    if (a === 'home') reset();
    else if (a === 'style') { s.style = +v; if (s.view === 'home') s.sheet = 'pick'; }
    else if (a === 'added') { s.view = 'edit'; s.sheet = ''; }
    else if (a === 'open') s.sheet = v;
    else if (a === 'set') { focus = `open:${s.sheet}`; s[s.sheet] = +v; s.sheet = ''; }
    else if (a === 'make') { s.view = 'wait'; timer = setTimeout(() => { s.view = 'done'; draw(); }, 1600); }
    draw(focus);
  });
  phone.addEventListener('keydown', ev => { if (ev.key === 'Escape' && s.sheet) { s.sheet = ''; draw('open:'); } });
  reset(); draw();
})();
