// Arena oynasida olam bosslari ro'yxati
(() => {
  const originalTiers = window.loadTiers;

  async function renderBosses() {
    const view = document.getElementById("arena-battle-view");
    if (!view) return;
    let box = document.getElementById("boss-list");
    if (!box) {
      box = document.createElement("div");
      box.id = "boss-list";
      view.prepend(box);
    }
    try {
      const list = await api("/api/arena/live/bosses");
      box.innerHTML = `<div class="section-header"><h2>👑 Olam bosslari</h2></div>` + list.map((b) => `
        <div class="glass-card tier-card" style="margin-bottom:10px">
          <div class="tier-head">
            <h3>${LegendArt.elementSymbol(b.element)} ${b.name}</h3>
            <span class="tier-pwr">${b.world}</span>
          </div>
          <img src="/static/images/enemies/${b.name.toLowerCase().replace(/[^a-z0-9]+/g, "_")}.jpg" alt="" onerror="this.remove()"
               style="width:100%;height:160px;object-fit:cover;object-position:50% 20%;border-radius:12px;margin:8px 0${b.unlocked ? "" : ";filter:grayscale(1) brightness(.5)"}">
          <div class="tier-enemies">${b.done_today ? "Bugungi mukofot olingan ✅" : `${b.beaten ? "Kunlik" : "Birinchi g‘alaba"}: <strong>+${b.reward} ◆</strong>`}</div>
          <button class="btn btn-primary btn-full" data-boss="${b.code}" ${b.unlocked ? "" : "disabled"}>
            ${b.unlocked ? "⚔️ Bossga qarshi" : "🔒 Avval olamni oching"}
          </button>
        </div>`).join("");
      box.querySelectorAll("[data-boss]").forEach((btn) => {
        btn.onclick = () => runAutomatedBattle(btn.dataset.boss);
      });
    } catch (err) {
      showToast(err.message);
    }
  }

  window.loadTiers = async () => {
    await originalTiers();
    await renderBosses();
  };
})();
