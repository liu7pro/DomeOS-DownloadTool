/* Pointer refraction for existing glass surfaces. */
(function () {
  "use strict";
  if (!window.matchMedia("(pointer: fine)").matches) return;
  var selector = ".nav-inner, .showcase, .spec-row, .spec-panel, .spec-item, .card, .version-card, .product-card, .member, .quote, .quote-panel, .thanks-card, .cta-panel, .legal-toc, .legal-section, .about-intro, .about-contact-block, .about-join, .link-grid a, .about-meta span, .hero-badge, .hero-chips span, .hero-note, .compare-panel, .shot-frame, .shot-chip, .btn, .theme-toggle, .wrap, .wrap a";
  document.querySelectorAll(selector).forEach(function (surface) {
    var baseImage = "none";
    var originalImage = surface.style.backgroundImage;
    surface.addEventListener("pointerenter", function () {
      baseImage = window.getComputedStyle(surface).backgroundImage || "none";
    }, { passive: true });
    surface.addEventListener("pointermove", function (event) {
      var rect = surface.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      var x = ((event.clientX - rect.left) / rect.width * 100).toFixed(1);
      var y = ((event.clientY - rect.top) / rect.height * 100).toFixed(1);
      surface.style.setProperty("--glass-x", x + "%");
      surface.style.setProperty("--glass-y", y + "%");
      surface.style.backgroundImage = "radial-gradient(360px circle at " + x + "% " + y + "%, rgba(255,255,255,.34) 0%, var(--accent-soft, rgba(110,175,255,.20)) 26%, transparent 74%), " + baseImage;
    }, { passive: true });
    surface.addEventListener("pointerleave", function () {
      if (originalImage) surface.style.backgroundImage = originalImage;
      else surface.style.removeProperty("background-image");
      surface.style.removeProperty("--glass-x");
      surface.style.removeProperty("--glass-y");
    });
  });
})();
