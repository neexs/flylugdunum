// Réglages d'ambiance. Couleurs en 0..1 ; le passage de l'une à l'autre se fait en fondu.
// nuit : lampes et fenêtres allumées ; mouille : sol trempé et reflets ; pluie : bruine visible.
export const AMBIANCES = [
  {
    nom: 'Plein jour', azimut: 195, elevation: 50,
    horizon: [0.72, 0.82, 0.90], horizonOppose: [0.72, 0.82, 0.90], milieu: [0.42, 0.62, 0.86], zenith: [0.17, 0.36, 0.68],
    lueur: [1.0, 0.86, 0.66], halo: 1, disque: 1,
    lumiere: [1.18, 1.11, 1.00], ombre: [0.70, 0.77, 0.90], gain: [1.12, 1.10, 1.06], saturation: 0.96, debouche: 0,
    nuageClair: [1.0, 0.985, 0.955], nuageSombre: [0.66, 0.72, 0.80], couverture: 0, ombreNuages: 0.17,
    voile: 9000, nappe: 0, nuit: 0, mouille: 0, pluie: 0,
    heros: { soleil: [1.0, 0.87, 0.69], force: 3.4, ambiance: 1, exposition: 1.05 },
  },
  {
    nom: 'Lumière dorée', azimut: 282, elevation: 9,
    horizon: [0.93, 0.69, 0.49], horizonOppose: [0.66, 0.58, 0.64], milieu: [0.60, 0.61, 0.71], zenith: [0.20, 0.32, 0.56],
    lueur: [1.0, 0.56, 0.27], halo: 1.0, disque: 1,
    lumiere: [1.62, 1.14, 0.64], ombre: [0.40, 0.42, 0.56], gain: [1.34, 1.12, 0.92], saturation: 1.0, debouche: 0,
    nuageClair: [1.0, 0.80, 0.60], nuageSombre: [0.60, 0.52, 0.60], couverture: 0.03, ombreNuages: 0.08,
    voile: 7000, nappe: 0.12, nuit: 0.12, mouille: 0, pluie: 0,
    heros: { soleil: [1.0, 0.56, 0.24], force: 4.2, ambiance: 0.7, exposition: 1.0 },
  },
  {
    nom: 'Heure bleue', azimut: 298, elevation: -4, // soleil couché : plus d'ombre portée, lampes et fenêtres allumées
    horizon: [0.66, 0.47, 0.42], horizonOppose: [0.30, 0.37, 0.56], milieu: [0.24, 0.35, 0.60], zenith: [0.07, 0.14, 0.36],
    lueur: [0.9, 0.42, 0.26], halo: 0.35, disque: 0,
    lumiere: [0.25, 0.32, 0.48], ombre: [0.20, 0.26, 0.42], gain: [1.30, 1.28, 1.30], saturation: 1.0, debouche: 0,
    nuageClair: [0.48, 0.40, 0.50], nuageSombre: [0.22, 0.26, 0.42], couverture: 0, ombreNuages: 0,
    voile: 6500, nappe: 0.10, nuit: 0.9, mouille: 0, pluie: 0,
    heros: { soleil: [0.62, 0.74, 1.0], force: 0.6, ambiance: 0.42, exposition: 0.9 },
  },
  {
    nom: 'Brume matinale', azimut: 95, elevation: 14,
    horizon: [0.93, 0.84, 0.74], horizonOppose: [0.76, 0.80, 0.86], milieu: [0.64, 0.74, 0.86], zenith: [0.36, 0.51, 0.72],
    lueur: [1.0, 0.80, 0.56], halo: 0.55, disque: 0.8,
    lumiere: [1.16, 1.04, 0.90], ombre: [0.76, 0.80, 0.88], gain: [1.10, 1.06, 1.04], saturation: 0.86, debouche: 0.03,
    nuageClair: [1.0, 0.93, 0.86], nuageSombre: [0.72, 0.74, 0.80], couverture: -0.03, ombreNuages: 0,
    voile: 5000, nappe: 1, nuit: 0, mouille: 0.35, pluie: 0,
    heros: { soleil: [1.0, 0.76, 0.52], force: 2.6, ambiance: 1.0, exposition: 1.0 },
  },
  {
    nom: 'Ciel couvert', azimut: 195, elevation: 50,
    horizon: [0.78, 0.81, 0.84], horizonOppose: [0.78, 0.81, 0.84], milieu: [0.71, 0.745, 0.78], zenith: [0.63, 0.675, 0.725],
    lueur: [1.0, 1.0, 1.0], halo: 0.12, disque: 0,
    lumiere: [0.97, 0.98, 1.0], ombre: [0.90, 0.92, 0.95], gain: [0.92, 0.96, 1.02], saturation: 0.86, debouche: 0.05,
    nuageClair: [0.78, 0.81, 0.84], nuageSombre: [0.55, 0.595, 0.65], couverture: 0.17, ombreNuages: 0,
    voile: 6000, nappe: 0.1, nuit: 0, mouille: 0, pluie: 0,
    heros: { soleil: [0.9, 0.95, 1.0], force: 0.7, ambiance: 1.35, exposition: 0.95 },
  },
  {
    nom: 'Bruine', azimut: 200, elevation: 48,
    horizon: [0.62, 0.655, 0.685], horizonOppose: [0.60, 0.635, 0.67], milieu: [0.54, 0.58, 0.62], zenith: [0.43, 0.475, 0.525],
    lueur: [1.0, 1.0, 1.0], halo: 0.08, disque: 0,
    lumiere: [0.64, 0.68, 0.73], ombre: [0.44, 0.49, 0.55], gain: [0.98, 1.0, 1.03], saturation: 0.88, debouche: 0.01,
    nuageClair: [0.60, 0.635, 0.67], nuageSombre: [0.49, 0.525, 0.57], couverture: 0.34, ombreNuages: 0,
    voile: 2900, nappe: 0.25, nuit: 0.10, mouille: 1, pluie: 1,
    heros: { soleil: [0.85, 0.92, 1.0], force: 0.5, ambiance: 1.0, exposition: 0.85 },
  },
  {
    nom: 'Soir de pluie', azimut: 290, elevation: 12,
    horizon: [0.37, 0.33, 0.36], horizonOppose: [0.25, 0.26, 0.33], milieu: [0.19, 0.215, 0.31], zenith: [0.085, 0.11, 0.185],
    lueur: [1.0, 0.62, 0.42], halo: 0.10, disque: 0,
    lumiere: [0.15, 0.165, 0.22], ombre: [0.10, 0.12, 0.17], gain: [1.35, 1.30, 1.25], saturation: 0.98, debouche: 0,
    nuageClair: [0.29, 0.28, 0.34], nuageSombre: [0.17, 0.18, 0.24], couverture: 0.28, ombreNuages: 0,
    voile: 3200, nappe: 0.25, nuit: 1, mouille: 1, pluie: 0.6,
    heros: { soleil: [1.0, 0.70, 0.44], force: 0.7, ambiance: 0.28, exposition: 0.8 },
  },
];

