(function () {
  var nav = document.querySelector("[data-nav-bar]");
  var zones = document.querySelectorAll("[data-nav]");

  if (nav && zones.length && "IntersectionObserver" in window) {
    var observer = new IntersectionObserver(function (entries) {
      var hit = entries
        .filter(function (entry) { return entry.isIntersecting; })
        .sort(function (a, b) { return b.intersectionRatio - a.intersectionRatio; })[0];
      if (!hit) return;
      nav.classList.toggle("on-light", hit.target.dataset.nav === "light");
    }, { rootMargin: "-52px 0px -78% 0px", threshold: [0, 0.15, 0.4] });

    zones.forEach(function (zone) { observer.observe(zone); });
  }

  var track = document.querySelector(".carousel");
  var prev = document.querySelector(".carousel-btn.prev");
  var next = document.querySelector(".carousel-btn.next");

  function step() {
    var card = track.querySelector(".slide");
    var styles = window.getComputedStyle(track);
    var gap = parseFloat(styles.columnGap || styles.gap) || 16;
    return card.getBoundingClientRect().width + gap;
  }

  function updateEnds() {
    if (!prev || !next) return;
    var max = track.scrollWidth - track.clientWidth - 2;
    prev.disabled = track.scrollLeft <= 2;
    next.disabled = track.scrollLeft >= max;
  }

  if (track && prev && next) {
    prev.addEventListener("click", function () {
      track.scrollBy({ left: -step(), behavior: "smooth" });
    });
    next.addEventListener("click", function () {
      track.scrollBy({ left: step(), behavior: "smooth" });
    });
    track.addEventListener("scroll", updateEnds, { passive: true });
    window.addEventListener("resize", updateEnds);
    updateEnds();

    var dragging = false;
    var startX = 0;
    var startScroll = 0;

    track.addEventListener("pointerdown", function (event) {
      if (event.pointerType !== "mouse" || event.button !== 0) return;
      dragging = true;
      startX = event.clientX;
      startScroll = track.scrollLeft;
      track.classList.add("is-dragging");
      track.setPointerCapture(event.pointerId);
    });

    track.addEventListener("pointermove", function (event) {
      if (!dragging) return;
      track.scrollLeft = startScroll - (event.clientX - startX);
    });

    function endDrag() {
      if (!dragging) return;
      dragging = false;
      track.classList.remove("is-dragging");
    }

    track.addEventListener("pointerup", endDrag);
    track.addEventListener("pointercancel", endDrag);

    track.addEventListener("keydown", function (event) {
      if (event.key === "ArrowRight") {
        event.preventDefault();
        track.scrollBy({ left: step(), behavior: "smooth" });
      } else if (event.key === "ArrowLeft") {
        event.preventDefault();
        track.scrollBy({ left: -step(), behavior: "smooth" });
      }
    });
  }

  var finePointer = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  if (!finePointer) {
    document.querySelectorAll(".glass").forEach(function (card) {
      card.addEventListener("click", function () {
        var open = card.classList.contains("is-on");
        document.querySelectorAll(".glass").forEach(function (other) {
          other.classList.remove("is-on");
        });
        if (!open) card.classList.add("is-on");
      });
    });
  }
})();
