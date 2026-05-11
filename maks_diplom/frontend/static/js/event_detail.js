(function () {
  var copyBtn = document.getElementById("share-copy-btn");
  if (copyBtn) {
    copyBtn.addEventListener("click", function () {
      var url = window.location.href;
      if (!navigator.clipboard || !navigator.clipboard.writeText) return;
      navigator.clipboard.writeText(url).then(function () {
        var prev = copyBtn.textContent;
        copyBtn.textContent = "Скопировано!";
        setTimeout(function () {
          copyBtn.textContent = prev;
        }, 1800);
      });
    });
  }

  var tg = document.getElementById("share-tg");
  if (tg) {
    var titleEl = document.querySelector(".article-event__head h1");
    var title = titleEl ? titleEl.textContent.trim() : "Событие";
    tg.href =
      "https://t.me/share/url?url=" +
      encodeURIComponent(window.location.href) +
      "&text=" +
      encodeURIComponent(title + " — EventBridge");
  }

  var btn = document.getElementById("detail-register-btn");
  var statusEl = document.getElementById("detail-register-status");
  if (!btn || !statusEl) return;

  btn.addEventListener("click", function () {
    var slug = btn.getAttribute("data-event-slug");
    if (!slug) return;
    btn.disabled = true;
    statusEl.textContent = "Запись…";
    statusEl.removeAttribute("data-state");

    fetch("/api/events/" + encodeURIComponent(slug) + "/register", {
      method: "POST",
      credentials: "same-origin",
    })
      .then(function (r) {
        return r.json().then(function (body) {
          return { ok: r.ok, body: body };
        });
      })
      .then(function (res) {
        statusEl.textContent = res.body.message || "";
        statusEl.setAttribute("data-state", res.ok ? "ok" : "error");
      })
      .catch(function () {
        statusEl.textContent = "Ошибка сети";
        statusEl.setAttribute("data-state", "error");
      })
      .finally(function () {
        btn.disabled = false;
      });
  });
})();
