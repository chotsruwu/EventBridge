(function () {
  var nav = document.querySelector('[data-collapsible="nav"]');
  var btn = document.querySelector("[data-nav-toggle]");
  if (!nav || !btn) return;

  function setOpen(open) {
    nav.setAttribute("data-open", open ? "true" : "false");
    btn.setAttribute("aria-expanded", open ? "true" : "false");
  }

  setOpen(window.matchMedia("(min-width: 768px)").matches);

  btn.addEventListener("click", function () {
    var open = nav.getAttribute("data-open") === "true";
    setOpen(!open);
  });

  window.addEventListener("resize", function () {
    if (window.matchMedia("(min-width: 768px)").matches) {
      setOpen(true);
    } else {
      setOpen(false);
    }
  });
})();
