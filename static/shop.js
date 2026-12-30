// Telegram Stars do'koni
(() => {
  const box = document.createElement("div");
  box.className = "hidden";
  box.style.cssText = "position:fixed;inset:0;z-index:900;overflow:auto;background:#0b1020;color:#fff;padding:16px";
  document.body.appendChild(box);

  async function open() {
    try {
      const data = await api("/api/shop");
      box.innerHTML = `
        <h2 style="text-align:center">🛒 Do‘kon</h2>
        ${data.packs.map((p) => `<button class="btn btn-primary btn-full" data-pack="${p.id}" style="margin-top:10px">◆ ${p.coins} tanga — ${p.stars} ⭐</button>`).join("")}
        <div class="glass-card" style="padding:14px;margin-top:16px;font-size:13px">
          <b>Kapsuladan tushish ehtimoli</b>
          ${Object.entries(data.odds).map(([r, v]) => `<div>${r}★ — ${v}%</div>`).join("")}
          <div style="font-size:11px;color:#94a3b8;margin-top:8px">5★ har ${data.pity[0]}–${data.pity[1]} ochishda kafolatlanadi. 10 talikda 4★+ kafolat. Olamda biror yulduz darajasi bo‘lmasa, shu olamning istalgan qahramoni tushadi.</div>
        </div>
        <button class="btn btn-ghost btn-full" data-close style="margin-top:12px">✖ Yopish</button>`;
      box.classList.remove("hidden");
    } catch (err) { showToast(err.message); }
  }

  box.onclick = async (e) => {
    if (e.target.closest("[data-close]")) return box.classList.add("hidden");
    const pack = e.target.closest("[data-pack]")?.dataset.pack;
    if (!pack) return;
    if (!tg?.openInvoice) return showToast("Telegram ilovasini yangilang.");
    try {
      const { link } = await api(`/api/shop/invoice/${pack}`, { method: "POST" });
      tg.openInvoice(link, (status) => {
        if (status !== "paid") return;
        showToast("To‘lov qabul qilindi ✅");
        // tangani bot qo'shadi, biroz kutib yangilaymiz
        setTimeout(loadProfile, 2000);
        setTimeout(loadProfile, 7000);
      });
    } catch (err) { showToast(err.message); }
  };

  const pill = document.querySelector(".coin-pill");
  pill.insertAdjacentHTML("beforeend", "<b style='margin-left:6px'>+</b>");
  pill.style.cursor = "pointer";
  pill.onclick = open;
  document.getElementById("btn-home-shop").onclick = open;
})();
