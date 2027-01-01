// Champ de recherche d'adresse : Base Adresse Nationale, service public de l'IGN (data.geopf.fr), sans clé.
// Seul le texte tapé est envoyé, et seulement quand on tape.
const SERVICE = 'https://data.geopf.fr/geocodage/search', ICI = /^(6938\d|69266|69123)$/; // Lyon et Villeurbanne
export async function chercher(texte, signal) {
  const q = new URLSearchParams({ q: texte, limit: '12', lat: '45.76', lon: '4.84', autocomplete: '1' });
  const r = await fetch(`${SERVICE}?${q}`, { signal, referrerPolicy: 'no-referrer' }); if (!r.ok) throw new Error(r.status);
  return (await r.json()).features.filter((f) => ICI.test(f.properties.citycode)).slice(0, 5)
    .map((f) => ({ nom: f.properties.name, detail: f.properties.district ?? f.properties.city, lon: f.geometry.coordinates[0], lat: f.geometry.coordinates[1] }));
}
let numero = 0;
export function champAdresse(hote, choisi) {
  const id = `adr${++numero}`;
  hote.innerHTML = `<label for="${id}">Adresse à Lyon ou Villeurbanne</label><input id="${id}" type="text" autocomplete="off" spellcheck="false" placeholder="12 rue Mercière" role="combobox" aria-expanded="false" aria-controls="${id}l" aria-autocomplete="list"><ul id="${id}l" role="listbox" hidden></ul><p class="note" role="status"></p>`;
  const champ = hote.querySelector('input'), liste = hote.querySelector('ul'), note = hote.querySelector('.note');
  let res = [], actif = -1, minuteur, abandon;
  const fermer = () => { liste.hidden = true; champ.setAttribute('aria-expanded', 'false'); actif = -1; };
  const marquer = () => { [...liste.children].forEach((l, i) => l.setAttribute('aria-selected', i === actif)); champ.setAttribute('aria-activedescendant', actif >= 0 ? `${id}-${actif}` : ''); };
  const prendre = (i) => { const a = res[i]; if (!a) return; champ.value = `${a.nom}, ${a.detail}`; fermer(); note.textContent = ''; choisi(a); };
  const lancer = async () => {
    const t = champ.value.trim(); abandon?.abort(); if (t.length < 3) { fermer(); note.textContent = ''; return; }
    abandon = new AbortController();
    try {
      res = await chercher(t, abandon.signal); actif = res.length ? 0 : -1;
      liste.replaceChildren(...res.map((a, i) => { const l = document.createElement('li'), d = document.createElement('span'); l.id = `${id}-${i}`; l.setAttribute('role', 'option'); l.textContent = a.nom; d.textContent = a.detail; l.append(d); l.onpointerdown = (e) => { e.preventDefault(); prendre(i); }; return l; }));
      liste.hidden = !res.length; champ.setAttribute('aria-expanded', String(!!res.length)); marquer(); note.textContent = res.length ? '' : 'Aucune adresse de Lyon ou Villeurbanne ne correspond.';
    } catch (e) { if (e.name !== 'AbortError') { fermer(); note.textContent = "La recherche d'adresse ne répond pas. Réessaie dans un instant."; } }
  };
  champ.oninput = () => { choisi(null); clearTimeout(minuteur); minuteur = setTimeout(lancer, 280); };
  champ.onblur = fermer;
  champ.onkeydown = (e) => {
    if (liste.hidden) return;
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { actif = (actif + (e.key === 'ArrowDown' ? 1 : -1) + res.length) % res.length; marquer(); e.preventDefault(); }
    else if (e.key === 'Enter') { prendre(actif); e.preventDefault(); e.stopPropagation(); }
    else if (e.key === 'Escape') { fermer(); e.stopPropagation(); }
  };
  return { champ, vider() { champ.value = ''; note.textContent = ''; res = []; fermer(); } };
}
