(function () {
  var form = document.getElementById("form-login");
  var statusEl = document.getElementById("login-status");
  var nextInput = document.getElementById("login-next");
  if (!form) return;

  var params = new URLSearchParams(window.location.search);
  var next = params.get("next") || "/";
  if (nextInput) nextInput.value = next;

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    if (!statusEl) return;
    var fd = new FormData(form);
    var payload = { email: fd.get("email"), password: fd.get("password") };
    var go = fd.get("next") || "/";
    statusEl.textContent = "Вход…";
    statusEl.removeAttribute("data-state");

    fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "same-origin",
      body: JSON.stringify(payload),
    })
      .then(function (r) {
        return r.json().then(function (body) {
          return { ok: r.ok, body: body };
        });
      })
      .then(function (res) {
        if (res.ok) {
          statusEl.setAttribute("data-state", "ok");
          statusEl.textContent = "Успешно.";
          if (res.body.access_token) {
            try {
              localStorage.setItem("access_token", res.body.access_token);
            } catch (e) {}
          }
          window.location.href = go;
        } else {
          statusEl.setAttribute("data-state", "error");
          statusEl.textContent = res.body.detail || "Ошибка входа";
        }
      })
      .catch(function () {
        statusEl.setAttribute("data-state", "error");
        statusEl.textContent = "Сеть недоступна.";
      });
  });
})();
