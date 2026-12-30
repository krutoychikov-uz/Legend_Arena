// Original futuristic anime-crest SVG generator (100% original procedural art)
window.LegendArt = {
  elementSymbol(element) {
    const map = {
      Volt: "⚡",
      Geo: "🛡️",
      Aero: "🌪️",
      Prism: "🔷",
      Pyro: "🔥",
      Cryo: "❄️",
      Void: "🌑",
      Solar: "☀️",
    };
    return map[element] || "✦";
  },

  stars(count) {
    return "★".repeat(count);
  },

  renderHeroSVG(hero) {
const imageByHero = {
  iron_sentinel: "/static/images/heroes/bora.jpg",
  pulse_scout: "/static/images/heroes/rin.jpg",
  aegis_knight: "/static/images/heroes/taro.jpg",
  astral_empress: "/static/images/heroes/lyra.jpg",
  void_sovereign: "/static/images/heroes/vaelor.jpg",
  celestial_nova: "/static/images/heroes/akira.jpg",
  titan_vanguard: "/static/images/heroes/magnus.jpg",
  desert_emperor: "/static/images/heroes/azar.jpg",
  eternal_frost: "/static/images/heroes/eira.jpg",
  heaven_sovereign: "/static/images/heroes/seraph.jpg",
  chrono_blade: "/static/images/heroes/raiden.jpg",
  thunder_lancer: "/static/images/heroes/bront.jpg",
  halo_archer: "/static/images/heroes/celia.jpg",
  ice_colossus: "/static/images/heroes/borin.jpg",
  inferno_beast: "/static/images/heroes/gorak.jpg",
  phoenix_maiden: "/static/images/heroes/humo.jpg",
  sky_warden: "/static/images/heroes/orion.jpg",
  tempest_lord: "/static/images/heroes/kairo.jpg",
  forest_queen: "/static/images/heroes/elaria.jpg",
  snow_guard: "/static/images/heroes/ulva.jpg",
  moss_sprite: "/static/images/heroes/momo.jpg",
  leaf_scout: "/static/images/heroes/faelin.jpg",
};

const image = imageByHero[hero.code];

if (image) {
  return `
    <div class="card-art hero-portrait">
      <img src="${image}" alt="${hero.name}">
    </div>
  `;
}
const uid = Math.random().toString(36).slice(2, 7);
    const color = hero.accent_color || "#38bdf8";
    const symbol = this.elementSymbol(hero.element);
    const initials = hero.name.slice(0, 2).toUpperCase();

    return `
      <div class="card-art" style="background: radial-gradient(circle at 50% 35%, ${color}44, rgba(8,7,20,0.92)); border: 1px solid ${color}55;">
        <svg viewBox="0 0 120 80" width="100%" height="100%" aria-hidden="true">
          <defs>
            <linearGradient id="g-${hero.code}-${uid}" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="${color}" stop-opacity="0.9"/>
              <stop offset="100%" stop-color="#8b5cf6" stop-opacity="0.7"/>
            </linearGradient>
          </defs>
          <polygon points="60,6 98,28 84,72 36,72 22,28" fill="none" stroke="url(#g-${hero.code}-${uid})" stroke-width="2.2"/>
          <circle cx="60" cy="40" r="22" fill="${color}22" stroke="${color}" stroke-width="1.5"/>
          <text x="60" y="45" text-anchor="middle" fill="#ffffff" font-size="16" font-weight="800" font-family="sans-serif">${initials}</text>
          <text x="98" y="20" text-anchor="end" font-size="13">${symbol}</text>
        </svg>
      </div>
    `;
  },
};
