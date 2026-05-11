(function () {
  var listEl = document.getElementById("my-reg-list");
  var statusEl = document.getElementById("my-status");
  var introEl = document.querySelector("[data-my-intro]");
  if (!listEl) return;

  function esc(s) {
    var d = document.createElement("div");
    d.textContent = s == null ? "" : String(s);
    return d.innerHTML;
  }

  function fmt(dt) {
    if (!dt) return "";
    var d = new Date(dt);
    return d.toLocaleString("ru-RU", {
      day: "numeric",
      month: "long",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  }

  fetch("/api/me/registrations", { credentials: "same-origin" })
    .then(function (r) {
      return r.json().then(function (j) {
        return { ok: r.ok, body: j };
      });
    })
    .then(function (res) {
      if (!res.ok) {
        if (statusEl) statusEl.textContent = "Не удалось загрузить список.";
        if (introEl) introEl.textContent = "Попробуйте обновить страницу.";
        return;
      }
      var items = Array.isArray(res.body) ? res.body : [];
      if (introEl) {
        if (!items.length) {
          introEl.textContent =
            "Пока пусто — загляните в афишу и нажмите «Записаться» на то, что откликается.";
        } else {
          introEl.textContent =
            "Всё, на что вы нажали «Записаться», собрано здесь: можно скопировать ссылку или добавить встречу в календарь.";
        }
      }
      listEl.innerHTML = "";
      items.forEach(function (row) {
        var ev = row.event || {};
        var slug = ev.slug || "";
        var path = "/events/" + encodeURIComponent(slug);
        var icalUrl = "/api/events/ical/" + encodeURIComponent(slug);
        var li = document.createElement("li");
        li.className = "card";
        var when = fmt(ev.start_at);
        li.innerHTML =
          '<article class="card__inner">' +
          '<p class="card__meta">' +
          esc(when) +
          "</p>" +
          '<h2 class="card__title"><a href="' +
          path +
          '">' +
          esc(ev.title || "Событие") +
          "</a></h2>" +
          "<p class=\"card__location\">" +
          esc(ev.location || "") +
          "</p>" +
          "<p class=\"card__note\">Запись оформлена " +
          esc(fmt(row.registered_at)) +
          "</p>" +
          '<p class="card__actions">' +
          '<a class="button button--ghost" href="' +
          icalUrl +
          '">В календарь (.ics)</a> ' +
          '<button type="button" class="button button--ghost" data-copy-path="' +
          path +
          '">Скопировать ссылку</button>' +
          "</p></article>";
        var btn = li.querySelector("[data-copy-path]");
        if (btn) {
          btn.addEventListener("click", function () {
            var p = btn.getAttribute("data-copy-path") || "";
            var full = window.location.origin + p;
            if (navigator.clipboard && navigator.clipboard.writeText) {
              navigator.clipboard.writeText(full).then(function () {
                btn.textContent = "Скопировано!";
                setTimeout(function () {
                  btn.textContent = "Скопировать ссылку";
                }, 2000);
              });
            }
          });
        }
        listEl.appendChild(li);
      });
    })
    .catch(function () {
      if (statusEl) statusEl.textContent = "Сеть недоступна.";
    });
})();
