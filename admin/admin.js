// Admin staging: edit content.json di browser, lalu ekspor untuk build ulang.
(function () {
  var data = null;
  var status = document.getElementById("status");

  function setStatus(text) { status.textContent = text; }
  function el(id) { return document.getElementById(id); }

  function renderPrices() {
    var tbody = el("price-rows");
    tbody.innerHTML = "";
    data.vehicles.forEach(function (vehicle, vi) {
      vehicle.variants.forEach(function (variant, xi) {
        var tr = document.createElement("tr");
        var tdModel = document.createElement("td");
        tdModel.textContent = xi === 0 ? vehicle.name : "";
        var tdVariant = document.createElement("td");
        tdVariant.textContent = variant.name;
        var tdPrice = document.createElement("td");
        var input = document.createElement("input");
        input.type = "number";
        input.min = "0";
        input.step = "100000";
        input.value = variant.price;
        input.setAttribute("aria-label", "Harga " + vehicle.name + " " + variant.name);
        input.addEventListener("change", function () {
          var value = parseInt(input.value, 10);
          if (!isNaN(value) && value > 0) {
            data.vehicles[vi].variants[xi].price = value;
            setStatus("Harga diperbarui di editor. Unduh content.json untuk menerbitkan.");
          }
        });
        tdPrice.appendChild(input);
        tr.appendChild(tdModel);
        tr.appendChild(tdVariant);
        tr.appendChild(tdPrice);
        tbody.appendChild(tr);
      });
    });
    el("price-date").value = data.site.priceVerifiedDate || "";
  }

  function renderPromos() {
    var list = el("promo-list");
    list.innerHTML = "";
    (data.promotions || []).forEach(function (promo, i) {
      var li = document.createElement("li");
      li.textContent = promo.title + " (" + (promo.startDate || "-") + " s/d " + (promo.endDate || "-") + ") ";
      var btn = document.createElement("button");
      btn.type = "button";
      btn.textContent = "Hapus";
      btn.addEventListener("click", function () {
        data.promotions.splice(i, 1);
        renderPromos();
      });
      li.appendChild(btn);
      list.appendChild(li);
    });
  }

  function render() {
    renderPrices();
    el("set-sales").value = data.site.salesName || "";
    el("set-wa").value = data.site.whatsapp || "";
    el("set-dealer").value = data.site.dealer || "";
    el("set-address").value = data.site.address || "";
    el("hero-title").value = data.hero.title || "";
    el("hero-desc").value = data.hero.description || "";
    el("hero-image").value = data.hero.image || "";
    el("popup-enabled").checked = !!(data.popup && data.popup.enabled);
    el("popup-title").value = (data.popup && data.popup.title) || "";
    el("popup-text").value = (data.popup && data.popup.text) || "";
    el("popup-image").value = (data.popup && data.popup.image) || "";
    renderPromos();
  }

  function collect() {
    data.site.priceVerifiedDate = el("price-date").value || data.site.priceVerifiedDate;
    data.site.salesName = el("set-sales").value;
    data.site.whatsapp = el("set-wa").value.replace(/\D/g, "");
    data.site.dealer = el("set-dealer").value;
    data.site.address = el("set-address").value;
    data.hero.title = el("hero-title").value;
    data.hero.description = el("hero-desc").value;
    data.hero.image = el("hero-image").value;
    data.popup = data.popup || {};
    data.popup.enabled = el("popup-enabled").checked;
    data.popup.title = el("popup-title").value;
    data.popup.text = el("popup-text").value;
    data.popup.image = el("popup-image").value;
  }

  function slugify(text) {
    return text.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
  }

  el("promo-add").addEventListener("click", function () {
    var title = el("promo-title").value.trim();
    if (!title) { setStatus("Judul promo wajib diisi."); return; }
    data.promotions = data.promotions || [];
    data.promotions.push({
      id: "promo-" + Date.now(),
      title: title,
      slug: slugify(title),
      description: el("promo-desc").value.trim(),
      startDate: el("promo-start").value,
      endDate: el("promo-end").value,
      terms: el("promo-terms").value.trim(),
      status: "published"
    });
    el("promo-title").value = "";
    el("promo-desc").value = "";
    el("promo-terms").value = "";
    renderPromos();
    setStatus("Promo ditambahkan di editor. Promo kedaluwarsa otomatis tidak ditampilkan saat build.");
  });

  el("download").addEventListener("click", function () {
    collect();
    var blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url;
    a.download = "content.json";
    a.click();
    URL.revokeObjectURL(url);
    setStatus("content.json diunduh. Ganti data/content.json lalu jalankan python3 build.py.");
  });

  el("import").addEventListener("change", function (event) {
    var file = event.target.files[0];
    if (!file) return;
    file.text().then(function (text) {
      data = JSON.parse(text);
      render();
      setStatus("content.json dimuat ke editor.");
    }).catch(function () { setStatus("File tidak valid."); });
  });

  fetch("content.json")
    .then(function (r) { return r.json(); })
    .then(function (json) { data = json; render(); setStatus("Data dimuat."); })
    .catch(function () { setStatus("Gagal memuat content.json. Gunakan tombol Impor."); });
})();
