(function () {
  "use strict";
  // Controls that only work with JavaScript stay hidden without it (progressive enhancement).
  document.querySelectorAll("[data-js-only]").forEach(function (el) { el.hidden = false; });
  // Artwork filters (Available Works page): one pressed button per group (type, purchase)
  var buttons = document.querySelectorAll("[data-filter]");
  buttons.forEach(function (b) {
    b.addEventListener("click", function () {
      buttons.forEach(function (x) { if (x.dataset.group === b.dataset.group) x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      apply();
    });
  });
  // Search (artist, title, medium) and sort, combined with the filter buttons
  var q = document.getElementById("works-q"), sort = document.getElementById("works-sort"), grid = document.getElementById("works");
  function active(group) {
    var b = document.querySelector('[data-filter][data-group="' + group + '"][aria-pressed="true"]');
    return b ? b.dataset.filter : "";
  }
  function apply() {
    var f = active("type"), buy = active("buy"), shown = 0;
    var terms = q ? q.value.toLowerCase().split(/\s+/).filter(Boolean) : [];
    document.querySelectorAll("#works .card").forEach(function (c) {
      var hay = c.dataset.search || "";
      c.hidden = (!!f && (f === "woodblock" ? c.dataset.collection !== f : c.dataset.type !== f)) ||
        (buy === "ebay" && c.dataset.ebay !== "1") || (buy === "inquire" && c.dataset.ebay === "1") ||
        !terms.every(function (t) { return hay.indexOf(t) !== -1; });
      if (!c.hidden) shown++;
    });
    var empty = document.getElementById("works-empty");
    if (empty) empty.hidden = shown > 0;
    var count = document.getElementById("works-count");
    if (count) count.textContent = shown + (shown === 1 ? " work" : " works");
  }
  function order() {
    if (!grid || !sort) return;
    var cards = Array.prototype.slice.call(grid.querySelectorAll(".card")), k = sort.value;
    cards.sort(function (a, b) {
      if (k === "artist") return (a.dataset.artist || "").localeCompare(b.dataset.artist || "");
      if (k === "price-asc" || k === "price-desc") {
        var pa = parseFloat(a.dataset.price), pb = parseFloat(b.dataset.price);
        if (isNaN(pa)) pa = Infinity; if (isNaN(pb)) pb = Infinity;   // "price on request" sorts last either way
        if (pa === pb) return (+a.dataset.order) - (+b.dataset.order);
        if (pa === Infinity || pb === Infinity) return pa === Infinity ? 1 : -1;
        return k === "price-asc" ? pa - pb : pb - pa;
      }
      return (+a.dataset.order) - (+b.dataset.order);
    });
    cards.forEach(function (c) { grid.appendChild(c); });
  }
  if (q) q.addEventListener("input", apply);
  if (sort) sort.addEventListener("change", order);

  // Artwork page (small screens): thumbnails scroll the photo strip without jumping the page;
  // the sticky purchase bar steps aside while the main purchase buttons are on screen.
  document.querySelectorAll(".thumbs a").forEach(function (a) {
    a.addEventListener("click", function (ev) {
      var target = document.getElementById(a.getAttribute("href").slice(1));
      if (!target || !target.parentNode.scrollTo) return;
      ev.preventDefault();
      target.parentNode.scrollTo({ left: target.offsetLeft, behavior: "smooth" });   // .gallery is position:relative
    });
  });
  var bar = document.querySelector(".buybar"), acts = document.querySelector(".art .actions");
  if (bar && acts && window.IntersectionObserver) {
    new IntersectionObserver(function (es) { bar.classList.toggle("is-off", es[0].isIntersecting); }).observe(acts);
  }

  // Inquiry form: Formspree JSON contract. Success only when the reply is 2xx JSON
  // with a string "next" and no errors (as in Formspree's official client).
  var form = document.getElementById("inquiry-form");
  if (!form) return;
  var status = document.getElementById("form-status");
  var submit = form.querySelector("button[type=submit]");
  var endpoint = form.getAttribute("data-endpoint");
  var email = form.getAttribute("data-email");
  var started = Date.now();
  var EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

  var params = new URLSearchParams(window.location.search);
  var art = params.get("artwork");
  if (art && /^NFA-\d{4}(-[AB])?$/.test(art)) {
    var sel = form.elements.artwork;
    for (var i = 0; i < sel.options.length; i++) if (sel.options[i].value === art) sel.selectedIndex = i;
  }
  var TYPES = {purchase: 0, question: 1, photos: 2, viewing: 3};
  var t = params.get("type");
  if (t && Object.prototype.hasOwnProperty.call(TYPES, t) && form.elements.inquiry_type) form.elements.inquiry_type.selectedIndex = TYPES[t];

  function setStatus(kind, text, withMail) {
    status.className = "form-status" + (kind ? " " + kind : "");
    status.textContent = text;
    if (withMail && email) {
      var a = document.createElement("a");
      a.href = "mailto:" + email + "?subject=" + encodeURIComponent("Inquiry: " + (form.elements.artwork.value || "Nocturnal Fine Art"));
      a.textContent = " Email " + email + " instead.";
      status.appendChild(a);
    }
  }
  function fieldError(el, msg) {
    var err = document.getElementById(el.id + "-err");
    if (msg) { el.setAttribute("aria-invalid", "true"); if (err) { err.textContent = msg; err.hidden = false; } }
    else { el.removeAttribute("aria-invalid"); if (err) { err.textContent = ""; err.hidden = true; } }
  }
  function validate() {
    var checks = [
      [form.elements.name, function (v) { return v.trim().length >= 2 ? "" : "Enter your name."; }],
      [form.elements.email, function (v) { return EMAIL_RE.test(v.trim()) ? "" : "Enter a valid email address."; }],
      [form.elements.message, function (v) { return v.trim().length >= 5 ? "" : "Tell us briefly what you would like to know."; }],
      [form.elements.consent, function () { return form.elements.consent.checked ? "" : "Please confirm we may use these details to reply."; }]
    ];
    var first = null;
    checks.forEach(function (c) { var m = c[1](c[0].value || ""); fieldError(c[0], m); if (m && !first) first = c[0]; });
    return first;
  }
  form.addEventListener("submit", function (ev) {
    ev.preventDefault();
    var bad = validate();
    if (bad) { setStatus("err", "Please correct the highlighted fields."); bad.focus(); return; }
    var data = new FormData(form);
    if (data.get("_gotcha")) { form.reset(); setStatus("ok", "Thank you. Your inquiry has been sent."); return; }
    if (Date.now() - started < 3000) { started = 0; setStatus("err", "That was very fast. Please review and press Send inquiry again."); return; }
    if (!endpoint) { setStatus("err", "The inquiry form is not available yet.", true); return; }
    data.set("_subject", "NFA inquiry: " + (data.get("artwork") || "general") + " - " + data.get("inquiry_type"));
    var ctrl = window.AbortController ? new AbortController() : null;
    var timer = ctrl ? setTimeout(function () { ctrl.abort(); }, 15000) : null;
    submit.disabled = true; form.setAttribute("aria-busy", "true"); setStatus("", "Sending...");
    fetch(endpoint, { method: "POST", body: data, headers: { Accept: "application/json" }, signal: ctrl ? ctrl.signal : undefined })
      .then(function (res) {
        return res.json().catch(function () { return null; }).then(function (body) {
          var obj = body !== null && typeof body === "object";
          var errs = obj && (Array.isArray(body.errors) || typeof body.error === "string");
          if (res.ok && obj && !errs && typeof body.next === "string") return;
          var e = new Error("rejected"); e.status = res.status; e.errors = obj && Array.isArray(body.errors) ? body.errors : []; throw e;
        });
      })
      .then(function () { form.reset(); setStatus("ok", "Thank you. Your inquiry has been received, and we will reply by email."); status.focus(); })
      .catch(function (e) {
        var msg = "Your inquiry could not be sent.", hit = null;
        (e.errors || []).forEach(function (x) { var el = x && x.field && form.elements[x.field]; if (el && el.id) { fieldError(el, "Please check this field."); hit = hit || el; } });
        if (e.status === 429) msg = "Too many inquiries were sent recently. Please wait a few minutes and try again.";
        else if (hit) msg = "Please correct the highlighted fields and try again.";
        else if (e.name === "AbortError") msg = "The request timed out. Please try again.";
        setStatus("err", msg, true); if (hit) hit.focus();
      })
      .then(function () { if (timer) clearTimeout(timer); submit.disabled = false; form.removeAttribute("aria-busy"); });
  });
})();
