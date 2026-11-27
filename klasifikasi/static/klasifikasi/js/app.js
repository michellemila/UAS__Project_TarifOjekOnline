/* TarifOjol: slider form + asisten AI (widget & halaman penuh). */
(function () {
  "use strict";

  /* ---------- pilihan cepat (select) <-> kolom angka ---------- */
  document.querySelectorAll("select[data-preset]").forEach(function (sel) {
    var angka = document.getElementById(sel.getAttribute("data-preset"));
    if (!angka) return;
    function cocokkan() {
      var v = parseFloat(angka.value), ada = "";
      Array.prototype.forEach.call(sel.options, function (o) {
        if (o.value !== "" && parseFloat(o.value) === v) ada = o.value;
      });
      sel.value = ada;
    }
    sel.addEventListener("change", function () {
      if (sel.value !== "") { angka.value = sel.value; } else { angka.focus(); angka.select(); }
    });
    angka.addEventListener("input", cocokkan);
    angka.addEventListener("change", cocokkan);
    cocokkan();
  });

  document.querySelectorAll("[data-contoh]").forEach(function (t) {
    t.addEventListener("click", function () {
      var j = document.getElementById("id_jarak_km"), r = document.getElementById("id_rating_driver");
      if (j) { j.value = t.getAttribute("data-jarak"); j.dispatchEvent(new Event("input")); }
      if (r) { r.value = t.getAttribute("data-rating"); r.dispatchEvent(new Event("input")); }
    });
  });

  var hasil = document.getElementById("hasil");
  if (hasil && hasil.querySelector(".hasil__kategori") && window.matchMedia("(max-width: 1100px)").matches) {
    hasil.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  /* ---------- asisten AI ---------- */
  function csrf() {
    var m = document.querySelector('meta[name="csrf-token"]');
    return m ? m.getAttribute("content") : "";
  }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function md(s) { return esc(s).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/\n/g, "<br>"); }

  function kartuHtml(k) {
    var baris = k.peluang.map(function (p) {
      return '<div class="mini__row"><span>' + esc(p.nama) + '</span><div class="bar__track"><div class="bar__fill ' +
        esc(p.css) + '" style="width:' + p.nilai + '%"></div></div><span>' + p.nilai + "%</span></div>";
    }).join("");
    return '<div class="mini ' + esc(k.css) + '"><div class="mini__kat">' + esc(k.kategori) + "</div>" +
      '<small>' + esc(k.jarak) + " km · rating " + esc(k.rating) + " · yakin " + k.keyakinan + "%</small>" + baris + "</div>";
  }

  function initChat(root) {
    var log = root.querySelector("[data-log]");
    var form = root.querySelector("[data-form]");
    var input = form.querySelector("input");
    var tombol = form.querySelector("button");
    var chips = root.querySelector("[data-chips]");
    var url = root.getAttribute("data-url");
    log.scrollTop = log.scrollHeight;

    function tambah(kelas, html) {
      var el = document.createElement("div");
      el.className = "msg " + kelas;
      el.innerHTML = html;
      log.appendChild(el);
      log.scrollTop = log.scrollHeight;
      return el;
    }
    function isiChips(daftar) {
      if (!chips) return;
      chips.innerHTML = "";
      daftar.forEach(function (t) {
        var b = document.createElement("button");
        b.type = "button"; b.className = "chip"; b.textContent = t;
        b.addEventListener("click", function () { kirim(t); });
        chips.appendChild(b);
      });
    }

    function kirim(teks) {
      teks = (teks || "").trim();
      if (!teks) return;
      tambah("msg--user", esc(teks));
      input.value = "";
      tombol.disabled = true;
      var ketik = tambah("msg--bot msg--typing", "Sedang mengetik...");
      fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
        body: JSON.stringify({ pesan: teks }),
      })
        .then(function (r) { return r.json(); })
        .then(function (d) {
          ketik.classList.remove("msg--typing");
          ketik.innerHTML = d.galat ? esc(d.galat) : md(d.jawaban) + (d.kartu ? kartuHtml(d.kartu) : "");
          log.scrollTop = log.scrollHeight;
          if (d.saran && d.saran.length) isiChips(d.saran);
        })
        .catch(function () {
          ketik.classList.remove("msg--typing");
          ketik.textContent = "Maaf, koneksi ke server terputus. Coba lagi sebentar.";
        })
        .finally(function () { tombol.disabled = false; input.focus(); });
    }

    form.addEventListener("submit", function (e) { e.preventDefault(); kirim(input.value); });
    root.querySelectorAll("[data-saran]").forEach(function (b) {
      b.addEventListener("click", function () { kirim(b.textContent); });
    });
  }

  document.querySelectorAll("[data-chat]").forEach(initChat);

  var panel = document.getElementById("panel-chat");
  document.querySelectorAll("[data-tanya]").forEach(function (t) {
    t.addEventListener("click", function () {
      if (!panel) return;
      panel.classList.add("open");
      var f = panel.querySelector("[data-form]"), i = f.querySelector("input");
      i.value = t.getAttribute("data-tanya");
      f.dispatchEvent(new Event("submit", { cancelable: true }));
    });
  });
  document.querySelectorAll("[data-chat-toggle]").forEach(function (t) {
    t.addEventListener("click", function () {
      if (!panel) return;
      var buka = !panel.classList.contains("open");
      panel.classList.toggle("open", buka);
      document.querySelectorAll(".fab").forEach(function (f) { f.setAttribute("aria-expanded", buka); });
      if (buka) { var i = panel.querySelector("input"); if (i) i.focus(); }
    });
  });
})();
