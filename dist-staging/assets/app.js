// ERS Subaru Jakarta - interaksi ringan (tanpa framework)
(function () {
  // Navigasi mobile
  var toggle = document.querySelector(".nav-toggle");
  var nav = document.querySelector(".main-nav");
  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      var open = nav.classList.toggle("open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  // Filter kategori model
  var filterBar = document.querySelector("[data-filter-bar]");
  if (filterBar) {
    var cards = Array.prototype.slice.call(document.querySelectorAll("[data-category]"));
    filterBar.addEventListener("click", function (event) {
      var button = event.target.closest("button[data-filter]");
      if (!button) return;
      var value = button.getAttribute("data-filter");
      filterBar.querySelectorAll("button[data-filter]").forEach(function (b) {
        b.setAttribute("aria-pressed", b === button ? "true" : "false");
      });
      cards.forEach(function (card) {
        card.style.display = value === "semua" || card.getAttribute("data-category") === value ? "" : "none";
      });
    });
  }

  // Komposer pesan WhatsApp (test drive / konsultasi)
  document.querySelectorAll("form[data-wa-form]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      var number = form.getAttribute("data-wa-number");
      var model = (form.querySelector("[name=model]") || {}).value || "";
      var date = (form.querySelector("[name=date]") || {}).value || "";
      var name = (form.querySelector("[name=name]") || {}).value || "";
      var kind = form.getAttribute("data-wa-kind") || "konsultasi";
      var message;
      if (kind === "test-drive") {
        message = "Halo Mas Erik, saya ingin mengajukan test drive Subaru" +
          (model ? " " + model : "") +
          (date ? " pada tanggal " + date : "") +
          ". Mohon konfirmasi ketersediaan jadwalnya. Terima kasih.";
      } else {
        message = "Halo Mas Erik, saya ingin mengetahui informasi harga dan promo Subaru" +
          (model ? " " + model : "") + ". Mohon informasinya. Terima kasih.";
      }
      if (name) message += " Nama saya " + name + ".";
      window.open("https://wa.me/" + number + "?text=" + encodeURIComponent(message), "_blank", "noopener");
    });
  });

  // Popup event (sekali per sesi, dapat ditutup dengan tombol X, klik luar, atau Esc)
  var popupData = document.getElementById("popup-data");
  if (popupData) {
    try {
      var cfg = JSON.parse(popupData.textContent);
      if (cfg.enabled && !sessionStorage.getItem("ers-popup-seen")) {
        var backdrop = document.createElement("div");
        backdrop.className = "popup-backdrop";
        backdrop.setAttribute("role", "dialog");
        backdrop.setAttribute("aria-modal", "true");
        var box = document.createElement("div");
        box.className = "popup";
        var close = document.createElement("button");
        close.className = "popup-close";
        close.type = "button";
        close.setAttribute("aria-label", "Tutup popup");
        close.textContent = "×";
        box.appendChild(close);
        if (cfg.image) {
          box.classList.add("image-only");
          var imageLink = document.createElement("a");
          imageLink.className = "popup-image-link";
          imageLink.href = cfg.ctaHref;
          imageLink.target = "_blank";
          imageLink.rel = "noopener";
          imageLink.setAttribute("aria-label", (cfg.ctaLabel || "Chat WhatsApp") + (cfg.title ? ": " + cfg.title : ""));
          var img = document.createElement("img");
          img.src = cfg.image;
          img.alt = cfg.title || "Info Subaru";
          imageLink.appendChild(img);
          box.appendChild(imageLink);
        } else {
          var h = document.createElement("h2");
          h.textContent = cfg.title || "";
          box.appendChild(h);
          var p = document.createElement("p");
          p.textContent = cfg.text || "";
          box.appendChild(p);
          var cta = document.createElement("a");
          cta.className = "btn wa";
          cta.href = cfg.ctaHref;
          cta.target = "_blank";
          cta.rel = "noopener";
          cta.textContent = cfg.ctaLabel || "Chat WhatsApp";
          box.appendChild(cta);
        }
        backdrop.appendChild(box);
        document.body.appendChild(backdrop);
        sessionStorage.setItem("ers-popup-seen", "1");
        function dismiss() { backdrop.remove(); }
        close.addEventListener("click", dismiss);
        backdrop.addEventListener("click", function (e) { if (e.target === backdrop) dismiss(); });
        document.addEventListener("keydown", function (e) { if (e.key === "Escape") dismiss(); });
        close.focus();
      }
    } catch (e) { /* popup bersifat opsional */ }
  }
})();
