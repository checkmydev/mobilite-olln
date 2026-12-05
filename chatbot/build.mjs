// Génère la base de connaissances du chatbot à partir des données du site.
//   node chatbot/build.mjs
// Écrit :
//   contexte.md                              servi avec le site (moteur claude.ai)
//   supabase/functions/chat/donnees.ts      importé par l'Edge Function
// À relancer après chaque modification des données de index.html ou de osm-data.json.
import fs from "node:fs";
import vm from "node:vm";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const html = fs.readFileSync(path.join(root, "index.html"), "utf8");
const osm = JSON.parse(fs.readFileSync(path.join(root, "osm-data.json"), "utf8"));

// --- 1. Données du site : le bloc de déclarations entre "const S=" et "const EST=" ---
const start = html.indexOf("\nconst S=");
const end = html.indexOf("\nconst COL=");
if (start < 0 || end < 0) throw new Error("Bloc de données introuvable dans index.html");
const ctx = {};
vm.createContext(ctx);
vm.runInContext(html.slice(start, end).replace(/^(const|let) /gm, "var "), ctx);
const { S, C, POLES, R, STATIONS, A, RECO, HIST, LESSONS, PROJ, NORM, VILL, VPROP, AM, FCOM, FPROJ, ST, VOX } = ctx;

const strip = (s) => String(s).replace(/<[^>]+>/g, "").replace(/\s+/g, " ").trim();
const srcs = (a) => (a && a.length ? " [" + a.join("] [") + "]" : "");
const KL = { ok: "vert (correct)", mid: "orange (à surveiller)", ko: "rouge (problème)", na: "inconnu" };
const COM = Object.fromEntries(C.map((c) => [c.id, c.n]));
const THEMES = { cong: "Congestion", secu: "Sécurité", vie: "Cadre de vie", tc: "Transports publics", velo: "Vélo", auto: "Dépendance voiture", proj: "Nouveaux projets", data: "Données manquantes" };
const num = (v) => (typeof v === "number" && !Number.isInteger(v) ? (Math.abs(v) >= 100 ? Math.round(v) : Math.round(v * 100) / 100) : v);
const fmtVal = (v) => (Array.isArray(v) ? v.map(num).join(" à ") : String(num(v)));

// Champs à afficher, dans l'ordre, avec un libellé lisible. Les coordonnées sont omises.
function rows(obj, labels) {
  return Object.entries(labels)
    .filter(([k]) => obj[k] !== undefined && obj[k] !== null && obj[k] !== "")
    .map(([k, l]) => `- ${l} : ${strip(fmtVal(obj[k]))}`)
    .join("\n");
}

const out = [];
const h = (t) => out.push(`\n## ${t}\n`);

h("Communes");
C.forEach((c) => {
  out.push(`### ${c.n}${srcs(c.cs)}`);
  out.push(rows(c, { pop: "Habitants", area: "Superficie (km²)", dens: "Densité (hab./km²)", cph: "Voitures par ménage", cars: "Voitures", note: "Note" }));
  if (c.est) out.push("- (valeurs estimées)");
});

h("Pôles d'activité");
POLES.forEach((p) => out.push(`- ${p.n} : ${strip(p.v)}${srcs(p.s)}`));

h("Gares (montées par jour de semaine)");
STATIONS.forEach((s) => out.push(`- ${s[0]} : ${s[1]}`));

h("Axes régionaux");
R.forEach((r) => {
  out.push(`### ${r.n} — état ${KL[r.cls] || r.cls}${srcs(r.s)}`);
  out.push(rows(r, { tj: "Trafic journalier (véh./jour)", tjtxt: "Détail du trafic", peak: "Heure de pointe", role: "Rôle", traf: "Constat", bien: "Effets sur le cadre de vie", vill: "Villages traversés" }));
  if (r.est) out.push("- (trafic estimé)");
});

h("Alertes (numérotées comme sur le site)");
A.forEach((a, i) => {
  const m = AM[i] || {};
  out.push(`### Alerte ${i + 1} — ${a.t} — ${KL[a.k] || a.k}${srcs(a.s)}`);
  out.push(`- Thème : ${THEMES[m.th] || m.th || ""} ; chiffre clé : ${strip(m.big || "")} ${strip(m.u || "")}`);
  out.push(`- Communes concernées : ${(m.com || []).map((x) => COM[x] || x).join(", ")}`);
  out.push(`- Détail : ${strip(a.d)}`);
});

h("Rues et traversées de village signalées");
ST.forEach((s) => {
  out.push(`### ${s.n} (${s.w}) — ${KL[s.k] || s.k}${srcs(s.s)}`);
  out.push(rows(s, { km: "Longueur (km)", why: "Pourquoi", role: "Rôle", act: "Mesures et riverains" }));
  if (s.a && s.a.length) out.push(`- Alertes liées : ${s.a.join(", ")}`);
});

h("Traversées de village");
VILL.forEach((v) => {
  out.push(`### ${v.n} (${v.v}) — ${KL[v.k] || v.k}${srcs(v.s)}`);
  out.push(rows(v, { role: "Rôle", pb: "Problème", act: "Mesures" }));
});
out.push("\nPropositions pour les villages :");
VPROP.forEach((p) => out.push(`- ${p[0]} : ${strip(p[1])}${srcs(p[2])}`));

