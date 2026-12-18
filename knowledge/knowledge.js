/* Engineering Knowledge Center — click-to-play YouTube and hub search/filter.
   No dependencies. Works without JS: video links open YouTube, the hub shows the first page. */
(function () {
  "use strict";

  // ---- YouTube facade: load the player only when the visitor presses play (privacy-enhanced mode)
  document.querySelectorAll(".yt[data-id]").forEach(function (box) {
    var link = box.querySelector(".yt-link");
    if (!link) return;
    link.addEventListener("click", function (e) {
      e.preventDefault();
      var f = document.createElement("iframe");
      f.src = "https://www.youtube-nocookie.com/embed/" + encodeURIComponent(box.dataset.id) +
        "?autoplay=1&rel=0&modestbranding=1&playsinline=1";
      f.title = box.dataset.title || "YouTube video";
      f.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share";
      f.allowFullscreen = true;
      f.referrerPolicy = "strict-origin-when-cross-origin";
      box.replaceChildren(f);
      f.focus();
    });
  });

  // ---- Hub: search, category filter, load more
  var list = document.getElementById("list");
  if (!list) return;
  var pageSize = parseInt(list.dataset.pageSize, 10) || 12;
  var more = document.getElementById("more");
  var info = document.getElementById("result-info");
  var input = document.getElementById("q");
  var form = document.querySelector("form.search");
  var chips = Array.prototype.slice.call(document.querySelectorAll(".catchip"));
  var heading = document.getElementById("latest-h");
  var data = null, shown = pageSize, state = { q: "", cat: "all" };

  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function norm(s) { return String(s || "").toLowerCase().normalize("NFC"); }
  function cardHTML(r) {
    return '<a class="pc" href="' + esc(r.u) + '" data-cat="' + esc(r.c) + '"><span class="pc-img"><img src="' + esc(r.i) +
      '" alt="' + esc(r.a) + '" width="1200" height="630" loading="lazy" decoding="async">' +
      (r.v ? '<span class="vbadge" aria-label="มีคลิปวิดีโอ">▶ คลิป</span>' : "") + '</span><span class="ct" style="color:' +
      esc(r.cc) + '">' + esc(r.cn) + '</span><h3 class="pt">' + esc(r.t) + '</h3><span class="d">' + esc(r.d) + "</span></a>";
  }
  function filtered() {
    var tokens = norm(state.q).split(/\s+/).filter(Boolean);
    return data.filter(function (r) {
      if (state.cat !== "all" && r.c !== state.cat) return false;
      if (!tokens.length) return true;
      var hay = norm(r.t + " " + r.d + " " + r.k + " " + r.cn);
      return tokens.every(function (t) { return hay.indexOf(t) !== -1; });
    });
  }
  function syncURL() {
    var p = new URLSearchParams();
    if (state.q) p.set("q", state.q);
    if (state.cat !== "all") p.set("cat", state.cat);
    var qs = p.toString();
    history.replaceState(null, "", location.pathname + (qs ? "?" + qs : "") + location.hash);
  }
  function render() {
    if (!data) return;
    var rows = filtered();
    list.innerHTML = rows.length ? rows.slice(0, shown).map(cardHTML).join("") :
      '<p class="empty">ไม่พบบทความที่ตรงกับคำค้น ลองใช้คำอื่น หรือ <a href="' +
      "https://line.me/R/ti/p/@kteng" + '" rel="noopener">ถามทีมช่างทาง LINE</a></p>';
    more.hidden = rows.length <= shown;
    var filtering = state.q || state.cat !== "all";
    heading.textContent = filtering ? "ผลการค้นหา" : "บทความล่าสุด";
    info.textContent = filtering ? "พบ " + rows.length + " บทความ" + (state.q ? " สำหรับ \u201C" + state.q + "\u201D" : "") : "";
    chips.forEach(function (c) { c.setAttribute("aria-pressed", String(c.dataset.cat === state.cat)); });
  }
  function load(cb) {
    if (data) return cb();
    fetch("/knowledge/search-index.json", { credentials: "same-origin" })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (j) { data = j; cb(); })
      .catch(function () { if (more) more.hidden = true; });
  }
  function apply(scroll) {
    shown = pageSize;
    load(function () {
      render();
      syncURL();
      if (scroll) document.getElementById("latest").scrollIntoView({ behavior: "smooth", block: "start" });
    });
  }

  chips.forEach(function (c) {
    c.addEventListener("click", function (e) {
      e.preventDefault();
      state.cat = c.dataset.cat;
      apply(true);
    });
  });
  var timer;
  input.addEventListener("input", function () {
    clearTimeout(timer);
    timer = setTimeout(function () { state.q = input.value.trim(); apply(false); }, 200);
  });
  form.addEventListener("submit", function (e) {
    e.preventDefault();
    state.q = input.value.trim();
    apply(true);
  });
  more.addEventListener("click", function () { shown += pageSize; render(); });

  var p = new URLSearchParams(location.search);
  state.q = (p.get("q") || "").trim();
  state.cat = p.get("cat") || "all";
  if (!chips.some(function (c) { return c.dataset.cat === state.cat; })) state.cat = "all";
  input.value = state.q;
  load(function () {
    if (state.q || state.cat !== "all") { render(); } else { more.hidden = data.length <= pageSize; }
  });
})();
