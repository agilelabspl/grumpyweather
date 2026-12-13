/* Analytics for grumpyweather.com: PostHog (EU), loaded only after the visitor clicks Accept.
   Everyone sees the banner. Events (all prefixed web.grumpyweather.):
     pageview         every page, { channel, referrer_host }
     tool_lookup      { method: city|geo }
     share            { method: native|whatsapp|x|facebook|email|link, state }
     card_download    { state, character }
     character        { character }
     another_line     { state }
     appstore_click   { page, place }
   Plus PostHog autocapture of clicks. Project: Whatever Weather (EU, id 275090). */
(function () {
  var KEY = 'phc_x9aujhwB7UGrY7GUKtDUT2NqDMefkAZk86peGeGWo5u2'; // capture-only project key, public by design
  var STORE = 'ww_consent';
  var choice = null;
  try { choice = localStorage.getItem(STORE); } catch (e) {}
  var loaded = false;

  function capture(name, props) {
    if (!loaded || !window.posthog || !window.posthog.capture) return;
    try { window.posthog.capture('web.grumpyweather.' + name, props || {}); } catch (e) {}
  }
  window.wwCapture = capture;

  function channelOf(refHost) {
    if (!refHost) return 'direct';
    if (refHost === 'grumpyweather.com') return 'internal';
    if (/(^|\.)google\./.test(refHost)) return 'google';
    if (/(^|\.)bing\.com$/.test(refHost)) return 'bing';
    if (/(^|\.)duckduckgo\.com$/.test(refHost)) return 'duckduckgo';
    if (refHost === 'chatgpt.com' || refHost === 'chat.openai.com') return 'chatgpt';
    if (/(^|\.)perplexity\.ai$/.test(refHost)) return 'perplexity';
    if (/(^|\.)(facebook|instagram|t|x|twitter|reddit|pinterest)\.(com|co)$/.test(refHost)) return 'social';
    return 'other';
  }

  function load() {
    if (loaded) return; loaded = true;
    !function(t,e){var o,n,p,r;e.__SV||(window.posthog=e,e._i=[],e.init=function(i,s,a){function g(t,e){var o=e.split(".");2==o.length&&(t=t[o[0]],e=o[1]),t[e]=function(){t.push([e].concat(Array.prototype.slice.call(arguments,0)))}}(p=t.createElement("script")).type="text/javascript",p.crossOrigin="anonymous",p.async=!0,p.src=s.api_host.replace(".i.posthog.com","-assets.i.posthog.com")+"/static/array.js",(r=t.getElementsByTagName("script")[0]).parentNode.insertBefore(p,r);var u=e;for(void 0!==a?u=e[a]=[]:a="posthog",u.people=u.people||[],u.toString=function(t){var e="posthog";return"posthog"!==a&&(e+="."+a),t||(e+=" (stub)"),e},u.people.toString=function(){return u.toString(1)+".people (stub)"},o="init capture register register_once register_for_session unregister unregister_for_session getFeatureFlag getFeatureFlagPayload isFeatureEnabled reloadFeatureFlags updateEarlyAccessFeatureEnrollment getEarlyAccessFeatures on onFeatureFlags onSessionId getSurveys getActiveMatchingSurveys renderSurvey canRenderSurvey getNextSurveyStep identify setPersonProperties group resetGroups setPersonPropertiesForFlags resetPersonPropertiesForFlags setGroupPropertiesForFlags resetGroupPropertiesForFlags reset get_distinct_id getGroups get_session_id get_session_replay_url alias set_config startSessionRecording stopSessionRecording sessionRecordingStarted captureException loadToolbar get_property getSessionProperty createPersonProfile opt_in_capturing opt_out_capturing has_opted_in_capturing has_opted_out_capturing clear_opt_in_out_capturing debug".split(" "),n=0;n<o.length;n++)g(u,o[n]);e._i.push([i,s,a])},e.__SV=1)}(document,window.posthog||[]);
    window.posthog.init(KEY, {
      api_host: 'https://eu.i.posthog.com',
      person_profiles: 'identified_only',
      capture_pageview: false,
      autocapture: true,
      disable_session_recording: true
    });
    window.posthog.register({ source: 'web.grumpyweather' });
    var refHost = '';
    try { if (document.referrer) refHost = new URL(document.referrer).hostname.replace(/^www\./, ''); } catch (e) {}
    capture('pageview', { channel: channelOf(refHost), referrer_host: refHost || null });
  }
  function save(v) { try { localStorage.setItem(STORE, v); } catch (e) {} }

  if (choice === 'granted') load();

  function banner() {
    if (document.querySelector('.consent')) return;
    var b = document.createElement('div');
    b.className = 'consent'; b.setAttribute('role', 'dialog'); b.setAttribute('aria-label', 'Cookie consent');
    b.innerHTML = '<p>We use analytics cookies (PostHog, EU servers) to see which pages people use. No ads, no selling data. OK?</p>' +
      '<div class="consent-btns"><button type="button" data-v="denied">Decline</button>' +
      '<button type="button" data-v="granted">Accept</button></div>';
    b.addEventListener('click', function (ev) {
      var v = ev.target.getAttribute && ev.target.getAttribute('data-v');
      if (!v) return;
      save(v);
      if (v === 'granted') load();
      else if (loaded && window.posthog && window.posthog.opt_out_capturing) window.posthog.opt_out_capturing();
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
