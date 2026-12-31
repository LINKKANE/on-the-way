/* 《途中》ON THE WAY — front-end behaviour (no dependencies) */
(() => {
  "use strict";

  const doc = document;
  const root = doc.documentElement;
  root.classList.remove("no-js");

  const data = window.PHOTOBOOK;
  if (!data || !Array.isArray(data.photos)) return;

  const photos = data.photos;
  const photoIndex = new Map(photos.map((photo, index) => [String(photo.id), index]));
  const qs = (selector, scope = doc) => scope.querySelector(selector);
  const qsa = (selector, scope = doc) => Array.from(scope.querySelectorAll(selector));

  const header = qs("#site-header");
  const progressBar = qs("#progress-bar");
  const hero = qs("#hero");
  const about = qs("#about");
  const rail = qs(".chapter-rail");
  const railDots = qsa(".rail-dot");
  const chapterSections = qsa(".chapter");
  const menuToggle = qs(".menu-toggle");
  const menuOverlay = qs("#menu-overlay");
  const menuPanel = qs(".menu-panel");
  const menuClose = qs(".menu-close");
  const menuLinks = qsa("[data-menu-link]");

  let menuOpen = false;
  let lightboxOpen = false;
  let lastMenuFocus = null;

  /* ---------------------------------------------------------------------
     Header, progress and chapter rail
     --------------------------------------------------------------------- */
  function updateScrollUI() {
    const y = window.scrollY || window.pageYOffset || 0;
    const max = root.scrollHeight - window.innerHeight;
    const ratio = max > 0 ? Math.min(1, Math.max(0, y / max)) : 0;

    header.classList.toggle("is-scrolled", y > 36);
    if (progressBar) progressBar.style.transform = `scaleX(${ratio})`;

    if (rail) {
      const heroHeight = hero ? hero.offsetHeight : 0;
      const aboutTop = about ? about.offsetTop : root.scrollHeight;
      const inChapters = y > heroHeight * 0.62 && y < aboutTop - window.innerHeight * 0.28;
      rail.classList.toggle("is-visible", inChapters && !menuOpen && !lightboxOpen);
    }
  }

  // The work here is tiny (a class toggle, one transform and one visibility
  // check), so update synchronously. This also keeps the header correct in
  // background tabs where requestAnimationFrame may be paused.
  function requestScrollUpdate() {
    updateScrollUI();
  }
  window.addEventListener("scroll", requestScrollUpdate, { passive: true });
  window.addEventListener("resize", requestScrollUpdate);

  if ("IntersectionObserver" in window && chapterSections.length) {
    const chapterObserver = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          const number = entry.target.dataset.chapter;
          railDots.forEach((dot) => {
            dot.classList.toggle("is-active", dot.dataset.rail === number);
            if (dot.dataset.rail === number) dot.setAttribute("aria-current", "true");
            else dot.removeAttribute("aria-current");
          });
        });
      },
      { rootMargin: "-35% 0px -55% 0px", threshold: 0 }
    );
    chapterSections.forEach((section) => chapterObserver.observe(section));
  }

  /* ---------------------------------------------------------------------
     Mobile / full menu
     --------------------------------------------------------------------- */
  function focusableIn(container) {
    return qsa('a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"])', container).filter(
      (el) => el.offsetParent !== null
    );
  }

  function openMenu() {
    if (!menuOverlay || menuOpen) return;
    lastMenuFocus = doc.activeElement;
    menuOpen = true;
    menuOverlay.classList.add("is-open");
    menuOverlay.setAttribute("aria-hidden", "false");
    menuToggle.setAttribute("aria-expanded", "true");
    menuToggle.setAttribute("aria-label", "关闭目录");
    doc.body.classList.add("menu-open");
    window.setTimeout(() => menuClose && menuClose.focus(), 90);
    updateScrollUI();
  }

  function closeMenu(restoreFocus = true) {
    if (!menuOverlay || !menuOpen) return;
    menuOpen = false;
    menuOverlay.classList.remove("is-open");
    menuOverlay.setAttribute("aria-hidden", "true");
    menuToggle.setAttribute("aria-expanded", "false");
    menuToggle.setAttribute("aria-label", "打开目录");
    doc.body.classList.remove("menu-open");
    if (restoreFocus && lastMenuFocus && typeof lastMenuFocus.focus === "function") {
      lastMenuFocus.focus();
    }
    updateScrollUI();
  }

  if (menuToggle && menuOverlay) {
    menuToggle.addEventListener("click", openMenu);
    menuClose.addEventListener("click", () => closeMenu());
    menuLinks.forEach((link) => link.addEventListener("click", () => closeMenu(false)));
    menuOverlay.addEventListener("mousedown", (event) => {
      if (event.target === menuOverlay) closeMenu();
    });
  }

  /* ---------------------------------------------------------------------
     Lightbox
     --------------------------------------------------------------------- */
  const lightbox = qs("#lightbox");
  const lbImg = qs("#lightbox-img");
  const lbLoader = qs("#lightbox-loader");
  const lbCurrent = qs("#lightbox-current");
  const lbChapter = qs("#lightbox-chapter");
  const lbTitle = qs("#lightbox-title");
  const lbCity = qs("#lightbox-city");
  const lbCityEn = qs("#lightbox-city-en");
  const lbOriginal = qs("#lightbox-original");
  const lbClose = qs(".lightbox-close");
  const lbPrev = qs(".lightbox-prev");
  const lbNext = qs(".lightbox-next");
  const lbStage = qs(".lightbox-stage");

  let currentPhoto = 0;
  let lastPhotoTrigger = null;
  let loadToken = 0;

  function preloadNeighbours(index) {
    const total = photos.length;
    [index - 1, index + 1].forEach((i) => {
      const photo = photos[(i + total) % total];
      if (!photo) return;
      const preloader = new Image();
      preloader.src = photo.full;
    });
  }

  function showPhoto(index) {
    const total = photos.length;
    if (!total) return;
    currentPhoto = ((index % total) + total) % total;
    const photo = photos[currentPhoto];
    const token = ++loadToken;

    lbCurrent.textContent = String(photo.id);
    lbChapter.textContent = `CHAPTER ${photo.chapter_no} — ${photo.chapter_title}`;
    lbTitle.textContent = photo.title;
    lbCity.textContent = `${photo.city} · ${photo.country}`;
    lbCityEn.textContent = photo.city_en;
    lbOriginal.href = photo.full;
    lbImg.alt = photo.alt;

    lightbox.classList.add("is-loading");
    lbImg.classList.remove("is-loaded");
    if (lbLoader) {
      const label = qs("small", lbLoader);
      if (label) label.textContent = "LOADING";
    }

    const finish = () => {
      if (token !== loadToken) return;
      lightbox.classList.remove("is-loading");
      lbImg.classList.add("is-loaded");
    };

    lbImg.onload = finish;
    lbImg.onerror = () => {
      if (token !== loadToken) return;
      lightbox.classList.remove("is-loading");
      const label = lbLoader ? qs("small", lbLoader) : null;
      if (label) label.textContent = "IMAGE UNAVAILABLE";
    };
    lbImg.src = photo.full;
    if (typeof lbImg.decode === "function") {
      lbImg.decode().then(finish).catch(() => {});
    }

    window.setTimeout(() => preloadNeighbours(currentPhoto), 140);
  }

  function openLightbox(id, trigger) {
    if (!lightbox) return;
    const index = photoIndex.get(String(id));
    if (typeof index !== "number") return;
    lastPhotoTrigger = trigger || doc.activeElement;
    lightboxOpen = true;
    lightbox.classList.add("is-open");
    lightbox.setAttribute("aria-hidden", "false");
    doc.body.classList.add("lightbox-open");
    showPhoto(index);
    if (rail) rail.classList.remove("is-visible");
    window.setTimeout(() => lbClose && lbClose.focus(), 70);
  }

  function closeLightbox() {
    if (!lightbox || !lightboxOpen) return;
    lightboxOpen = false;
    lightbox.classList.remove("is-open");
    lightbox.setAttribute("aria-hidden", "true");
    doc.body.classList.remove("lightbox-open");
    loadToken += 1;
    if (lastPhotoTrigger && typeof lastPhotoTrigger.focus === "function") {
      lastPhotoTrigger.focus({ preventScroll: true });
    }
    updateScrollUI();
  }

  if (lightbox) {
    doc.addEventListener("click", (event) => {
      const trigger = event.target.closest("[data-photo]");
      if (!trigger) return;
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return;
      event.preventDefault();
      openLightbox(trigger.dataset.photo, trigger);
    });

    lbClose.addEventListener("click", closeLightbox);
    lbPrev.addEventListener("click", () => showPhoto(currentPhoto - 1));
    lbNext.addEventListener("click", () => showPhoto(currentPhoto + 1));

    lightbox.addEventListener("click", (event) => {
      if (event.target === lightbox || event.target === lbStage) closeLightbox();
    });

    lightbox.addEventListener("touchstart", (event) => {
      if (event.touches.length !== 1) return;
      lightbox._touch = { x: event.touches[0].clientX, y: event.touches[0].clientY };
    }, { passive: true });
    lightbox.addEventListener("touchend", (event) => {
      if (!lightbox._touch || !event.changedTouches.length) return;
      const dx = event.changedTouches[0].clientX - lightbox._touch.x;
      const dy = event.changedTouches[0].clientY - lightbox._touch.y;
      lightbox._touch = null;
      if (Math.abs(dx) > 48 && Math.abs(dx) > Math.abs(dy) * 1.3) {
        showPhoto(currentPhoto + (dx < 0 ? 1 : -1));
      }
    }, { passive: true });
  }

  /* ---------------------------------------------------------------------
     Menu + lightbox keyboard handling / focus traps
     --------------------------------------------------------------------- */
  doc.addEventListener("keydown", (event) => {
    if (lightboxOpen) {
      if (event.key === "Escape") {
        event.preventDefault();
        closeLightbox();
        return;
      }
      if (event.key === "ArrowLeft") {
        event.preventDefault();
        showPhoto(currentPhoto - 1);
        return;
      }
      if (event.key === "ArrowRight") {
        event.preventDefault();
        showPhoto(currentPhoto + 1);
        return;
      }
      if (event.key === "Tab") {
        const items = focusableIn(lightbox);
        if (!items.length) return;
        const first = items[0];
        const last = items[items.length - 1];
        if (event.shiftKey && doc.activeElement === first) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && doc.activeElement === last) {
          event.preventDefault();
          first.focus();
        }
      }
      return;
    }

    if (menuOpen) {
      if (event.key === "Escape") {
        event.preventDefault();
        closeMenu();
        return;
      }
      if (event.key === "Tab") {
        const items = focusableIn(menuPanel);
        if (!items.length) return;
        const first = items[0];
        const last = items[items.length - 1];
        if (event.shiftKey && doc.activeElement === first) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && doc.activeElement === last) {
          event.preventDefault();
          first.focus();
        }
      }
    }
  });

  /* ---------------------------------------------------------------------
     Index filter
     --------------------------------------------------------------------- */
  const filterButtons = qsa(".filter-chip");
  const indexTiles = qsa(".index-tile");
  const indexCount = qs("#index-count");

  filterButtons.forEach((button) => {
    button.addEventListener("click", () => {
      const filter = button.dataset.filter;
      let shown = 0;
      filterButtons.forEach((chip) => {
        const active = chip === button;
        chip.classList.toggle("is-active", active);
        chip.setAttribute("aria-pressed", active ? "true" : "false");
      });
      indexTiles.forEach((tile) => {
        const visible = filter === "all" || tile.dataset.city === filter;
        tile.classList.toggle("is-hidden", !visible);
        if (visible) shown += 1;
      });
      if (indexCount) {
        indexCount.textContent =
          filter === "all"
            ? `显示全部 ${shown} 帧`
            : `显示「${filter}」 ${shown} 帧`;
      }
    });
  });

  /* ---------------------------------------------------------------------
     Justified editorial gallery layout
     - Keeps each photograph's natural aspect ratio (no cropping).
     - Fills a row to a comfortable height, under a max image count.
     - Panoramic photographs earn a full-width row.
     --------------------------------------------------------------------- */
  const galleries = qsa("[data-gallery]");
  galleries.forEach((gallery) => {
    gallery._cards = qsa(".photo-card", gallery);
  });

  function gallerySettings(width) {
    if (width < 560) return { target: 146, max: 2, gap: 8 };
    if (width < 860) return { target: 190, max: 3, gap: 10 };
    if (width < 1280) return { target: 232, max: 4, gap: 12 };
    if (width > 1540) return { target: 292, max: 4, gap: 14 };
    return { target: 270, max: 4, gap: 14 };
  }

  function groupCards(cards, width, settings) {
    const { target, max, gap } = settings;
    const ratioOf = (card) => parseFloat(card.dataset.ratio) || 1;
    const canJoin = (targetRow, card) => {
      if (!targetRow || targetRow.length >= max) return false;
      const nextCount = targetRow.length + 1;
      const sum = targetRow.reduce((total, item) => total + ratioOf(item), 0) + ratioOf(card);
      const height = (width - gap * (nextCount - 1)) / sum;
      return height >= target * 0.85;
    };
    const rows = [];
    let row = [];
    let sum = 0;
    const pushRow = () => {
      if (row.length) {
        rows.push(row);
        row = [];
        sum = 0;
      }
    };

    cards.forEach((card) => {
      const ratio = parseFloat(card.dataset.ratio) || 1;
      const panoramic = ratio > 2.05;
      if (panoramic) {
        pushRow();
        rows.push([card]);
        return;
      }
      row.push(card);
      sum += ratio;
      const height = (width - gap * (row.length - 1)) / sum;
      if (row.length >= max || height <= target) pushRow();
    });
    pushRow();

    // A normal photograph stranded between two panoramas (or at the very end)
    // would become an awkwardly tall single row. Tuck it into a neighbour
    // when that row still has room; otherwise the renderer caps its height.
    for (let i = 0; i < rows.length; i += 1) {
      const row = rows[i];
      if (row.length !== 1) continue;
      const ratio = parseFloat(row[0].dataset.ratio) || 1;
      if (ratio > 2.05) continue;
      const prev = rows[i - 1];
      const next = rows[i + 1];
      if (canJoin(prev, row[0])) {
        prev.push(row[0]);
        rows.splice(i, 1);
        i -= 1;
      } else if (canJoin(next, row[0])) {
        next.unshift(row[0]);
        rows.splice(i, 1);
        i -= 1;
      }
    }
    return rows;
  }

  function layoutGallery(gallery, force = false) {
    const width = gallery.clientWidth;
    if (!width) return;
    if (!force && gallery._width === width && gallery.classList.contains("is-laid-out")) return;
    gallery._width = width;

    const cards = gallery._cards;
    const settings = gallerySettings(width);
    const groups = groupCards(cards, width, settings);
    gallery.replaceChildren();
    gallery.style.setProperty("--gallery-gap", `${settings.gap}px`);

    groups.forEach((rowCards) => {
      const row = doc.createElement("div");
      row.className = "gallery-row";
      const sum = rowCards.reduce((acc, card) => acc + (parseFloat(card.dataset.ratio) || 1), 0);
      const naturalHeight = (width - settings.gap * (rowCards.length - 1)) / sum;
      let rowHeight = naturalHeight;

      if (rowCards.length === 1) {
        const ratio = parseFloat(rowCards[0].dataset.ratio) || 1;
        if (ratio > 2.05) {
          rowHeight = Math.min(naturalHeight, settings.target * 2.2);
        } else {
          rowHeight = Math.min(naturalHeight, Math.max(settings.target * 1.25, 340));
        }
      }

      rowCards.forEach((card) => {
        const ratio = parseFloat(card.dataset.ratio) || 1;
        card.style.width = `${(ratio * rowHeight).toFixed(2)}px`;
        card.style.setProperty("--row-h", `${rowHeight.toFixed(2)}px`);
        row.appendChild(card);
      });

      gallery.appendChild(row);
    });

    gallery.classList.add("is-laid-out");
  }

  function layoutAllGalleries(force = false) {
    galleries.forEach((gallery) => layoutGallery(gallery, force));
  }

  let resizeTimer = 0;
  window.addEventListener("resize", () => {
    window.clearTimeout(resizeTimer);
    resizeTimer = window.setTimeout(() => layoutAllGalleries(false), 130);
  });

  /* ---------------------------------------------------------------------
     Boot
     --------------------------------------------------------------------- */
  if (galleries.length) {
    layoutAllGalleries(true);
    if (doc.fonts && doc.fonts.ready) {
      doc.fonts.ready.then(() => layoutAllGalleries(false)).catch(() => {});
    }
  }

  updateScrollUI();
  window.addEventListener("load", () => {
    updateScrollUI();
    if (doc.fonts && doc.fonts.ready) {
      doc.fonts.ready.then(() => {
        layoutAllGalleries(false);
        updateScrollUI();
      }).catch(() => {});
    }
  });

  // Keep index grid/list semantics tidy for assistive technology.
  if (indexCount) indexCount.setAttribute("role", "status");
})();
