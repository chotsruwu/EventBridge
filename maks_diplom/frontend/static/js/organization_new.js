(function () {
  var form = document.getElementById("form-org-new");
  var statusEl = document.getElementById("org-new-status");
  if (!form) return;

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    if (!statusEl) return;
    var fd = new FormData(form);
    var body = { name: fd.get("name"), description: fd.get("description") || null };
    var slug = (fd.get("slug") || "").toString().trim();
    if (slug) body.slug = slug;

    statusEl.textContent = "Сохраняем вашу подпись в афише…";
    statusEl.removeAttribute("data-state");

    fetch("/api/organizations", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "same-origin",
      body: JSON.stringify(body),
    })
      .then(function (r) {
        return r.json().then(function (j) {
          return { ok: r.ok, body: j };
        });
      })
      .then(function (res) {
        if (res.ok) {
          statusEl.setAttribute("data-state", "ok");
          statusEl.textContent = "Готово — «" + (res.body.name || "") + "» теперь в каталоге.";
          setTimeout(function () {
            window.location.href = "/cabinet";
          }, 600);
        } else {
          statusEl.setAttribute("data-state", "error");
          statusEl.textContent = res.body.detail
            ? typeof res.body.detail === "string"
              ? res.body.detail
              : JSON.stringify(res.body.detail)
            : JSON.stringify(res.body);
        }
      })
      .catch(function () {
        statusEl.setAttribute("data-state", "error");
        statusEl.textContent = "Сеть недоступна.";
      });
  });
})();
