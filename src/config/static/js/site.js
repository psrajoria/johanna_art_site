/* Johanna L — progressive enhancement only. The site works without this file. */
(function () {
  "use strict";

  var doc = document.documentElement;
  doc.classList.add("js");
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---- Header: blur when scrolled, hide when scrolling down ------------ */
  var header = document.querySelector("[data-header]");
  var progress = document.querySelector(".scroll-progress");
  var lastY = window.scrollY;
  var ticking = false;

  function onScroll() {
    var y = window.scrollY;
    if (header) {
      header.classList.toggle("is-scrolled", y > 8);
      var menuOpen = document.querySelector(".nav.is-open");
      header.classList.toggle("is-hidden", y > lastY && y > 320 && !menuOpen);
    }
    if (progress && document.querySelector(".post-body")) {
      var max = doc.scrollHeight - window.innerHeight;
      progress.style.transform = "scaleX(" + (max > 0 ? Math.min(y / max, 1) : 0) + ")";
    }
    lastY = y;
    ticking = false;
  }
  window.addEventListener("scroll", function () {
    if (!ticking) {
      ticking = true;
      requestAnimationFrame(onScroll);
    }
  }, { passive: true });
  onScroll();

  /* ---- Appearance: mode (light / dark / auto) and colour palette ------- */
  var toggleBtn = document.querySelector(".appearance-toggle");
  var panel = document.getElementById("appearance-panel");
  if (toggleBtn && panel) {
    var root = document.documentElement;

    function store(key, value) {
      try { localStorage.setItem(key, value); } catch (e) {}
    }
    function currentTheme() { return root.getAttribute("data-theme") || "auto"; }
    function currentPalette() { return root.getAttribute("data-palette") || "atelier"; }

    // what the visitor is actually looking at right now (resolves "auto")
    function isDark() {
      var t = currentTheme();
      if (t === "auto") return !!(window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches);
      return t === "dark";
    }

    function syncUI() {
      panel.querySelectorAll("[data-theme-choice]").forEach(function (b) {
        b.setAttribute("aria-pressed", String(b.getAttribute("data-theme-choice") === currentTheme()));
      });
      panel.querySelectorAll("[data-palette-choice]").forEach(function (b) {
        b.setAttribute("aria-pressed", String(b.getAttribute("data-palette-choice") === currentPalette()));
      });
      var modeBtn = document.querySelector("[data-mode-toggle]");
      if (modeBtn) {
        modeBtn.setAttribute("aria-label", modeBtn.getAttribute(isDark() ? "data-label-to-light" : "data-label-to-dark"));
      }
      var meta = document.querySelector('meta[name="theme-color"]');
      if (meta) meta.setAttribute("content", getComputedStyle(root).getPropertyValue("--c-paper").trim() || "#FBF7F0");
    }

    function fade() {
      if (reduceMotion) return;
      root.classList.add("theme-fade");
      setTimeout(function () { root.classList.remove("theme-fade"); }, 500);
    }

    function setPanel(open) {
      panel.hidden = !open;
      toggleBtn.setAttribute("aria-expanded", String(open));
    }

    toggleBtn.addEventListener("click", function () { setPanel(panel.hidden); });

    // one-click light / dark switch, always visible in the header
    var modeToggle = document.querySelector("[data-mode-toggle]");
    if (modeToggle) {
      modeToggle.addEventListener("click", function () {
        var next = isDark() ? "light" : "dark";
        fade();
        root.setAttribute("data-theme", next);
        store("jl-theme", next);
        syncUI();
      });
    }
    document.addEventListener("click", function (e) {
      if (!panel.hidden && !e.target.closest(".appearance")) setPanel(false);
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && !panel.hidden) { setPanel(false); toggleBtn.focus(); }
    });

    panel.addEventListener("click", function (e) {
      var themeBtn = e.target.closest("[data-theme-choice]");
      var paletteBtn = e.target.closest("[data-palette-choice]");
      if (themeBtn) {
        var choice = themeBtn.getAttribute("data-theme-choice");
        fade();
        if (choice === "auto") { root.removeAttribute("data-theme"); store("jl-theme", "auto"); }
        else { root.setAttribute("data-theme", choice); store("jl-theme", choice); }
      } else if (paletteBtn) {
        var name = paletteBtn.getAttribute("data-palette-choice");
        fade();
        if (name === "atelier") root.removeAttribute("data-palette");
        else root.setAttribute("data-palette", name);
        store("jl-palette", name);
      } else {
        return;
      }
      syncUI();
    });

    // "Auto" follows the device: keep the browser colour in step when it changes
    if (window.matchMedia) {
      window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", syncUI);
    }
    syncUI();
  }

  /* ---- Mobile menu ----------------------------------------------------- */
  var toggle = document.querySelector(".menu-toggle");
  var nav = document.getElementById("site-nav");
  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      var open = nav.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
    function closeMenu(refocus) {
      nav.classList.remove("is-open");
      toggle.setAttribute("aria-expanded", "false");
      if (refocus) toggle.focus();
    }
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && nav.classList.contains("is-open")) closeMenu(true);
    });
    document.addEventListener("click", function (e) {
      if (nav.classList.contains("is-open") && !e.target.closest("#site-nav, .menu-toggle")) closeMenu(false);
    });
    nav.addEventListener("click", function (e) {
      if (e.target.closest("a")) closeMenu(false);
    });
  }

  /* ---- Headline: words rise in one after another ----------------------- */
  document.querySelectorAll("[data-rise]").forEach(function (el) {
    if (reduceMotion) return;
    var i = 0;
    (function split(node) {
      Array.prototype.slice.call(node.childNodes).forEach(function (child) {
        if (child.nodeType === 3) {
          var frag = document.createDocumentFragment();
          child.textContent.split(/(\s+)/).forEach(function (part) {
            if (!part) return;
            if (/^\s+$/.test(part)) {
              frag.appendChild(document.createTextNode(part));
            } else {
              var span = document.createElement("span");
              span.textContent = part;
              span.style.setProperty("--i", i++);
              frag.appendChild(span);
            }
          });
          node.replaceChild(frag, child);
        } else if (child.nodeType === 1 && !child.classList.contains("brush")) {
          split(child);
        }
      });
    })(el);
    el.classList.add("rise");
  });

  /* ---- Reveal on scroll ------------------------------------------------ */
  var revealEls = document.querySelectorAll("[data-reveal]");
  if ("IntersectionObserver" in window && !reduceMotion) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          io.unobserve(entry.target);
        }
      });
    }, { rootMargin: "0px 0px -5% 0px", threshold: 0 });

    // stagger siblings inside the same grid
    document.querySelectorAll("[data-reveal-group]").forEach(function (group) {
      Array.prototype.forEach.call(group.querySelectorAll("[data-reveal]"), function (el, i) {
        el.style.setProperty("--d", i % 6);
      });
    });
    revealEls.forEach(function (el) { io.observe(el); });
  } else {
    revealEls.forEach(function (el) { el.classList.add("is-visible"); });
  }

  /* ---- Lazy images fade in -------------------------------------------- */
  function watchImages(root) {
    (root || document).querySelectorAll('img[loading="lazy"]:not(.is-loaded)').forEach(function (img) {
      function done() { img.classList.add("is-loaded"); }
      if (img.complete) done();
      else {
        img.addEventListener("load", done, { once: true });
        img.addEventListener("error", done, { once: true });   // never leave a broken image invisible
      }
    });
  }
  watchImages();

  /* ---- Hero card follows the pointer ---------------------------------- */
  var heroArt = document.querySelector(".hero-art");
  var heroCard = document.querySelector(".hero-card");
  if (heroArt && heroCard && !reduceMotion && window.matchMedia("(hover: hover)").matches) {
    var tiltFrame = 0;
    heroArt.addEventListener("pointermove", function (e) {
      if (tiltFrame) return;
      var cx = e.clientX, cy = e.clientY;
      tiltFrame = requestAnimationFrame(function () {
        tiltFrame = 0;
        var r = heroArt.getBoundingClientRect();
        var x = (cx - r.left) / r.width - 0.5;
        var y = (cy - r.top) / r.height - 0.5;
        heroCard.style.transform =
          "rotate(-2deg) rotateY(" + (x * 10).toFixed(2) + "deg) rotateX(" + (-y * 8).toFixed(2) + "deg)";
      });
    }, { passive: true });
    heroArt.addEventListener("pointerleave", function () {
      heroCard.style.transform = "";
    });
  }

  /* ---- Lightbox: arrows, swipe, focus kept inside, page scroll locked -- */
  var lightbox = document.querySelector(".lightbox");
  if (lightbox) {
    var lbImg = lightbox.querySelector("img");
    var lastFocus = null;
    var items = [];
    var index = 0;

    function collect() {
      items = Array.prototype.slice.call(document.querySelectorAll("[data-lightbox]"));
    }
    function show(i) {
      if (!items.length) return;
      index = (i + items.length) % items.length;
      var t = items[index];
      lbImg.src = t.getAttribute("data-lightbox");
      lbImg.alt = t.getAttribute("data-alt") || "";
      // warm the neighbour so the next step feels instant
      var next = items[(index + 1) % items.length].getAttribute("data-lightbox");
      if (next) new Image().src = next;
    }
    function openLightbox(trigger) {
      collect();
      lastFocus = trigger;
      lightbox.hidden = false;
      doc.style.overflow = "hidden";
      show(Math.max(items.indexOf(trigger), 0));
      lightbox.querySelector(".lightbox-close").focus();
    }
    function closeLightbox() {
      lightbox.hidden = true;
      lbImg.removeAttribute("src");
      doc.style.overflow = "";
      if (lastFocus) lastFocus.focus();
    }
    document.addEventListener("click", function (e) {
      var trigger = e.target.closest("[data-lightbox]");
      if (trigger) {
        e.preventDefault();
        openLightbox(trigger);
      } else if (!lightbox.hidden && (e.target === lightbox || e.target.closest(".lightbox-close"))) {
        closeLightbox();
      }
    });
    document.addEventListener("keydown", function (e) {
      if (lightbox.hidden) return;
      if (e.key === "Escape") closeLightbox();
      else if (e.key === "ArrowRight") show(index + 1);
      else if (e.key === "ArrowLeft") show(index - 1);
      else if (e.key === "Tab") {
        // only the close button is interactive: keep focus on it
        e.preventDefault();
        lightbox.querySelector(".lightbox-close").focus();
      }
    });
    var touchX = null;
    lightbox.addEventListener("touchstart", function (e) { touchX = e.touches[0].clientX; }, { passive: true });
    lightbox.addEventListener("touchend", function (e) {
      if (touchX === null) return;
      var dx = e.changedTouches[0].clientX - touchX;
      touchX = null;
      if (Math.abs(dx) > 50) show(index + (dx < 0 ? 1 : -1));
    }, { passive: true });
  }

  /* ---- Artwork gallery thumbnails swap the main image ------------------ */
  var main = document.querySelector("[data-main-image]");
  document.querySelectorAll("[data-thumb]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      if (!main) return;
      var img = main.querySelector("img");
      img.style.opacity = 0;
      setTimeout(function () {
        img.src = btn.getAttribute("data-thumb");
        img.alt = btn.getAttribute("data-alt") || "";
        main.querySelector("button").setAttribute("data-lightbox", btn.getAttribute("data-full"));
        img.style.opacity = 1;
      }, 180);
      document.querySelectorAll("[data-thumb]").forEach(function (b) { b.classList.remove("is-active"); });
      btn.classList.add("is-active");
    });
  });

  /* ---- Picture-to-page: the clicked card's painting grows into the artwork page ---- */
  // Only one element per page may carry the name, so it moves to the card that was clicked.
  var named = null;
  document.addEventListener("click", function (e) {
    var link = e.target.closest && e.target.closest(".art-card-link");
    if (!link || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var img = link.querySelector(".frame-inner img");
    if (!img) return;
    document.querySelectorAll(".art-main img").forEach(function (m) { m.style.viewTransitionName = "none"; });
    if (named) named.style.viewTransitionName = "";
    img.style.viewTransitionName = "artwork";
    named = img;
  });
  window.addEventListener("pageshow", function (e) {
    // back from the artwork page via the browser cache: start clean
    if (!e.persisted) return;
    if (named) named.style.viewTransitionName = "";
    named = null;
    document.querySelectorAll(".art-main img").forEach(function (m) { m.style.viewTransitionName = ""; });
  });

  /* ---- Magnifier: a round close-up of the painting under the pointer or finger ---- */
  var loupeTrigger = document.querySelector("[data-loupe]");
  if (loupeTrigger) {
    var loupeWrap = loupeTrigger.closest(".art-main");
    var loupeImg = loupeTrigger.querySelector("img");
    var lens = document.createElement("div");
    lens.className = "loupe";
    lens.setAttribute("aria-hidden", "true");
    document.body.appendChild(lens);
    var ZOOM = 2.6, looking = false, lensSrc = "", lensFrame = 0, lx = 0, ly = 0, lensTouch = false;
    var holdTimer = 0, holdX = 0, holdY = 0, swallowClick = false;

    var startLook = function (touch) {
      var full = loupeTrigger.getAttribute("data-lightbox");
      var key = full + "|" + loupeImg.currentSrc;
      if (key !== lensSrc) {
        lensSrc = key;
        // the sharp version on top, the page image underneath until it arrives
        lens.style.backgroundImage = 'url("' + full + '"), url("' + loupeImg.currentSrc + '")';
      }
      lensTouch = touch;
      looking = true;
      lens.classList.add("is-on");
      loupeWrap.classList.add("is-looking");
    };
    var stopLook = function () {
      looking = false;
      lens.classList.remove("is-on");
      loupeWrap.classList.remove("is-looking");
    };
    var moveLook = function (x, y) {
      lx = x; ly = y;
      if (lensFrame) return;
      lensFrame = requestAnimationFrame(function () {
        lensFrame = 0;
        if (!looking) return;
        var r = loupeImg.getBoundingClientRect();
        var size = lens.offsetWidth;
        var fx = (lx - r.left) / r.width, fy = (ly - r.top) / r.height;
        if (!lensTouch && (fx < 0 || fx > 1 || fy < 0 || fy > 1)) { stopLook(); return; }
        fx = Math.min(1, Math.max(0, fx));
        fy = Math.min(1, Math.max(0, fy));
        var bw = r.width * ZOOM, bh = r.height * ZOOM;
        var lift = lensTouch ? size * 0.8 : 0;   // keep it above the finger
        lens.style.backgroundSize = bw + "px " + bh + "px";
        lens.style.backgroundPosition = (size / 2 - fx * bw) + "px " + (size / 2 - fy * bh) + "px";
        lens.style.transform = "translate(" + (lx - size / 2) + "px, " + (ly - size / 2 - lift) + "px)";
      });
    };

    // mouse / trackpad: the lens simply follows
    loupeTrigger.addEventListener("pointermove", function (e) {
      if (e.pointerType !== "mouse") return;
      if (!looking) startLook(false);
      moveLook(e.clientX, e.clientY);
    });
    loupeTrigger.addEventListener("pointerleave", function (e) {
      if (e.pointerType === "mouse") stopLook();
    });
    window.addEventListener("scroll", function () { if (looking && !lensTouch) stopLook(); }, { passive: true });

    // touch: hold still for a moment, then slide the finger around
    loupeTrigger.addEventListener("touchstart", function (e) {
      swallowClick = false;               // a long press may never send its click: forget it here
      if (e.touches.length !== 1) return;
      holdX = e.touches[0].clientX;
      holdY = e.touches[0].clientY;
      holdTimer = setTimeout(function () {
        holdTimer = 0;
        swallowClick = true;
        startLook(true);
        moveLook(holdX, holdY);
        if (navigator.vibrate) navigator.vibrate(8);
      }, 320);
    }, { passive: true });
    loupeTrigger.addEventListener("touchmove", function (e) {
      var t = e.touches[0];
      if (looking) {
        e.preventDefault();               // no page scroll while looking closer
        moveLook(t.clientX, t.clientY);
      } else if (holdTimer && Math.abs(t.clientX - holdX) + Math.abs(t.clientY - holdY) > 10) {
        clearTimeout(holdTimer);          // it was a scroll, not a hold
        holdTimer = 0;
      }
    }, { passive: false });
    var endTouch = function () {
      if (holdTimer) { clearTimeout(holdTimer); holdTimer = 0; }
      if (looking) stopLook();
    };
    loupeTrigger.addEventListener("touchend", endTouch);
    loupeTrigger.addEventListener("touchcancel", endTouch);
    loupeTrigger.addEventListener("contextmenu", function (e) {
      if (looking || swallowClick) e.preventDefault();
    });
    // letting go after a close look should not also open the lightbox
    loupeTrigger.addEventListener("click", function (e) {
      if (!swallowClick) return;
      swallowClick = false;
      e.preventDefault();
      e.stopImmediatePropagation();
    }, true);
  }

  /* ---- Checkout: live shipping cost ------------------------------------ */
  var table = document.getElementById("shipping-table");
  var countrySelect = document.querySelector("[data-country-select]");
  if (table && countrySelect) {
    var rates = JSON.parse(table.textContent);
    var subtotal = parseFloat(document.querySelector("[data-subtotal]").getAttribute("data-subtotal"));
    var shipEl = document.querySelector("[data-shipping]");
    var totalEl = document.querySelector("[data-total]");
    var estimateEl = document.querySelector("[data-estimate]");
    var lang = document.documentElement.lang;

    function money(n) {
      var s = n.toFixed(2);
      return lang === "de" ? s.replace(".", ",") + " €" : "€" + s;
    }
    function update() {
      var rate = rates[countrySelect.value];
      if (!rate) {
        shipEl.textContent = "—";
        totalEl.textContent = money(subtotal);
        if (estimateEl) estimateEl.textContent = "";
        return;
      }
      var ship = parseFloat(rate.cost);
      shipEl.textContent = ship === 0 ? shipEl.getAttribute("data-free") : money(ship);
      totalEl.textContent = money(subtotal + ship);
      if (estimateEl) estimateEl.textContent = rate.estimate || "";
    }
    countrySelect.addEventListener("change", update);
    update();
  }

  /* ---- Layers slider: drag from the sketch to the finished painting ---- */
  document.querySelectorAll("[data-layers] .layers-range").forEach(function (range) {
    var stage = range.closest(".layers-stage");
    function set() { stage.style.setProperty("--pos", range.value + "%"); }
    range.addEventListener("input", set);
    set();
  });

  /* ---- Commission size picker: shows the size and a rough price --------- */
  document.querySelectorAll("[data-size-picker]").forEach(function (box) {
    var input = document.getElementById(box.getAttribute("data-target"));
    var preview = box.querySelector(".size-preview");
    var sheet = box.querySelector(".size-sheet");
    var text = box.querySelector("[data-estimate]");
    var lang = document.documentElement.lang;
    var chips = box.querySelectorAll(".size-chip");
    chips.forEach(function (chip) {
      chip.addEventListener("click", function () {
        chips.forEach(function (c) { c.classList.remove("is-active"); });
        chip.classList.add("is-active");
        if (input) input.value = chip.getAttribute("data-size-text");
        var w = parseFloat(chip.getAttribute("data-w")), h = parseFloat(chip.getAttribute("data-h"));
        var scale = Math.min(110 / 50, 140 / 70) * 1;          // 50 x 70 cm fills the box
        sheet.setAttribute("width", (w * scale).toFixed(1));
        sheet.setAttribute("height", (h * scale).toFixed(1));
        var price = chip.getAttribute("data-price");
        text.textContent = text.getAttribute("data-template").replace(
          "%(price)s", lang === "de" ? price + " €" : "€" + price
        );
        preview.hidden = false;
      });
    });
  });

  /* ---- Videos from YouTube load only when asked for -------------------- */
  document.querySelectorAll("[data-youtube]").forEach(function (box) {
    var button = box.querySelector(".video-play");
    if (!button) return;
    button.addEventListener("click", function () {
      var frame = document.createElement("iframe");
      frame.src = "https://www.youtube-nocookie.com/embed/" + encodeURIComponent(box.getAttribute("data-youtube")) + "?autoplay=1&rel=0";
      frame.allow = "autoplay; encrypted-media; picture-in-picture";
      frame.allowFullscreen = true;
      frame.title = box.querySelector("img").alt || "Video";
      box.innerHTML = "";
      box.appendChild(frame);
    });
  });

  /* ---- Wall preview: the painting at true size on the visitor's own wall - */
  var wall = document.querySelector("[data-wall]");
  var wallOpen = document.querySelector("[data-wall-open]");
  if (wall && wallOpen) {
    var stage = wall.querySelector("[data-wall-stage]");
    var photo = wall.querySelector("[data-wall-photo]");
    var art = wall.querySelector("[data-wall-art]");
    var artImg = wall.querySelector("[data-wall-art-img]");
    var controls = wall.querySelector("[data-wall-controls]");
    var sizeSel = wall.querySelector("[data-wall-size]");
    var widthIn = wall.querySelector("[data-wall-width]");
    var widthOut = wall.querySelector("[data-wall-width-out]");
    var artW = parseFloat(wallOpen.getAttribute("data-w")), artH = parseFloat(wallOpen.getAttribute("data-h"));
    var pos = { x: 0.5, y: 0.4 };
    var reported = false;

    function artSizeCm() {
      var v = sizeSel.value;
      if (v === "orig") return { w: artW, h: artH };
      var longSide = parseFloat(v), ratio = artW / artH;
      return ratio >= 1 ? { w: longSide, h: longSide / ratio } : { w: longSide * ratio, h: longSide };
    }
    function layout() {
      var size = artSizeCm();
      var pxPerCm = stage.clientWidth / parseFloat(widthIn.value);
      var w = size.w * pxPerCm, h = size.h * pxPerCm;
      art.style.width = w + "px";
      art.style.height = h + "px";
      art.style.left = (pos.x * stage.clientWidth - w / 2) + "px";
      art.style.top = (pos.y * stage.clientHeight - h / 2) + "px";
      widthOut.textContent = widthIn.value + " cm";
    }
    function openWall() {
      artImg.src = wallOpen.getAttribute("data-art");
      wall.hidden = false;
      doc.style.overflow = "hidden";
    }
    function closeWall() {
      wall.hidden = true;
      doc.style.overflow = "";
      wallOpen.focus();
    }
    wallOpen.addEventListener("click", openWall);
    wall.addEventListener("click", function (e) {
      if (e.target === wall || e.target.closest("[data-wall-close]")) closeWall();
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && !wall.hidden) closeWall();
    });

    wall.querySelector("[data-wall-file]").addEventListener("change", function (e) {
      var file = e.target.files && e.target.files[0];
      if (!file) return;
      if (photo.src) URL.revokeObjectURL(photo.src);
      photo.onload = function () {
        stage.hidden = false;
        controls.hidden = false;
        layout();
      };
      photo.src = URL.createObjectURL(file);   // stays in the browser, never uploaded
      if (!reported) { reported = true; report("wall_preview", wallOpen.getAttribute("data-page")); }
    });
    sizeSel.addEventListener("change", layout);
    widthIn.addEventListener("input", layout);
    window.addEventListener("resize", function () { if (!wall.hidden && !stage.hidden) layout(); });

    var drag = null;
    art.addEventListener("pointerdown", function (e) {
      drag = { dx: e.clientX - art.offsetLeft, dy: e.clientY - art.offsetTop };
      art.setPointerCapture(e.pointerId);
      e.preventDefault();
    });
    art.addEventListener("pointermove", function (e) {
      if (!drag) return;
      var w = art.offsetWidth, h = art.offsetHeight;
      pos.x = (e.clientX - drag.dx + w / 2) / stage.clientWidth;
      pos.y = (e.clientY - drag.dy + h / 2) / stage.clientHeight;
      layout();
    });
    art.addEventListener("pointerup", function () { drag = null; });

    wall.querySelector("[data-wall-save]").addEventListener("click", function () {
      var canvas = document.createElement("canvas");
      var scale = photo.naturalWidth / stage.clientWidth;
      canvas.width = photo.naturalWidth;
      canvas.height = photo.naturalHeight;
      var ctx = canvas.getContext("2d");
      ctx.drawImage(photo, 0, 0);
      ctx.shadowColor = "rgba(0,0,0,.35)";
      ctx.shadowBlur = 24 * scale;
      ctx.shadowOffsetY = 8 * scale;
      ctx.drawImage(artImg, art.offsetLeft * scale, art.offsetTop * scale, art.offsetWidth * scale, art.offsetHeight * scale);
      var link = document.createElement("a");
      link.download = "on-my-wall.jpg";
      link.href = canvas.toDataURL("image/jpeg", 0.9);
      link.click();
    });
  }

  /* ---- Hearts: remembered on this device, counted anonymously ---------- */
  function report(name, page, label) {
    try {
      var body = JSON.stringify({ name: name, page: page || "", label: label || "" });
      if (navigator.sendBeacon) navigator.sendBeacon("/a/e/", new Blob([body], { type: "application/json" }));
      else fetch("/a/e/", { method: "POST", body: body, keepalive: true });
    } catch (e) {}
  }
  window.jlReport = report;

  var likes = [];
  try { likes = JSON.parse(localStorage.getItem("jl-likes") || "[]"); } catch (e) {}
  function paintHearts(root) {
    (root || document).querySelectorAll("[data-like]").forEach(function (btn) {
      btn.setAttribute("aria-pressed", String(likes.indexOf(btn.getAttribute("data-like")) > -1));
    });
  }
  paintHearts();
  document.addEventListener("click", function (e) {
    var btn = e.target.closest("[data-like]");
    if (!btn) return;
    e.preventDefault();
    var id = btn.getAttribute("data-like");
    var i = likes.indexOf(id);
    if (i > -1) { likes.splice(i, 1); report("unlike", id); }
    else { likes.push(id); report("like", id); }
    try { localStorage.setItem("jl-likes", JSON.stringify(likes)); } catch (err) {}
    paintHearts();   // every heart for the same artwork stays in step
  });

  /* anything marked data-track reports a click (e.g. the Instagram links) */
  document.addEventListener("click", function (e) {
    var el = e.target.closest("[data-track]");
    if (el) report(el.getAttribute("data-track"), "", el.getAttribute("data-track-label") || "");
  });

  /* ---- Gallery filters and pages update without reloading -------------- */
  var gallery = document.querySelector("[data-gallery]");
  if (gallery && window.fetch && window.DOMParser) {
    var loadGallery = function (url, push) {
      gallery.classList.add("is-loading");
      fetch(url, { headers: { "X-Requested-With": "fetch" }, credentials: "same-origin" })
        .then(function (r) { if (!r.ok) throw new Error(r.status); return r.text(); })
        .then(function (html) {
          var next = new DOMParser().parseFromString(html, "text/html").querySelector("[data-gallery]");
          if (!next) throw new Error("no gallery");
          gallery.innerHTML = next.innerHTML;
          gallery.querySelectorAll("[data-reveal]").forEach(function (el, i) {
            el.style.setProperty("--d", i % 6);
            el.classList.add("is-visible");
          });
          watchImages(gallery);
          paintHearts(gallery);
          if (push) history.pushState({ gallery: true }, "", url);
          var top = gallery.getBoundingClientRect().top + window.scrollY - 90;
          if (top < window.scrollY) window.scrollTo({ top: Math.max(top, 0), behavior: reduceMotion ? "auto" : "smooth" });
        })
        .catch(function () { window.location.href = url; })
        .then(function () { gallery.classList.remove("is-loading"); });
    };
    gallery.addEventListener("click", function (e) {
      var link = e.target.closest("a.chip, .pagination a, a.link-arrow");
      if (!link || e.metaKey || e.ctrlKey || e.shiftKey || link.target) return;
      if (link.origin !== location.origin || link.pathname !== location.pathname) return;
      e.preventDefault();
      loadGallery(link.href, true);
    });
    window.addEventListener("popstate", function () { loadGallery(location.href, false); });
  }

  /* ---- Instant navigation: fetch a page when the pointer/finger approaches */
  if (!(navigator.connection && navigator.connection.saveData)) {
    var prefetched = {};
    var prefetch = function (e) {
      var a = e.target.closest && e.target.closest("a[href]");
      if (!a || a.origin !== location.origin || a.target || a.hasAttribute("download")) return;
      if (/^\/(admin|documents|cart|checkout)/.test(a.pathname) || a.hash && a.pathname === location.pathname) return;
      if (prefetched[a.href] || a.href === location.href) return;
      prefetched[a.href] = true;
      var l = document.createElement("link");
      l.rel = "prefetch";
      l.href = a.href;
      document.head.appendChild(l);
    };
    document.addEventListener("pointerenter", prefetch, { capture: true, passive: true });
    document.addEventListener("touchstart", prefetch, { passive: true });
  }

  /* ---- Toasts can be dismissed with a click ---------------------------- */
  document.querySelectorAll(".toast").forEach(function (t) {
    t.addEventListener("click", function () { t.remove(); });
  });
})();