const mix = (a, b, k) => (Array.isArray(a) ? a.map((x, i) => x + (b[i] - x) * k)
  : typeof a === 'number' ? a + (b - a) * k
    : typeof a === 'object' ? Object.fromEntries(Object.keys(a).map((c) => [c, mix(a[c], b[c], k)])) : b);

export function creerAmbiance() {
  let depart = AMBIANCES[0], cible = AMBIANCES[0], t = 1, indice = 0, val = AMBIANCES[0];
  return {
    get indice() { return indice; },
    get nom() { return cible.nom; },
    choisir(i, direct = false) { indice = (i + AMBIANCES.length) % AMBIANCES.length; depart = val; cible = AMBIANCES[indice]; t = direct ? 1 : 0; if (direct) val = cible; },
    avancer(dt) { // valeurs du moment, avec la direction du soleil (est, nord, haut)
      if (t < 1) { t = Math.min(1, t + dt / 2.5); val = t === 1 ? cible : mix(depart, cible, t * t * (3 - 2 * t)); }
      const a = (val.azimut * Math.PI) / 180, e = (val.elevation * Math.PI) / 180;
      return { ...val, soleil: [Math.sin(a) * Math.cos(e), Math.cos(a) * Math.cos(e), Math.sin(e)] };
    },
  };
}
