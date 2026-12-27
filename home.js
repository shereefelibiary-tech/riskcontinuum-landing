/* Homepage only: the garnet field behind the headline ends partway down the risk card, whatever the headline's height. */
(function () {
  "use strict";
  var hero = document.querySelector(".hx"), sky = document.querySelector(".hx-sky"), nav = document.querySelector(".nav");
  if (!hero || !sky) return;
  var card = hero.querySelector(".hx-center"), stage = document.getElementById("hx-stage");
  function fit() {
    var box = stage.getBoundingClientRect().height ? stage : card;
    sky.style.height = Math.round(box.getBoundingClientRect().top - hero.getBoundingClientRect().top + (box === stage ? 190 : 150)) + "px";
  }
  fit();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(fit);
  if (window.ResizeObserver) new ResizeObserver(fit).observe(hero);
  // The bar is part of the garnet field until the page scrolls past it.
  if (nav && window.IntersectionObserver) new IntersectionObserver(function (e) { nav.classList.toggle("on-sky", e[0].isIntersecting); }, { rootMargin: "-90px 0px 0px 0px" }).observe(sky);
})();
