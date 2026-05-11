(function () {
  var form = document.getElementById("admin-create-form");
  var select = document.getElementById("admin-category");
  var out = document.getElementById("admin-create-result");
  if (!form || !select) return;

  fetch("/api/categories")
    .then(function (r) {
      return r.json();
    })
    .then(function (cats) {
      cats.forEach(function (c) {
        var opt = document.createElement("option");
        opt.value = String(c.id);
        opt.textContent = c.name;
        select.appendChild(opt);
      });
    })
    .catch(function () {});

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    if (!out) return;
    out.textContent = "Отправка…";
    out.removeAttribute("data-state");

    var fd = new FormData(form);
    var startLocal = fd.get("start_at");
    var startIso = startLocal ? new Date(startLocal).toISOString() : "";

    var payload = {
      title: fd.get("title"),
      slug: fd.get("slug"),
      description: fd.get("description"),
      location: fd.get("location"),
      start_at: startIso,
      category_id: parseInt(String(fd.get("category_id")), 10),
    };

    fetch("/api/events", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    })
      .then(function (r) {
        return r.json().then(function (body) {
          return { ok: r.ok, status: r.status, body: body };
        });
      })
      .then(function (res) {
        if (res.ok) {
          out.setAttribute("data-state", "ok");
          out.textContent = "Создано: " + (res.body.title || "ok");
          form.reset();
        } else {
          out.setAttribute("data-state", "error");
          out.textContent =
            "Ошибка " +
            res.status +
            ": " +
            (res.body.detail ? JSON.stringify(res.body.detail) : JSON.stringify(res.body));
        }
      })
      .catch(function () {
        out.setAttribute("data-state", "error");
        out.textContent = "Сеть недоступна.";
      });
  });
})();
