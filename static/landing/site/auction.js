(function () {
  const pad = (n) => String(n).padStart(2, "0");

  function units(diff) {
    const s = Math.max(0, Math.floor(diff / 1000));
    return {
      d: Math.floor(s / 86400),
      h: Math.floor((s % 86400) / 3600),
      m: Math.floor((s % 3600) / 60),
      s: s % 60,
    };
  }

  function tick(el) {
    const iso = el.getAttribute("data-countdown");
    if (!iso) return;
    const end = Date.parse(iso);
    if (!end) return;
    const diff = end - Date.now();
    const u = units(diff);
    const parts = el.querySelectorAll("[data-u]");
    if (parts.length) {
      parts.forEach((node) => {
        const key = node.getAttribute("data-u");
        node.textContent = pad(u[key] || 0);
      });
      return;
    }
    if (diff <= 0) {
      el.textContent = "Now";
      return;
    }
    el.textContent = u.d > 0 ? u.d + "d " + pad(u.h) + ":" + pad(u.m) + ":" + pad(u.s) : pad(u.h) + ":" + pad(u.m) + ":" + pad(u.s);
  }

  function cookie(name) {
    const m = document.cookie.match(new RegExp("(^| )" + name + "=([^;]+)"));
    return m ? decodeURIComponent(m[2]) : "";
  }

  function csrfToken() {
    const el = document.querySelector("[name=csrfmiddlewaretoken]");
    if (el && el.value) return el.value;
    return cookie("csrftoken");
  }

  function authHeaders() {
    const headers = { "Content-Type": "application/json", "X-CSRFToken": csrfToken() };
    try {
      const token = localStorage.getItem("suqsphere_auth_token");
      if (token) headers.Authorization = "Token " + token;
    } catch (e) {}
    return headers;
  }

  function markLoaded(img) {
    if (!img) return;
    img.classList.add("is-loaded");
  }
  document.querySelectorAll("img.aq-img").forEach((img) => {
    if (img.complete && img.naturalWidth) markLoaded(img);
    else img.addEventListener("load", () => markLoaded(img));
    img.addEventListener("error", () => {
      img.replaceWith(Object.assign(document.createElement("div"), { className: "aq-card__ph", style: "min-height:100%" }));
    });
  });

  function tickAll(scope) {
    (scope || document).querySelectorAll("[data-countdown]").forEach(tick);
  }
  tickAll();
  setInterval(tickAll, 1000);

  function hydrateImages(scope) {
    (scope || document).querySelectorAll("img.aq-img").forEach((img) => {
      if (img.dataset.aqBound) return;
      img.dataset.aqBound = "1";
      if (img.complete && img.naturalWidth) markLoaded(img);
      else img.addEventListener("load", () => markLoaded(img));
      img.addEventListener("error", () => {
        img.replaceWith(Object.assign(document.createElement("div"), { className: "aq-card__ph", style: "min-height:100%" }));
      });
    });
  }

  const stage = document.querySelector("[data-hero-stage]");
  if (stage) {
    const slides = [...stage.querySelectorAll("img")];
    const titleEl = document.querySelector("[data-hero-title]");
    const noteEl = document.querySelector("[data-hero-note]");
    let i = 0;
    function showHero(n) {
      slides.forEach((img, idx) => img.classList.toggle("is-on", idx === n));
      const on = slides[n];
      if (titleEl) titleEl.textContent = on.getAttribute("data-title") || "";
      if (noteEl) noteEl.textContent = on.getAttribute("data-note") || "";
    }
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (slides.length > 1 && !reduce) {
      setInterval(() => {
        i = (i + 1) % slides.length;
        showHero(i);
      }, 5200);
    }
  }

  const menu = document.querySelector("[data-aq-menu]");
  if (menu) {
    menu.addEventListener("click", () => document.querySelector(".aq-header").classList.toggle("is-open"));
  }

  document.querySelectorAll("[data-src]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const hero = document.getElementById("aqHero");
      if (!hero) return;
      hero.classList.remove("is-loaded");
      hero.src = btn.getAttribute("data-src");
      if (hero.complete) markLoaded(hero);
    });
  });

  function relTime(iso) {
    const t = Date.parse(iso);
    if (!t) return "";
    const s = Math.max(0, Math.round((Date.now() - t) / 1000));
    if (s < 15) return "just now";
    if (s < 60) return s + " seconds ago";
    const m = Math.floor(s / 60);
    if (m < 60) return m === 1 ? "1 minute ago" : m + " minutes ago";
    const h = Math.floor(m / 60);
    if (h < 24) return h === 1 ? "1 hour ago" : h + " hours ago";
    const d = Math.floor(h / 24);
    return d === 1 ? "1 day ago" : d + " days ago";
  }

  function refreshRelTimes(root) {
    (root || document).querySelectorAll("[data-reltime]").forEach((el) => {
      const iso = el.getAttribute("datetime") || el.closest("[data-when]")?.getAttribute("data-when");
      if (iso) el.textContent = relTime(iso);
    });
  }
  refreshRelTimes();
  setInterval(() => refreshRelTimes(), 15000);

  const article = document.querySelector(".aq-detail");
  if (article) {
    const id = article.getAttribute("data-lot");
    const viewerId = article.getAttribute("data-user") || "";
    const form = article.querySelector("[data-bid-form]");
    const payForm = article.querySelector("[data-pay-form]");
    const payMsg = article.querySelector("[data-pay-msg]");
    const msg = article.querySelector("[data-bid-msg]");
    let live = false;

    function labelBid(row) {
      if (viewerId && String(row.bidder_id) === String(viewerId)) return "You";
      return row.bidder || "Bidder";
    }

    function applyState(data) {
      if (!data) return;
      const cur = article.querySelector("[data-current]");
      const count = article.querySelector("[data-count]");
      const min = article.querySelector("[data-min]");
      if (cur && data.current_bid) cur.textContent = data.current_bid;
      if (count && data.bid_count != null) count.textContent = data.bid_count;
      if (min && data.min_next) min.textContent = data.min_next;
      if (form && form.amount && data.min_next_raw) {
        form.amount.min = data.min_next_raw;
        if (!form.amount.value || Number(form.amount.value) < Number(data.min_next_raw)) {
          form.amount.value = data.min_next_raw;
        }
      }
      if (data.closes_at) {
        article.setAttribute("data-closes", data.closes_at);
        const clock = article.querySelector("[data-countdown]");
        if (clock) clock.setAttribute("data-countdown", data.closes_at);
      }
      if (data.bids) renderHistory(data.bids);
    }

    function renderHistory(bids) {
      const list = article.querySelector("[data-history]");
      if (!list) return;
      if (!bids.length) {
        list.innerHTML = '<li data-empty>No bids yet.</li>';
        return;
      }
      const seen = new Set();
      list.innerHTML = bids
        .map((row) => {
          if (seen.has(row.id)) return "";
          seen.add(row.id);
          const when = row.created_at || "";
          return (
            '<li data-bid-id="' +
            row.id +
            '" data-when="' +
            when +
            '" data-bidder-id="' +
            (row.bidder_id || "") +
            '"><strong>' +
            (row.amount || "") +
            "</strong> · " +
            labelBid(row) +
            ' · <time datetime="' +
            when +
            '" data-reltime>' +
            (row.when_label || relTime(when)) +
            "</time></li>"
          );
        })
        .join("");
    }

    function prependBid(row) {
      if (!row) return;
      const list = article.querySelector("[data-history]");
      if (!list) return;
      if (list.querySelector('[data-bid-id="' + row.id + '"]')) return;
      const empty = list.querySelector("[data-empty]");
      if (empty) empty.remove();
      const li = document.createElement("li");
      li.className = "is-new";
      li.setAttribute("data-bid-id", row.id);
      li.setAttribute("data-when", row.created_at || "");
      li.setAttribute("data-bidder-id", row.bidder_id || "");
      const when = row.created_at || "";
      li.innerHTML =
        "<strong>" +
        (row.amount || "") +
        "</strong> · " +
        labelBid(row) +
        ' · <time datetime="' +
        when +
        '" data-reltime>' +
        relTime(when) +
        "</time>";
      list.prepend(li);
    }

    async function pullState() {
      const res = await fetch("/api/auction/lots/" + id + "/state/", { credentials: "same-origin" });
      if (!res.ok) return;
      applyState(await res.json());
    }

    function openSocket() {
      const proto = location.protocol === "https:" ? "wss:" : "ws:";
      let token = "";
      try {
        token = localStorage.getItem("suqsphere_auth_token") || "";
      } catch (e) {}
      const q = token ? "?token=" + encodeURIComponent(token) : "";
      const ws = new WebSocket(proto + "//" + location.host + "/ws/auction/lot/" + id + "/" + q);
      ws.addEventListener("open", () => {
        live = true;
      });
      ws.addEventListener("message", (ev) => {
        let data = {};
        try {
          data = JSON.parse(ev.data);
        } catch (e) {
          return;
        }
        applyState(data);
        if (data.latest && !data.bids) prependBid(data.latest);
      });
      ws.addEventListener("close", () => {
        live = false;
        setTimeout(openSocket, 2000);
      });
      ws.addEventListener("error", () => ws.close());
    }
    openSocket();

    if (payForm) {
      payForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const btn = payForm.querySelector("button[type=submit]");
        if (btn) btn.disabled = true;
        const res = await fetch("/api/auction/lots/" + id + "/pay-wallet/", {
          method: "POST",
          credentials: "same-origin",
          headers: authHeaders(),
          body: "{}",
        });
        const data = await res.json().catch(() => ({}));
        if (payMsg) {
          payMsg.hidden = false;
          payMsg.textContent = data.message || data.error || (res.ok ? "Payment held in escrow." : "Payment was not taken.");
        }
        if (res.status === 401) {
          window.location = "/auction/login/?next=/auction/lot/" + id + "/";
          return;
        }
        if (res.ok) {
          if (btn) btn.textContent = "Paid";
          return;
        }
        if (btn) btn.disabled = false;
      });
    }

    if (form) {
      form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const amount = form.amount.value;
        const res = await fetch("/api/auction/lots/" + id + "/bid/", {
          method: "POST",
          credentials: "same-origin",
          headers: authHeaders(),
          body: JSON.stringify({ amount }),
        });
        const data = await res.json().catch(() => ({}));
        if (msg) {
          msg.hidden = false;
          msg.textContent = data.message || data.error || (res.ok ? "Bid accepted." : "Bid was not accepted.");
        }
        if (res.status === 401 || (res.status === 403 && !viewerId && (data.code === "not_authenticated" || /credentials|authentication|log.?in/i.test(data.detail || data.error || "")))) {
          window.location = "/auction/login/?next=/auction/lot/" + id + "/";
          return;
        }
        if (res.ok) applyState(data);
      });
    }
    const watch = article.querySelector("[data-watch]");
    if (watch) {
      watch.addEventListener("click", async () => {
        const res = await fetch("/api/auction/lots/" + id + "/watch/", {
          method: "POST",
          credentials: "same-origin",
          headers: authHeaders(),
          body: "{}",
        });
        if (res.status === 401) {
          window.location = "/auction/login/?next=/auction/lot/" + id + "/";
          return;
        }
        const data = await res.json();
        watch.textContent = data.watching ? "Saved" : "Save to watchlist";
      });
    }
    const share = article.querySelector("[data-share]");
    if (share) {
      share.addEventListener("click", async () => {
        const url = window.location.href;
        if (navigator.share) navigator.share({ title: document.title, url });
        else {
          await navigator.clipboard.writeText(url);
          share.textContent = "Link copied";
        }
      });
    }
    setInterval(() => {
      if (!live) pullState();
    }, 3000);
  }

  const sell = document.querySelector("[data-sell]");
  if (sell) {
    let step = 0;
    const fields = [...sell.querySelectorAll("[data-step]")];
    const tabs = [...sell.querySelectorAll("[data-steps] li")];
    const prev = sell.querySelector("[data-prev]");
    const next = sell.querySelector("[data-next]");
    const finish = sell.querySelector("[data-finish]");
    const preview = sell.querySelector("[data-preview]");
    function show() {
      fields.forEach((f, i) => {
        f.hidden = i !== step;
      });
      tabs.forEach((t, i) => t.classList.toggle("is-on", i === step));
      prev.hidden = step === 0;
      next.hidden = step === fields.length - 1;
      finish.hidden = step !== fields.length - 1;
      if (step === fields.length - 1 && preview) {
        const fd = new FormData(sell);
        preview.innerHTML =
          "<p><strong>" +
          (fd.get("title") || "") +
          "</strong><br>" +
          (fd.get("city") || "") +
          ", " +
          (fd.get("state") || "") +
          "<br>Start ₦" +
          (fd.get("starting_bid") || "") +
          " · Reference ₦" +
          (fd.get("market_value") || "") +
          "</p>";
      }
    }
    next.addEventListener("click", () => {
      if (step < fields.length - 1) step += 1;
      show();
    });
    prev.addEventListener("click", () => {
      if (step > 0) step -= 1;
      show();
    });
    show();
  }

  (function floorBoard() {
    const root = document.querySelector("[data-floor]");
    const dataEl = document.getElementById("aq-floor-data");
    if (!root || !dataEl) return;
    let state = {};
    try {
      state = JSON.parse(dataEl.textContent);
    } catch (e) {
      return;
    }
    const list = root.querySelector("[data-floor-list]");
    const lede = root.querySelector("[data-floor-lede]");
    const pulse = document.querySelector("[data-floor-pulse]");
    const tabs = [...root.querySelectorAll("[data-floor-tab]")];
    const seenBids = new Set((state.events || []).map((e) => e.bid_id));
    let rank = tabs.length ? tabs.find((t) => t.getAttribute("aria-selected") === "true")?.getAttribute("data-floor-tab") : "trending";
    let lastToast = 0;
    let liveSocket = false;
    const ledes = {
      trending: "Lots drawing the most accepted bids in the last ten minutes.",
      contested: "The fullest books — highest total of accepted bids.",
      closing: "Live lots closest to the hammer.",
      watched: "Upcoming lots people have actually saved.",
      anticipated: "The week’s most watched and highest-reference lots.",
      approved: "Recently approved for this Tuesday.",
      completed: "Where the hammer already fell. Winning prices only.",
    };

    function esc(s) {
      return String(s || "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }

    function pad2(n) {
      return n < 10 ? "0" + n : String(n);
    }

    function rowsFor(key) {
      const pack = {
        trending: state.trending || [],
        contested: state.contested || [],
        closing: state.closing || [],
        watched: state.watched || [],
        anticipated: state.anticipated || [],
        approved: state.approved || [],
        completed: state.completed || [],
      };
      let rows = pack[key] || [];
      if (key === "trending" && !rows.length) rows = state.contested || state.active || [];
      if (key === "watched" && !rows.length) rows = state.anticipated || [];
      return rows.slice(0, 5);
    }

    function rowHtml(item, i) {
      const live = item.live;
      const sold = item.winning;
      const photo = item.photo
        ? '<img class="aq-img" src="' + esc(item.photo) + '" alt="" width="400" height="400" loading="lazy" decoding="async" />'
        : '<div class="aq-card__ph" aria-hidden="true"></div>';
      const pulseMark = live
        ? '<span class="aq-moving__pulse" aria-hidden="true"><span class="aq-live__dot"></span></span>'
        : "";
      const bidLabel = sold ? "Hammer" : item.bid_count ? "Highest bid" : "Opening";
      const bidVal = sold ? item.winning : item.current_bid;
      const timeLabel = live ? "Remaining" : sold ? "Closed" : "Opens";
      let timeVal = "—";
      if (live && item.closes_at) timeVal = '<span data-countdown="' + esc(item.closes_at) + '">—</span>';
      else if (item.opens_at && !sold) timeVal = '<span data-countdown="' + esc(item.opens_at) + '">—</span>';
      const loc = [item.city, item.state].filter(Boolean).join(" · ");
      return (
        '<li data-lot-id="' +
        item.id +
        '"><a class="aq-moving__row" href="' +
        esc(item.url) +
        '"><span class="aq-moving__n" aria-hidden="true">' +
        pad2(i + 1) +
        '</span><div class="aq-moving__shot">' +
        photo +
        pulseMark +
        '</div><div class="aq-moving__copy"><h3>' +
        esc(item.title) +
        "</h3><p>" +
        esc(loc) +
        '</p></div><dl class="aq-moving__meta"><div><dt>' +
        bidLabel +
        '</dt><dd data-floor-bid>' +
        esc(bidVal) +
        "</dd></div><div><dt>Bids</dt><dd data-floor-count>" +
        esc(item.bid_count) +
        "</dd></div><div><dt>" +
        timeLabel +
        "</dt><dd>" +
        timeVal +
        "</dd></div></dl></a></li>"
      );
    }

    function emptyCopy() {
      if (rank === "trending") return "No accepted bids in the last ten minutes. The contested lots are standing by.";
      if (rank === "completed") return "Winning prices will show here after the first Tuesday close.";
      if (state.is_live) return "The floor is open. Bids will appear here the moment they are accepted.";
      return "Lots for the next Tuesday will show here as they are approved.";
    }

    function draw() {
      const rows = rowsFor(rank);
      if (lede) lede.textContent = ledes[rank] || "";
      if (!list) return;
      if (!rows.length) {
        list.innerHTML = '<li class="aq-empty">' + emptyCopy() + "</li>";
        return;
      }
      list.innerHTML = rows.map(rowHtml).join("");
      hydrateImages(list);
      tickAll(list);
    }

    function applyState(next) {
      if (!next || typeof next !== "object") return;
      ["active", "trending", "contested", "closing", "watched", "anticipated", "approved", "completed", "events", "is_live", "mode", "phase"].forEach(
        (k) => {
          if (next[k] !== undefined) state[k] = next[k];
        }
      );
      draw();
    }

    function mergeLot(lot) {
      if (!lot || !lot.id) return;
      const keys = ["active", "trending", "contested", "closing", "watched", "anticipated", "approved"];
      keys.forEach((key) => {
        const rows = state[key] || [];
        const i = rows.findIndex((r) => r.id === lot.id);
        if (i >= 0) rows[i] = Object.assign({}, rows[i], lot);
        else if (key === "contested" || key === "trending" || key === "active") {
          rows.unshift(lot);
          state[key] = rows.slice(0, 8);
        }
      });
      const contested = (state.contested || []).slice().sort((a, b) => (b.bid_count || 0) - (a.bid_count || 0));
      state.contested = contested.slice(0, 5);
      const closing = (state.closing || []).slice().sort((a, b) => String(a.closes_at).localeCompare(String(b.closes_at)));
      state.closing = closing.slice(0, 5);
    }

    function toast(ev) {
      if (!pulse || !ev || !ev.title) return;
      const now = Date.now();
      if (now - lastToast < 8000) return;
      lastToast = now;
      pulse.hidden = false;
      pulse.innerHTML = "A new bid just landed on the <em>" + esc(ev.title) + "</em>" + (ev.amount ? " — " + esc(ev.amount) : "") + ".";
      clearTimeout(pulse._hide);
      pulse._hide = setTimeout(() => {
        pulse.hidden = true;
      }, 4200);
    }

    function onBid(payload) {
      const ev = payload.event || payload;
      const lot = payload.lot || (ev && ev.lot);
      if (ev && ev.bid_id) {
        if (seenBids.has(ev.bid_id)) {
          if (lot) {
            mergeLot(lot);
            draw();
          }
          return;
        }
        seenBids.add(ev.bid_id);
      }
      if (lot) mergeLot(lot);
      if (ev && ev.lot_id && ev.amount) {
        const keys = ["active", "trending", "contested", "closing"];
        keys.forEach((key) => {
          const row = (state[key] || []).find((r) => r.id === ev.lot_id);
          if (row) {
            row.current_bid = ev.amount;
            row.bid_count = (row.bid_count || 0) + (lot && lot.bid_count ? 0 : 1);
            if (lot && typeof lot.bid_count === "number") row.bid_count = lot.bid_count;
          }
        });
      }
      draw();
      toast(ev);
      pull();
    }

    tabs.forEach((btn) => {
      btn.addEventListener("click", () => {
        rank = btn.getAttribute("data-floor-tab");
        tabs.forEach((t) => t.setAttribute("aria-selected", t === btn ? "true" : "false"));
        draw();
      });
    });

    async function pull() {
      try {
        const res = await fetch("/api/auction/floor/", { credentials: "same-origin" });
        if (!res.ok) return;
        applyState(await res.json());
      } catch (e) {}
    }

    function openSocket() {
      const proto = location.protocol === "https:" ? "wss:" : "ws:";
      const ws = new WebSocket(proto + "//" + location.host + "/ws/auction/floor/");
      ws.addEventListener("open", () => {
        liveSocket = true;
      });
      ws.addEventListener("message", (evt) => {
        let data = {};
        try {
          data = JSON.parse(evt.data);
        } catch (e) {
          return;
        }
        if (data.type === "floor_state") applyState(data);
        else if (data.type === "bid") onBid(data);
      });
      ws.addEventListener("close", () => {
        liveSocket = false;
        setTimeout(openSocket, 2500);
      });
      ws.addEventListener("error", () => ws.close());
    }
    draw();
    openSocket();
    setInterval(() => {
      if (!liveSocket) pull();
    }, 5000);
    setInterval(pull, 20000);
  })();
})();
