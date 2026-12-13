/* Cookie consent for GA4: everyone sees the banner, GA4 loads only after Accept. */
(function () {
  var GA = 'G-9MNL4FW7WY', KEY = 'ww_consent';
  window.dataLayer = window.dataLayer || [];
  window.gtag = function () { dataLayer.push(arguments); };
  gtag('consent', 'default', { analytics_storage: 'denied', ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied' });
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
  if (choice === 'granted') load();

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
    if (!choice) banner();
    var link = document.querySelector('[data-consent-open]');
    if (link) link.addEventListener('click', function (e) { e.preventDefault(); banner(); });
  });
})();