h("Témoignages et constats de terrain");
VOX.forEach((v) => out.push(`- ${v.w} — ${v.t} : ${strip(v.d)}${srcs(v.s)}`));

h("Projets immobiliers et d'infrastructure");
PROJ.forEach((p) => {
  out.push(`### ${p.n}${srcs(p.s)}`);
  out.push(rows(p, { size: "Taille", stat: "Statut", park: "Stationnement", opp: "Oppositions", peak: "Trafic à l'heure de pointe (véh./h)", day: "Trafic journalier généré", road: "Voiries concernées", from: "Début", to: "Fin" }));
});

h("Recettes et coûts des projets pour les communes (estimations)");
Object.entries(FCOM).forEach(([id, f]) =>
  out.push(`- ${COM[id] || id} : IPP ${f.ipp} %, centimes additionnels au précompte immobilier ${f.cent}${f.note ? " (" + strip(f.note) + ")" : ""}${srcs(f.s)}`)
);
FPROJ.forEach((f) =>
  out.push(`- ${PROJ[f.j]?.n || f.id} (${COM[f.com] || f.com}) : ${f.n} logements dont ${f.soc} % sociaux et ${f.abo} % abordables, ${f.cars} voiture(s) par logement, ${f.km} km par voiture et par an, de ${f.from} à ${f.to}${f.ctr ? ". Charges d'urbanisme : " + strip(f.ctr) : ""}`)
);

h("Recommandations (R1, R2… dans l'ordre)");
RECO.forEach((r, i) => {
  out.push(`### R${i + 1} — ${r.t}${srcs(r.s)}`);
  out.push(rows(r, { h: "Délai", c: "Coût", who: "Porteurs", d: "Contenu" }));
  if (r.a && r.a.length) out.push(`- Alertes traitées : ${r.a.join(", ")}`);
});

h("Historique des projets de mobilité");
HIST.forEach((x) => out.push(`- ${x[0]} — ${x[1]} (${x[2]}) : ${strip(x[3])} Résultat : ${strip(x[4])}${srcs(x[6])}`));
out.push("\nLeçons tirées :");
LESSONS.forEach((l) => out.push(`- ${l[0]} : ${strip(l[1])}${srcs(l[2])}`));

h("Normes et seuils de référence");
NORM.forEach((n) => out.push(`- ${n[0]} — ${n[1]} : ${n[2]} (${n[3]})${srcs(n[4])}`));

// Textes rédigés des pages (introductions, méthode)
h("Textes des pages du site");
const pages = html.slice(html.indexOf('<section class="page"'), html.indexOf("<script", html.indexOf('<section class="page"')));
out.push(strip(pages.replace(/<(section|h[1-4]|p|li|div)[^>]*>/g, "\n")));

h("Sources (identifiant, titre, adresse)");
Object.entries(S).forEach(([id, s]) => out.push(`- [${id}] ${strip(s[0])} — ${s[1] || ""}`));

const contexte = `# Base de connaissances — Mobilité Centre Brabant wallon

Diagnostic de mobilité d'Ottignies-Louvain-la-Neuve et de sept communes voisines (Wavre, Rixensart, Genappe, Lasne, Chaumont-Gistoux, Court-Saint-Étienne, Mont-Saint-Guibert), construit à partir de données publiques. Les identifiants entre crochets ([s12]) renvoient à la liste des sources en fin de document.
${out.join("\n")}
`;

// --- 2. Trafic estimé par rue (modèle) pour l'outil trafic_rue ---
const CIDS = ["olln", "wavre", "rix", "gen", "lasne", "chau", "cse", "msg"];
const HN = ["autoroute", "route nationale", "route régionale", "route de liaison", "route locale", "rue de quartier", "zone résidentielle"];
const rues = osm.s.map((s, i) => {
  const x = osm.sx[i] || {};
  return [
    s[0], // nom
    s[1] >= 0 ? COM[CIDS[s[1]]] : "hors zone", // commune
    HN[s[2]] || "rue", // type
    s[3] * 10, // véhicules par jour (modèle)
    x.m || 0, // véhicules par jour mesurés (0 = pas de comptage)
    ["vert", "orange", "rouge"][s[7]] || "", // niveau
    (x.top || []).map(([l, p]) => `${osm.labs[l]} ${p} %`).join(", "), // destinations à l'heure de pointe
    (x.org || []).map(([l, p]) => `${osm.olabs[l]} ${p} %`).join(", "), // communes de départ
  ];
});

fs.writeFileSync(path.join(root, "contexte.md"), contexte);
fs.mkdirSync(path.join(root, "supabase/functions/chat"), { recursive: true });
fs.writeFileSync(
  path.join(root, "supabase/functions/chat/donnees.ts"),
  "// Fichier généré par chatbot/build.mjs — ne pas modifier à la main.\n" +
    `export const CONTEXTE = ${JSON.stringify(contexte)};\n` +
    `// [nom, commune, type, véh./jour modèle, véh./jour mesurés, niveau, destinations, communes de départ]\n` +
    `export const RUES: [string, string, string, number, number, string, string, string][] = ${JSON.stringify(rues)};\n`
);
console.log(`contexte.md : ${contexte.length} caractères ; ${rues.length} rues`);
