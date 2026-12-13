/* Whatever Weather web tool.
   Same logic as the iOS app: OpenWeather data, normalizeBaseCondition + temperature override
   (mobile/src/services/weather-normalizer.ts), phrase groups (mobile/src/domain/phrases.ts),
   character art map (mobile/src/constants/weather-assets.ts). Data comes from /assets/ww-data.js. */
(function () {
  var D = window.WW_DATA;
  if (!D) return;
  var CHARS = [
    { id: 'cat', name: 'Tommy' },
    { id: 'devil', name: 'Danny' },
    { id: 'dog', name: 'Rexxy' },
    { id: 'death', name: 'Grimmy' },
    { id: 'pictograms', name: 'Original' }
  ];
  var useF = /^en-(US|LR|MM)/i.test(navigator.language || '');

  // Events go to PostHog via consent.js (only after Accept). Names drop the old ww_ prefix.
  function track(name, params) {
    if (typeof window.wwCapture === 'function') window.wwCapture(name.replace(/^ww_/, ''), params || {});
  }
  window.wwTrack = track;

  function toast(text) {
    var t = document.querySelector('.toast');
    if (!t) { t = document.createElement('div'); t.className = 'toast'; document.body.appendChild(t); }
    t.textContent = text; t.classList.add('show');
    clearTimeout(t._h); t._h = setTimeout(function () { t.classList.remove('show'); }, 1600);
  }

  function copyLink(text) {
    var done = function () { toast('Link copied. Send it to someone who deserves it.'); };
    if (navigator.clipboard) navigator.clipboard.writeText(text).then(done, done); else done();
  }

  // ---- normalizer (port of weather-normalizer.ts) ----
  function base(id, icon) {
    var night = !!icon && icon.slice(-1) === 'n';
    if (id === 781) return 'tornado';
    if (id === 906) return 'hail';
    if ([202, 212, 221, 232].indexOf(id) > -1) return 'heavy_thunderstorm';
    if ([200, 201, 210, 211, 230, 231].indexOf(id) > -1) return 'thunderstorm';
    if (id === 511 || (id >= 611 && id <= 616)) return 'freezing_precipitation';
    if (id === 602 || id === 622) return 'heavy_snow';
    if (id === 601 || id === 621) return 'snow';
    if (id === 600 || id === 620) return 'light_snow';
    if ((id >= 502 && id <= 504) || id === 522 || id === 531) return 'heavy_rain';
    if (id === 501 || id === 521) return 'rain';
    if (id === 500 || id === 520) return 'light_rain';
    if ((id >= 300 && id <= 314) || id === 321) return 'drizzle';
    if (id === 711 || id === 762) return 'smoke_ash';
    if ([731, 751, 761].indexOf(id) > -1) return 'dust_sand';
    if ([701, 721, 741].indexOf(id) > -1) return 'mist_fog';
    if (id === 771) return 'strong_wind';
    if (id === 800) return night ? 'clear_night' : 'clear_day';
    if (id === 801) return night ? 'partly_cloudy_night' : 'partly_cloudy_day';
    if (id === 802) return 'scattered_clouds';
    if (id === 803 || id === 804) return 'overcast';
    return 'unknown';
  }
  var CALM = ['clear_day', 'clear_night', 'partly_cloudy_day', 'partly_cloudy_night', 'scattered_clouds', 'overcast'];
  function normalize(id, icon, tempC) {
    var s = base(id, icon);
    if (CALM.indexOf(s) > -1) {
      if (tempC <= -10) return 'extreme_cold';
      if (tempC <= 0) return 'cold';
      if (tempC >= 30) return 'extreme_heat';
    }
    return s;
  }
  function group(s) {
    if (s === 'clear_day' || s === 'clear_night') return s;
    if (['partly_cloudy_day', 'partly_cloudy_night', 'scattered_clouds', 'overcast'].indexOf(s) > -1) return 'clouds';
    if (['drizzle', 'light_rain', 'rain', 'heavy_rain'].indexOf(s) > -1) return 'rain';
    if (['thunderstorm', 'heavy_thunderstorm', 'hail', 'tornado'].indexOf(s) > -1) return 'storm';
    if (['freezing_precipitation', 'light_snow', 'snow', 'heavy_snow'].indexOf(s) > -1) return 'snow_ice';
    if (['mist_fog', 'smoke_ash', 'dust_sand'].indexOf(s) > -1) return 'low_visibility';
    if (s === 'strong_wind') return 'wind';
    if (s === 'extreme_heat') return 'heat';
    if (s === 'cold' || s === 'extreme_cold') return 'cold';
    return 'unknown';
  }
  function art(ch, s) {
    var f = ch === 'pictograms' ? D.pictos[s] : (D.assets[ch] || {})[s];
    return '/img/w/' + (f || 'cat_default') + '.webp';
  }
  function pick(list, not) {
    if (!list || !list.length) return '';
    var p, n = 0;
    do { p = list[Math.floor(Math.random() * list.length)]; n++; } while (p === not && n < 8);
    return p;
  }
  function fmtTemp(c) { return Math.round(useF ? c * 9 / 5 + 32 : c) + '°'; }

  // ---- weather (via our proxy; the OpenWeather key never reaches the browser) ----
  function fetchWeather(params) {
    return fetch(D.api + '?' + params).then(function (r) {
      if (r.status === 404) throw new Error('notfound');
      if (!r.ok) throw new Error('network');
      return r.json();
    }).then(function (res) {
      var w = res.now, out = { place: res.place, city: res.city, tempC: w.temp, state: normalize(w.id, w.icon, w.temp), days: [] };
      var tz = res.timezone || 0, byDay = {}, order = [];
      var today = new Date((Date.now() / 1000 + tz) * 1000).toISOString().slice(0, 10);
      (res.list || []).forEach(function (e) {
        var local = new Date((e.dt + tz) * 1000), key = local.toISOString().slice(0, 10);
        if (key === today) return;
        if (!byDay[key]) { byDay[key] = { hi: -99, lo: 99, best: null, d: local }; order.push(key); }
        var b = byDay[key];
        b.hi = Math.max(b.hi, e.max); b.lo = Math.min(b.lo, e.min);
        var h = local.getUTCHours();
        if (!b.best || Math.abs(h - 13) < Math.abs(b.bestH - 13)) { b.best = e; b.bestH = h; }
      });
      out.days = order.slice(0, 3).map(function (k) {
        var b = byDay[k];
        return {
          label: b.d.toLocaleDateString('en-US', { weekday: 'short', timeZone: 'UTC' }),
          hi: b.hi, lo: b.lo, state: normalize(b.best.id, b.best.icon.replace('n', 'd'), b.best.temp)
        };
      });
      return out;
    });
  }

  // ---- card image ----
  function wrap(ctx, text, maxW) {
    var words = text.split(' '), lines = [], line = '';
    words.forEach(function (w) {
      var t = line ? line + ' ' + w : w;
      if (ctx.measureText(t).width > maxW && line) { lines.push(line); line = w; } else line = t;
    });
    if (line) lines.push(line);
    return lines;
  }
  function makeCard(st) {
    var W = 1080, H = 1350, c = document.createElement('canvas');
    c.width = W; c.height = H;
    var ctx = c.getContext('2d');
    var g = ctx.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, '#1a1a2e'); g.addColorStop(0.5, '#16213e'); g.addColorStop(1, '#0f3460');
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    var img = new Image();
    return new Promise(function (resolve) {
      img.onload = img.onerror = function () {
        if (img.naturalWidth) {
          var iw = 620, ih = iw * img.naturalHeight / img.naturalWidth;
          ctx.drawImage(img, (W - iw) / 2, 150, iw, ih);
        }
        ctx.fillStyle = '#fff'; ctx.textAlign = 'center';
        ctx.font = '600 40px Inter, sans-serif';
        if (st.place) ctx.fillText(st.place + (st.tempC == null ? (st.days.length ? '  \u00b7  tomorrow' : '') : '  ' + fmtTemp(st.tempC)), W / 2, 100);
        ctx.font = '92px "Bebas Neue", Impact, sans-serif';
        var lines = wrap(ctx, st.phrase.toUpperCase(), W - 140), y = 860;
        lines.slice(0, 4).forEach(function (l) { ctx.fillText(l, W / 2, y); y += 96; });
        ctx.fillStyle = '#ffd166'; ctx.font = '700 34px Inter, sans-serif';
        ctx.fillText('grumpyweather.com', W / 2, H - 70);
        c.toBlob(resolve, 'image/png');
      };
      img.src = st.img;
    });
  }
  function cardKey(st) { return [st.char, st.state, st.phrase, st.place, st.tempC].join('|'); }
  function download(blob) {
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = 'whatever-weather.png';
    document.body.appendChild(a); a.click(); a.remove();
    toast('Saved. Share it with someone who deserves it.');
  }
  var mobile = /iPhone|iPad|iPod|Android/i.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);

  // ---- tool widget ----
  function Tool(el) {
    var self = this;
    this.el = el;
    this.st = {
      char: el.getAttribute('data-char') || 'cat',
      state: el.getAttribute('data-state') || 'rain',
      place: '', tempC: null, days: [], phrase: el.querySelector('.tool-phrase').textContent.trim()
    };
    this.q = function (s) { return el.querySelector(s); };
    var chars = this.q('.tool-chars');
    CHARS.forEach(function (c) {
      var b = document.createElement('button');
      b.type = 'button'; b.textContent = c.name; b.setAttribute('data-c', c.id);
      b.onclick = function () { self.st.char = c.id; self.render(false); track('ww_character', { character: c.id }); };
      chars.appendChild(b);
    });
    this.q('[data-act="again"]').onclick = function () { self.render(true); track('ww_another_line', { state: self.st.state }); };
    this.q('[data-act="share"]').onclick = function () { self.share(); };
    Array.prototype.forEach.call(el.querySelectorAll('.share-menu [data-net]'), function (a) {
      a.addEventListener('click', function () {
        var net = a.getAttribute('data-net');
        track('ww_share', { method: net, state: self.st.state });
        if (net === 'link') { copyLink(self.shareUrl()); self.q('.share-menu').hidden = true; }
      });
    });
    this.q('[data-act="card"]').onclick = function () { self.saveCard(); };
    var form = this.q('.tool-form');
    if (form) {
      form.onsubmit = function (e) { e.preventDefault(); var v = form.city.value.trim(); if (v) self.lookup(v); };
      var geo = this.q('[data-act="geo"]');
      if (geo) geo.onclick = function () { self.locate(); };
    }
    this.q('.tool-temp').onclick = function () { useF = !useF; self.render(false); };
    this.q('.tool-days').onclick = function () { useF = !useF; self.render(false); };
    this.render(false);
    var city = new URLSearchParams(location.search).get('city');
    if (city && form) { form.city.value = city; this.lookup(city); }
    else if (el.getAttribute('data-mode') === 'forecast') {
      // no city yet: sample three day view with real weekday names, no place, no temperatures
      Array.prototype.forEach.call(el.querySelectorAll('.tool-day'), function (d, i) {
        var t = new Date(Date.now() + (i + 1) * 86400000);
        d.firstChild.textContent = t.toLocaleDateString('en-US', { weekday: 'short' });
      });
    }
  }
  Tool.prototype.msg = function (t) { this.q('.tool-msg').textContent = t || ''; };
  Tool.prototype.shareUrl = function () {
    var u = 'https://grumpyweather.com/sarcastic-weather-forecast/';
    if (this.st.city) u += '?city=' + encodeURIComponent(this.st.city);
    return u;
  };
  Tool.prototype.shareText = function () {
    var where = this.st.place ? 'The weather in ' + this.st.place + ' says: ' : 'The weather says: ';
    return where + '“' + this.st.phrase + '”';
  };
  // Pre-render the card so Share and Save run inside the tap (Safari drops share() after async work).
  Tool.prototype.prep = function () {
    var self = this, key = cardKey(this.st);
    if (this.cardKey === key && this.cardFile) return;
    this.cardKey = key; this.cardFile = null;
    clearTimeout(this._prep);
    this._prep = setTimeout(function () {
      var ready = document.fonts && document.fonts.load ? document.fonts.load('92px "Bebas Neue"') : Promise.resolve();
      ready.catch(function () {}).then(function () { return makeCard(self.st); }).then(function (blob) {
        if (blob && self.cardKey === key) self.cardFile = new File([blob], 'whatever-weather.png', { type: 'image/png' });
      });
    }, 150);
  };
  Tool.prototype.menu = function () {
    var url = this.shareUrl(), text = this.shareText(), menu = this.q('.share-menu'), enc = encodeURIComponent;
    var links = {
      whatsapp: 'https://wa.me/?text=' + enc(text + ' ' + url),
      x: 'https://twitter.com/intent/tweet?text=' + enc(text) + '&url=' + enc(url),
      facebook: 'https://www.facebook.com/sharer/sharer.php?u=' + enc(url),
      email: 'mailto:?subject=' + enc('Your weather has an attitude') + '&body=' + enc(text + '\n\n' + url)
    };
    Array.prototype.forEach.call(menu.querySelectorAll('a[data-net]'), function (a) { a.href = links[a.getAttribute('data-net')]; });
    menu.hidden = false;
  };
  Tool.prototype.share = function () {
    var self = this, url = this.shareUrl(), text = this.shareText();
    if (mobile && navigator.share) {
      var data = { title: 'Whatever Weather', text: text, url: url };
      var f = this.cardKey === cardKey(this.st) ? this.cardFile : null;
      if (f && navigator.canShare && navigator.canShare({ files: [f] })) data = { files: [f], text: text + ' ' + url };
      track('ww_share', { method: 'native', state: this.st.state });
      navigator.share(data).catch(function (err) { if (!err || err.name !== 'AbortError') self.menu(); });
      return;
    }
    var m = this.q('.share-menu');
    if (m.hidden) this.menu(); else m.hidden = true;
  };
  Tool.prototype.saveCard = function () {
    var self = this, st = this.st;
    track('ww_card_download', { state: st.state, character: st.char });
    var f = this.cardKey === cardKey(st) ? this.cardFile : null;
    if (f) {
      if (mobile && navigator.canShare && navigator.canShare({ files: [f] })) {
        navigator.share({ files: [f] }).catch(function (err) { if (!err || err.name !== 'AbortError') download(f); });
      } else download(f);
      return;
    }
    makeCard(st).then(function (blob) { if (blob) download(blob); });
  };
  Tool.prototype.render = function (newPhrase) {
    var st = this.st, q = this.q;
    if (newPhrase) st.phrase = pick(D.phrases[group(st.state)], st.phrase);
    st.img = art(st.char, st.state);
    q('.tool-art').src = st.img;
    q('.tool-phrase').textContent = st.phrase;
    q('.tool-place').textContent = st.place || this.el.getAttribute('data-label') || '';
    q('.tool-temp').textContent = st.tempC == null ? '' : fmtTemp(st.tempC);
    this.prep();
    var sm = q('.share-menu'); if (sm) sm.hidden = true;
    var days = q('.tool-days');
    var keepSkeleton = !st.days.length && this.el.getAttribute('data-mode') === 'forecast' && !this.failed;
    if (!keepSkeleton) days.innerHTML = st.days.map(function (d) {
      return '<div class="tool-day" title="Tap to switch C/F"><div>' + d.label + '</div><img alt="" src="' + art(st.char, d.state) + '"><div>' +
        fmtTemp(d.hi) + ' / ' + fmtTemp(d.lo) + '</div></div>';
    }).join('');
    Array.prototype.forEach.call(q('.tool-chars').children, function (b) {
      b.setAttribute('aria-pressed', b.getAttribute('data-c') === st.char ? 'true' : 'false');
    });
  };
  Tool.prototype.show = function (w) {
    this.st.place = w.place; this.st.city = w.city;
    if (this.el.getAttribute('data-mode') === 'forecast' && w.days.length) {
      // Forecast page: only the three day view, the line is about tomorrow
      this.st.days = w.days; this.st.state = w.days[0].state; this.st.tempC = null;
      this.el.classList.add('is-forecast', 'has-data'); this.failed = false;
    } else {
      this.st.tempC = w.tempC; this.st.state = w.state; this.st.days = [];
    }
    this.render(true); this.msg('');
  };
  Tool.prototype.fail = function (kind) {
    this.failed = true; this.el.classList.remove('is-forecast');
    var errs = D.errors[kind] || D.errors.unexpected;
    this.st.phrase = pick(errs); this.st.state = 'unknown'; this.st.days = []; this.st.tempC = null; this.st.place = '';
    this.render(false);
    this.msg(kind === 'location' ? 'Location blocked. Type a city instead.' : kind === 'notfound' ? 'City not found. Try another spelling.' : 'Weather service did not answer. Try again in a minute.');
  };
  Tool.prototype.lookup = function (city) {
    var self = this;
    this.msg('Asking the sky…');
    track('ww_tool_lookup', { method: 'city' });
    fetchWeather('city=' + encodeURIComponent(city))
      .then(function (w) { self.show(w); })
      .catch(function (e) { self.fail(e.message === 'notfound' ? 'notfound' : 'network'); });
  };
  Tool.prototype.auto = function () {
    var self = this;
    this.msg('Checking the sky near you\u2026');
    fetchWeather('auto=1').then(function (w) { self.show(w); }).catch(function () { self.fail('network'); });
  };
  Tool.prototype.locate = function () {
    var self = this;
    if (!navigator.geolocation) return this.fail('location');
    this.msg('Finding you. Unfortunately.');
    track('ww_tool_lookup', { method: 'geo' });
    navigator.geolocation.getCurrentPosition(function (pos) {
      fetchWeather('lat=' + pos.coords.latitude.toFixed(3) + '&lon=' + pos.coords.longitude.toFixed(3))
        .then(function (w) { self.show(w); })
        .catch(function () { self.fail('network'); });
    }, function () { self.fail('location'); }, { timeout: 10000, maximumAge: 600000 });
  };

  document.querySelectorAll('.tool').forEach(function (el) { new Tool(el); });

  // app store clicks
  document.querySelectorAll('a[href*="apps.apple.com"]').forEach(function (a) {
    a.addEventListener('click', function () { track('ww_appstore_click', { page: location.pathname, place: a.getAttribute('data-place') || '' }); });
  });
})();
