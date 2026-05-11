(function () {
  var orgSelect = document.getElementById("cabinet-org-select");
  var orgEmpty = document.getElementById("cabinet-org-empty");
  var listEl = document.getElementById("cabinet-events-list");
  var listEmpty = document.getElementById("cabinet-events-empty");
  var form = document.getElementById("cabinet-event-form");
  var catSelect = document.getElementById("cabinet-category");
  var statusEl = document.getElementById("cabinet-form-status");
  var hiddenId = document.getElementById("cabinet-event-id");
  var submitBtn = document.getElementById("cabinet-submit-btn");
  var cancelBtn = document.getElementById("cabinet-cancel-edit");

  if (!orgSelect || !form || !catSelect) return;

  function esc(s) {
    var d = document.createElement("div");
    d.textContent = s == null ? "" : String(s);
    return d.innerHTML;
  }

  function currentOrgId() {
    var v = orgSelect.value;
    return v ? parseInt(v, 10) : 0;
  }

  function setStatus(text, state) {
    if (!statusEl) return;
    statusEl.textContent = text;
    statusEl.removeAttribute("data-state");
    if (state) statusEl.setAttribute("data-state", state);
  }

  function resetForm() {
    form.reset();
    hiddenId.value = "";
    submitBtn.textContent = "Создать событие";
    if (cancelBtn) cancelBtn.hidden = true;
    form.setAttribute("data-mode", "create");
  }

  function loadOrgs() {
    return fetch("/api/organizations/mine", { credentials: "same-origin" })
      .then(function (r) {
        return r.json();
      })
      .then(function (orgs) {
        orgSelect.innerHTML = "";
        if (!orgs.length) {
          if (orgEmpty) orgEmpty.hidden = false;
          return;
        }
        if (orgEmpty) orgEmpty.hidden = true;
        orgs.forEach(function (o) {
          var opt = document.createElement("option");
          opt.value = String(o.id);
          opt.textContent = o.name;
          orgSelect.appendChild(opt);
        });
      });
  }

  function renderEvents(items) {
    if (!listEl) return;
    listEl.innerHTML = "";
    if (!items.length) {
      if (listEmpty) listEmpty.hidden = false;
      return;
    }
    if (listEmpty) listEmpty.hidden = true;
    items.forEach(function (ev) {
      var li = document.createElement("li");
      li.className = "cabinet-events__item";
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
      var cnt =
        typeof ev.registration_count === "number" ? ev.registration_count : 0;
      var guestLabel =
        cnt === 0
          ? "Пока нет записей"
          : cnt === 1
            ? "1 человек записался"
            : cnt + " человек записались";
      li.innerHTML =
        '<article class="cabinet-events__card" data-event-row="' +
        esc(String(ev.id)) +
        '">' +
        "<header><h3>" +
        esc(ev.title) +
        "</h3><p class=\"cabinet-events__meta\">" +
        esc(timeStr) +
        "</p></header>" +
        "<p class=\"cabinet-events__guests\">" +
        esc(guestLabel) +
        "</p>" +
        "<p class=\"cabinet-events__slug\">/" +
        esc(ev.slug) +
        "</p>" +
        "<p class=\"cabinet-events__actions\">" +
        "<button type=\"button\" class=\"button button--ghost\" data-action=\"guests\">Список гостей</button> " +
        "<button type=\"button\" class=\"button button--ghost\" data-action=\"edit\">Редактировать</button> " +
        "<button type=\"button\" class=\"button button--ghost\" data-action=\"delete\">Удалить</button>" +
        "</p></article>";
      li.querySelector("[data-action=\"guests\"]").addEventListener("click", function () {
        window.location.href =
          "/api/events/by-id/" + encodeURIComponent(String(ev.id)) + "/registrations?format=csv";
      });
      li.querySelector("[data-action=\"edit\"]").addEventListener("click", function () {
        startEdit(ev);
      });
      li.querySelector("[data-action=\"delete\"]").addEventListener("click", function () {
        if (!confirm("Удалить мероприятие «" + ev.title + "»?")) return;
        fetch("/api/events/by-id/" + encodeURIComponent(String(ev.id)), {
          method: "DELETE",
          credentials: "same-origin",
        })
          .then(function (r) {
            if (r.ok) loadEvents();
            else r.json().then(function (b) {
              alert(JSON.stringify(b.detail || b));
            });
          })
          .catch(function () {
            alert("Сеть");
          });
      });
      listEl.appendChild(li);
    });
  }

  function loadEvents() {
    var oid = currentOrgId();
    if (!oid) {
      if (listEl) listEl.innerHTML = "";
      if (listEmpty) listEmpty.hidden = false;
      return;
    }
    fetch("/api/events?organization_id=" + oid, { credentials: "same-origin" })
      .then(function (r) {
        return r.json();
      })
      .then(renderEvents)
      .catch(function () {
        setStatus("Не удалось загрузить список.", "error");
      });
  }

  function toLocalInputValue(iso) {
    if (!iso) return "";
    var d = new Date(iso);
    var pad = function (n) {
      return (n < 10 ? "0" : "") + n;
    };
    return (
      d.getFullYear() +
      "-" +
      pad(d.getMonth() + 1) +
      "-" +
      pad(d.getDate()) +
      "T" +
      pad(d.getHours()) +
      ":" +
      pad(d.getMinutes())
    );
  }

  function startEdit(ev) {
    hiddenId.value = String(ev.id);
    form.querySelector("[name=\"title\"]").value = ev.title || "";
    form.querySelector("[name=\"slug\"]").value = ev.slug || "";
    form.querySelector("[name=\"description\"]").value = ev.description || "";
    form.querySelector("[name=\"details\"]").value = ev.details || "";
    form.querySelector("[name=\"program\"]").value = ev.program || "";
    form.querySelector("[name=\"venue_info\"]").value = ev.venue_info || "";
    form.querySelector("[name=\"location\"]").value = ev.location || "";
    form.querySelector("[name=\"contact_email\"]").value = ev.contact_email || "";
    form.querySelector("[name=\"start_at\"]").value = toLocalInputValue(ev.start_at);
    catSelect.value = String(ev.category_id);
    submitBtn.textContent = "Обновить анонс";
    if (cancelBtn) cancelBtn.hidden = false;
    form.setAttribute("data-mode", "edit");
    form.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  if (cancelBtn) {
    cancelBtn.addEventListener("click", function () {
      resetForm();
    });
  }

  fetch("/api/categories")
    .then(function (r) {
      return r.json();
    })
    .then(function (cats) {
      cats.forEach(function (c) {
        var opt = document.createElement("option");
        opt.value = String(c.id);
        opt.textContent = c.name;
        catSelect.appendChild(opt);
      });
    })
    .catch(function () {});

  orgSelect.addEventListener("change", loadEvents);

  loadOrgs().then(loadEvents);

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var oid = currentOrgId();
    if (!oid) {
      setStatus("Выберите или создайте организацию.", "error");
      return;
    }
    var fd = new FormData(form);
    var mode = form.getAttribute("data-mode") || "create";
    var startLocal = fd.get("start_at");
    var startIso = startLocal ? new Date(startLocal).toISOString() : "";

    var payload = {
      title: fd.get("title"),
      slug: fd.get("slug"),
      description: fd.get("description"),
      location: fd.get("location"),
      start_at: startIso,
      category_id: parseInt(String(fd.get("category_id")), 10),
      organization_id: oid,
    };
    var det = (fd.get("details") || "").toString().trim();
    var prog = (fd.get("program") || "").toString().trim();
    var ven = (fd.get("venue_info") || "").toString().trim();
    var em = (fd.get("contact_email") || "").toString().trim();
    if (det) payload.details = det;
    if (prog) payload.program = prog;
    if (ven) payload.venue_info = ven;
    if (em) payload.contact_email = em;

    setStatus("Отправка…");

    if (mode === "edit" && hiddenId.value) {
      var eid = hiddenId.value;
      var patch = {
        title: payload.title,
        description: payload.description,
        location: payload.location,
        start_at: payload.start_at,
        category_id: payload.category_id,
        slug: payload.slug,
      };
      if (det) patch.details = det;
      if (prog) patch.program = prog;
      if (ven) patch.venue_info = ven;
      patch.contact_email = em || null;

      fetch("/api/events/by-id/" + encodeURIComponent(eid), {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        credentials: "same-origin",
        body: JSON.stringify(patch),
      })
        .then(function (r) {
          return r.json().then(function (body) {
            return { ok: r.ok, body: body };
          });
        })
        .then(function (res) {
          if (res.ok) {
            setStatus("Сохранено.", "ok");
            resetForm();
            loadEvents();
          } else {
            setStatus(JSON.stringify(res.body.detail || res.body), "error");
          }
        })
        .catch(function () {
          setStatus("Сеть недоступна.", "error");
        });
      return;
    }

    fetch("/api/events", {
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
          setStatus("Создано: " + (res.body.title || ""), "ok");
          resetForm();
          loadEvents();
        } else {
          setStatus(JSON.stringify(res.body.detail || res.body), "error");
        }
      })
      .catch(function () {
        setStatus("Сеть недоступна.", "error");
      });
  });
})();
