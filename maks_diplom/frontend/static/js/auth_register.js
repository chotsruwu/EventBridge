(function () {
  var form = document.getElementById("form-register");
  var slider = document.getElementById("reg-role-slider");
  var roleHidden = document.getElementById("reg-role-value");
  var statusEl = document.getElementById("reg-status");
  var labelLeft = document.getElementById("role-label-left");
  var labelRight = document.getElementById("role-label-right");

  if (!form || !slider || !roleHidden) return;

  function syncRole() {
    var v = slider.value === "1" ? "organizer" : "attendee";
    roleHidden.value = v;
    slider.setAttribute("aria-valuenow", slider.value);
    if (labelLeft && labelRight) {
      var org = v === "organizer";
      labelLeft.setAttribute("data-active", org ? "false" : "true");
      labelRight.setAttribute("data-active", org ? "true" : "false");
    }
  }

  slider.addEventListener("input", syncRole);
  slider.addEventListener("change", syncRole);
  syncRole();

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    if (!statusEl) return;
    var fd = new FormData(form);
    var role = (fd.get("role") || "attendee").toString();
    var endpoint =
      role === "organizer" ? "/api/auth/register/organizer" : "/api/auth/register/attendee";
    var payload = {
      email: fd.get("email"),
      username: fd.get("username"),
      password: fd.get("password"),
    };
    var isOrganizer = role === "organizer";

    statusEl.textContent = "Регистрация…";
    statusEl.removeAttribute("data-state");

    fetch(endpoint, {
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
          statusEl.textContent = "Аккаунт создан. Выполняется вход…";
          if (res.body.access_token) {
            try {
              localStorage.setItem("access_token", res.body.access_token);
            } catch (e) {}
          }
          return fetch("/api/auth/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            credentials: "same-origin",
            body: JSON.stringify({ email: payload.email, password: payload.password }),
          })
            .then(function (lr) {
              return lr.json().then(function (body) {
                return { ok: lr.ok, body: body };
              });
            })
            .then(function (lr) {
              if (lr.ok && lr.body.access_token) {
                try {
                  localStorage.setItem("access_token", lr.body.access_token);
                } catch (e) {}
              }
              if (lr.ok) {
                window.location.href = isOrganizer ? "/organization/new" : "/";
              } else {
                statusEl.textContent = "Аккаунт создан. Перейдите на страницу входа.";
              }
            });
        }
        statusEl.setAttribute("data-state", "error");
        statusEl.textContent = res.body.detail
          ? typeof res.body.detail === "string"
            ? res.body.detail
            : JSON.stringify(res.body.detail)
          : JSON.stringify(res.body);
      })
      .catch(function () {
        statusEl.setAttribute("data-state", "error");
        statusEl.textContent = "Сеть недоступна.";
      });
  });
})();
