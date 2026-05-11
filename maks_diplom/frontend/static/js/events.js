(function () {
  var form = document.querySelector('[data-component="event-filters"]');
  var list = document.getElementById("events-list");
  var statusEl = document.getElementById("events-status");
  var categorySelect = document.querySelector('[data-filter="category"]');
  var resetBtn = document.querySelector('[data-action="reset-filters"]');

  if (!form || !list || !categorySelect) return;

  function setStatus(text, state) {
    if (!statusEl) return;
    statusEl.textContent = text;
    statusEl.removeAttribute("data-state");
    if (state) statusEl.setAttribute("data-state", state);
  }

  function esc(s) {
    var d = document.createElement("div");
    d.textContent = s;
    return d.innerHTML;
  }

  function renderEvents(items) {
    list.innerHTML = "";
    if (!items.length) {
      list.innerHTML = "<li><p>Пока пусто — попробуйте другие слова или снимите фильтр настроения.</p></li>";
      return;
    }
    items.forEach(function (ev) {
      var li = document.createElement("li");
      var cat = ev.category;
      var org = ev.organization;
      var badge =
        cat && cat.slug
          ? '<span class="card__badge" data-category="' +
            esc(cat.slug) +
            '">' +
            esc(cat.name) +
            "</span>"
          : "";
      var orgLine =
        org && org.name
          ? '<p class="card__organizer">Ведут встречу: <strong>' + esc(org.name) + "</strong></p>"
          : "";
      var cnt = typeof ev.registration_count === "number" ? ev.registration_count : 0;
      var interestLine =
        cnt > 0
          ? '<p class="card__note">' + esc(String(cnt)) + " в списке гостей</p>"
          : "";
      var start = ev.start_at ? new Date(ev.start_at) : null;
      var timeStr = start
        ? start.toLocaleString("ru-RU", {
            day: "2-digit",
            month: "2-digit",
            year: "numeric",
            hour: "2-digit",
            minute: "2-digit",
          })
        : "";
      li.innerHTML =
        '<article class="card" data-event-id="' +
        esc(String(ev.id)) +
        '">' +
        '<header class="card__head">' +
        '<p class="card__meta">' +
        "<time>" +
        esc(timeStr) +
        "</time> " +
        badge +
        "</p>" +
        '<h2 class="card__title"><a href="/events/' +
        encodeURIComponent(ev.slug) +
        '">' +
        esc(ev.title) +
        "</a></h2>" +
        orgLine +
        interestLine +
        "</header>" +
        '<p class="card__excerpt">' +
        esc((ev.description || "").slice(0, 160)) +
        ((ev.description || "").length > 160 ? "…" : "") +
        "</p>" +
        '<p class="card__location">' +
        esc(ev.location || "") +
        "</p>" +
        "</article>";
      list.appendChild(li);
    });
  }

  function loadQuery(params) {
    var qs = new URLSearchParams(params).toString();
    var url = "/api/events" + (qs ? "?" + qs : "");
    setStatus("Загрузка…");
    fetch(url)
      .then(function (r) {
        if (!r.ok) throw new Error("Ошибка сети");
        return r.json();
      })
      .then(function (data) {
        renderEvents(data);
        setStatus("Найдено: " + data.length, "ok");
      })
      .catch(function () {
        setStatus("Не удалось загрузить каталог.", "error");
      });
  }

  fetch("/api/categories")
    .then(function (r) {
      return r.json();
    })
    .then(function (cats) {
      cats.forEach(function (c) {
        var opt = document.createElement("option");
        opt.value = c.slug;
        opt.textContent = c.name;
        categorySelect.appendChild(opt);
      });
    })
    .catch(function () {});

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var q = form.querySelector('[data-filter="q"]').value.trim();
    var cat = categorySelect.value;
    var params = {};
    if (q) params.q = q;
    if (cat) params.category_slug = cat;
    loadQuery(params);
  });

  if (resetBtn) {
    resetBtn.addEventListener("click", function () {
      form.reset();
      loadQuery({});
    });
  }

  loadQuery({});
})();
