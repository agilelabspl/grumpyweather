/* Cookie consent for GA4.
   Europe (by browser time zone): GA4 does not load until the visitor clicks Accept.
   Everyone else: GA4 loads. Google Consent Mode also denies analytics storage by default for
   EEA, UK and CH by IP, as a backup when the time zone does not match. */
(function () {
  var GA = 'G-9MNL4FW7WY', KEY = 'ww_consent';
  var EEA = ['AT', 'BE', 'BG', 'HR', 'CY', 'CZ', 'DK', 'EE', 'FI', 'FR', 'DE', 'GR', 'HU', 'IE', 'IT', 'LV', 'LT', 'LU',
    'MT', 'NL', 'PL', 'PT', 'RO', 'SK', 'SI', 'ES', 'SE', 'IS', 'LI', 'NO', 'GB', 'CH'];
  window.dataLayer = window.dataLayer || [];
  window.gtag = function () { dataLayer.push(arguments); };
  var deny = { ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied' };
  gtag('consent', 'default', Object.assign({ analytics_storage: 'denied', region: EEA }, deny));
  gtag('consent', 'default', Object.assign({ analytics_storage: 'granted' }, deny));

  var tz = '';
  try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) {}
  var europe = /^Europe\//.test(tz) || /^Atlantic\/(Canary|Madeira|Azores|Reykjavik|Faroe)$/.test(tz);
  var choice = null;
  try { choice = localStorage.getItem(KEY); } catch (e) {}
  var loaded = false;

  function load() {
    if (loaded) return; loaded = true;
    var s = document.createElement('script');
    s.async = true; s.src = 'https://www.googletagmanager.com/gtag/js?id=' + GA;
    document.head.appendChild(s);
    gtag('js', new Date()); gtag('config', GA);
  }
  function save(v) { try { localStorage.setItem(KEY, v); } catch (e) {} }

  if (choice === 'granted') gtag('consent', 'update', { analytics_storage: 'granted' });
  if (!europe || choice === 'granted') load();

  function banner() {
    if (document.querySelector('.consent')) return;
    var b = document.createElement('div');
    b.className = 'consent'; b.setAttribute('role', 'dialog'); b.setAttribute('aria-label', 'Cookie consent');
    b.innerHTML = '<p>We use Google Analytics cookies to see which pages people use. No ads, no selling data. OK?</p>' +
      '<div class="consent-btns"><button type="button" data-v="denied">Decline</button>' +
      '<button type="button" data-v="granted">Accept</button></div>';
    b.addEventListener('click', function (ev) {
      var v = ev.target.getAttribute && ev.target.getAttribute('data-v');
      if (!v) return;
      save(v);
      gtag('consent', 'update', { analytics_storage: v });
      if (v === 'granted') load();
      b.remove();
    });
    document.body.appendChild(b);
  }
  window.wwConsent = banner;
  document.addEventListener('DOMContentLoaded', function () {
    if (europe && !choice) banner();
    var link = document.querySelector('[data-consent-open]');
    if (link) link.addEventListener('click', function (e) { e.preventDefault(); banner(); });
  });
})();
