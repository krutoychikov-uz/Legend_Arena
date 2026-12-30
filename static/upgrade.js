// Karta oynasiga "Kuchaytirish" tugmasi
(() => {
  const original = window.openCardModal;
  window.openCardModal = (card, info = null) => {
    original(card, info);
    const stats = document.querySelector("#modal-content .card-stats-row");
    if (!stats) return;
    const max = card.card_level >= 10;
    const cost = 30 * card.hero.rarity * card.card_level;
    const btn = document.createElement("button");
    btn.className = "btn btn-primary btn-full";
    btn.style.marginBottom = "10px";
    btn.textContent = max ? "Maksimal daraja (10)" : `⬆️ Kuchaytirish: ${card.card_level} → ${card.card_level + 1} • ${cost} tanga`;
    btn.disabled = max;
    btn.onclick = async () => {
      btn.disabled = true;
      try {
        await api(`/api/cards/${card.card_id}/upgrade`, { method: "POST" });
        await Promise.all([loadProfile(), loadCollection()]);
        showToast("Karta kuchaytirildi!");
        const fresh = state.collection.find((c) => c.card_id === card.card_id);
        if (fresh) window.openCardModal(fresh);
      } catch (err) {
        showToast(err.message);
        btn.disabled = false;
      }
    };
    stats.after(btn);
  };
})();
