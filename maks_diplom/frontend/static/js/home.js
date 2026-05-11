(function () {
  var modal = document.querySelector('[data-modal="event"]');
  if (!modal) return;

  var backdrop = modal.querySelector(".modal__backdrop");
  var closeBtns = modal.querySelectorAll("[data-close-modal]");
  var titleEl = document.getElementById("modal-event-title");
  var metaEl = document.getElementById("modal-event-meta");
  var orgEl = document.getElementById("modal-event-org");
  var locEl = document.getElementById("modal-event-location");
  var bodyEl = document.getElementById("modal-event-body");
  var detailsWrap = document.getElementById("modal-sec-details-wrap");
  var detailsEl = document.getElementById("modal-event-details");
  var programWrap = document.getElementById("modal-sec-program-wrap");
  var programEl = document.getElementById("modal-event-program");
  var venueWrap = document.getElementById("modal-sec-venue-wrap");
  var venueEl = document.getElementById("modal-event-venue");
  var pageLink = document.getElementById("modal-page-link");
  var regBtn = document.getElementById("modal-register-btn");
  var regStatus = document.getElementById("modal-register-status");
  var copyBtn = document.getElementById("modal-copy-link");
  var icalLink = document.getElementById("modal-ical-link");

  function esc(s) {
    var d = document.createElement("div");
    d.textContent = s == null ? "" : String(s);
    return d.innerHTML;
  }

  function nl2p(text) {
    if (!text) return "";
    return text.split("\n").map(function (line) {
      return "<p>" + esc(line) + "</p>";
    }).join("");
  }

  function setVisible(wrap, el, text) {
    if (!text || !String(text).trim()) {
      wrap.hidden = true;
      el.innerHTML = "";
      return;
    }
    wrap.hidden = false;
    el.innerHTML = nl2p(text);
  }

  function openModal() {
    modal.hidden = false;
    document.body.classList.add("modal-open");
    var focusable = modal.querySelector(".modal__close");
    if (focusable) focusable.focus();
  }

  function closeModal() {
    modal.hidden = true;
    document.body.classList.remove("modal-open");
    if (regStatus) {
      regStatus.textContent = "";
      regStatus.hidden = true;
    }
  }

  closeBtns.forEach(function (b) {
    b.addEventListener("click", closeModal);
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && !modal.hidden) closeModal();
  });

  function fillFromEvent(ev) {
    titleEl.textContent = ev.title || "";
    var start = ev.start_at ? new Date(ev.start_at) : null;
    metaEl.textContent = start
      ? start.toLocaleString("ru-RU", {
          day: "2-digit",
          month: "long",
          year: "numeric",
          hour: "2-digit",
          minute: "2-digit",
        })
      : "";
    if (ev.organization && ev.organization.name) {
      orgEl.textContent = "Ведут встречу: " + ev.organization.name;
      orgEl.hidden = false;
    } else {
      orgEl.textContent = "";
      orgEl.hidden = true;
    }
    locEl.textContent = ev.location || "";
    bodyEl.innerHTML = nl2p(ev.description || "");
    setVisible(detailsWrap, detailsEl, ev.details);
    setVisible(programWrap, programEl, ev.program);
    setVisible(venueWrap, venueEl, ev.venue_info);
    pageLink.href = "/events/" + encodeURIComponent(ev.slug);
    if (copyBtn) {
      copyBtn.dataset.shareUrl = window.location.origin + "/events/" + encodeURIComponent(ev.slug);
    }
    if (icalLink) {
      icalLink.href = "/api/events/ical/" + encodeURIComponent(ev.slug);
    }

    if (regBtn) {
      regBtn.dataset.registerFor = ev.slug;
      regBtn.disabled = false;
    }
  }

  document.querySelector("[data-list=\"events-preview\"]")?.addEventListener("click", function (e) {
    var t = e.target.closest("[data-open-event]");
    if (!t) return;
    var slug = t.getAttribute("data-event-slug");
    if (!slug) return;
    openModal();
    titleEl.textContent = "Секунду, открываем…";
    bodyEl.innerHTML = "";
    detailsWrap.hidden = true;
    programWrap.hidden = true;
    venueWrap.hidden = true;
    if (regBtn) {
      regBtn.disabled = true;
      regBtn.dataset.registerFor = "";
    }

    fetch("/api/events/" + encodeURIComponent(slug))
      .then(function (r) {
        if (!r.ok) throw new Error("404");
        return r.json();
      })
      .then(fillFromEvent)
      .catch(function () {
        titleEl.textContent = "Что-то пошло не так";
        bodyEl.innerHTML = "<p>Не получилось подтянуть карточку — откройте событие отдельной страницей снизу.</p>";
      });
  });

  if (copyBtn) {
    copyBtn.addEventListener("click", function () {
      var u = copyBtn.dataset.shareUrl || "";
      if (!u || !navigator.clipboard || !navigator.clipboard.writeText) return;
      navigator.clipboard.writeText(u).then(function () {
        var prev = copyBtn.textContent;
        copyBtn.textContent = "Скопировано!";
        setTimeout(function () {
          copyBtn.textContent = prev;
        }, 1800);
      });
    });
  }

  if (regBtn) {
    regBtn.addEventListener("click", function () {
      var slug = regBtn.dataset.registerFor;
      if (!slug) return;
      regBtn.disabled = true;
      if (regStatus) {
        regStatus.hidden = false;
        regStatus.textContent = "Отправляем запись…";
      }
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
          if (regStatus) {
            regStatus.textContent = res.body.message || JSON.stringify(res.body);
            regStatus.setAttribute("data-state", res.ok ? "ok" : "error");
          }
        })
        .catch(function () {
          if (regStatus) regStatus.textContent = "Ошибка сети";
        })
        .finally(function () {
          regBtn.disabled = false;
        });
    });
  }
})();
