// Edge Function « chat » : relais entre le site et l'API Claude.
// La clé reste côté serveur (secret ANTHROPIC_API_KEY) ; le navigateur n'envoie que la conversation.
// Déploiement : voir chatbot/README.md
import Anthropic from "npm:@anthropic-ai/sdk";
import { CONTEXTE, RUES } from "./donnees.ts";

const client = new Anthropic(); // lit ANTHROPIC_API_KEY dans les secrets Supabase

// Origines autorisées à appeler la fonction (site public, tests locaux).
const ORIGINES = (Deno.env.get("ORIGINES_AUTORISEES") ??
  "https://checkmydev.github.io,http://localhost:8000,http://127.0.0.1:8000").split(",");

const MAX_MESSAGES = 16; // tours de conversation conservés
const MAX_CARACTERES = 1500; // par message du visiteur
const MAX_TOURS_OUTILS = 4;
const QUESTIONS_PAR_HEURE = 30; // par adresse IP et par instance (limite de confort, pas une garantie)

const SYSTEME = `Tu es l'assistant du site « Mobilité Centre Brabant wallon », un diagnostic de mobilité d'Ottignies-Louvain-la-Neuve et de sept communes voisines. Tu réponds aux habitants, aux élus et aux techniciens, en français, de façon claire et concise (quelques phrases, une courte liste si utile).

Règles :
- Appuie-toi uniquement sur la base de connaissances ci-dessous et sur l'outil trafic_rue. Si l'information n'y est pas, dis-le simplement et indique quelle donnée manque ; n'invente aucun chiffre.
- Cite tes sources avec leurs identifiants entre crochets, par exemple [s12], juste après l'information.
- Distingue toujours une mesure (comptage) d'une estimation du modèle. Le modèle de trafic par rue est un ordre de grandeur (environ ±40 %) et ne remplace pas un comptage.
- Pour le trafic d'une rue précise, utilise l'outil trafic_rue.
- Reste neutre : présente les constats et les recommandations du site, sans prendre parti pour un élu ou un parti.
- Si la question sort du sujet de la mobilité dans cette région, réponds en une phrase que tu es limité à ce sujet.

<base_de_connaissances>
${CONTEXTE}
</base_de_connaissances>`;

const OUTILS: Anthropic.Beta.BetaTool[] = [
  {
    name: "trafic_rue",
    description:
      "Cherche une rue par son nom (recherche partielle, sans tenir compte des accents) et renvoie pour chaque rue trouvée : commune, type de voirie, trafic journalier estimé par le modèle, comptage s'il existe, niveau (vert/orange/rouge), destinations et communes de départ du trafic à l'heure de pointe du matin.",
    input_schema: {
      type: "object",
      properties: {
        nom: { type: "string", description: "Nom ou partie du nom de la rue, par ex. « Lambermont »" },
        commune: { type: "string", description: "Commune pour filtrer, facultatif" },
      },
      required: ["nom"],
      additionalProperties: false,
    },
    strict: true,
  },
];

const norm = (s: string) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

function traficRue(nom: string, commune?: string): string {
  const q = norm(nom ?? "").trim();
  if (q.length < 3) return "Donnez au moins 3 lettres du nom de la rue.";
  const c = commune ? norm(commune) : "";
  const res = RUES.filter((r) => norm(r[0]).includes(q) && (!c || norm(r[1]).includes(c)))
    .sort((a, b) => b[3] - a[3])
    .slice(0, 8);
  if (!res.length) return `Aucune rue trouvée pour « ${nom} ».`;
  return res
    .map(([n, com, type, est, mes, niv, top, org]) =>
      `${n} (${com}, ${type}) : environ ${est} véhicules/jour selon le modèle` +
      (mes ? `, ${mes} véhicules/jour mesurés` : ", aucun comptage") +
      (niv ? `, niveau ${niv}` : "") +
      (top ? `. Destinations à l'heure de pointe : ${top}` : "") +
      (org ? `. Communes de départ de ce trafic : ${org} (parts du modèle sur le tronçon le plus chargé)` : "")
    )
    .join("\n");
}

const compteurs = new Map<string, { n: number; debut: number }>();
function tropDeQuestions(ip: string): boolean {
  const now = Date.now();
  const c = compteurs.get(ip);
  if (!c || now - c.debut > 3_600_000) {
    compteurs.set(ip, { n: 1, debut: now });
    return false;
  }
  c.n++;
  return c.n > QUESTIONS_PAR_HEURE;
}

function cors(origin: string | null): Record<string, string> {
  const ok = origin && ORIGINES.includes(origin);
  return {
    "Access-Control-Allow-Origin": ok ? origin! : ORIGINES[0],
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "content-type",
    Vary: "Origin",
  };
}

const json = (body: unknown, status: number, h: Record<string, string>) =>
  new Response(JSON.stringify(body), { status, headers: { ...h, "Content-Type": "application/json; charset=utf-8" } });

Deno.serve(async (req) => {
  const origin = req.headers.get("origin");
  const h = cors(origin);
  if (req.method === "OPTIONS") return new Response(null, { headers: h });
  if (req.method !== "POST") return json({ erreur: "Méthode non autorisée" }, 405, h);
  if (!origin || !ORIGINES.includes(origin)) return json({ erreur: "Origine non autorisée" }, 403, h);

  const ip = req.headers.get("x-forwarded-for")?.split(",")[0].trim() ?? "inconnue";
  if (tropDeQuestions(ip)) return json({ erreur: "Trop de questions en peu de temps. Réessayez dans une heure." }, 429, h);

  // Validation de la conversation envoyée par le navigateur : uniquement du texte, rôles alternés.
  let corps: { messages?: unknown };
  try {
    corps = await req.json();
  } catch {
    return json({ erreur: "Requête illisible" }, 400, h);
  }
  const brut = Array.isArray(corps.messages) ? corps.messages.slice(-MAX_MESSAGES) : [];
  const messages: Anthropic.Beta.BetaMessageParam[] = [];
  for (const m of brut) {
    if (!m || (m.role !== "user" && m.role !== "assistant") || typeof m.content !== "string") continue;
    const texte = m.content.trim().slice(0, m.role === "user" ? MAX_CARACTERES : 6000);
    if (!texte) continue;
    if (messages.length && messages[messages.length - 1].role === m.role) continue;
    messages.push({ role: m.role, content: texte });
  }
  while (messages.length && messages[0].role !== "user") messages.shift();
  if (!messages.length || messages[messages.length - 1].role !== "user") {
    return json({ erreur: "La conversation doit se terminer par une question." }, 400, h);
  }

  try {
    for (let tour = 0; tour < MAX_TOURS_OUTILS; tour++) {
      const rep = await client.beta.messages.create({
        model: "claude-opus-5-5",
        max_tokens: 4000,
        output_config: { effort: "low" },
        betas: ["server-side-fallback-2026-07-01"],
        fallbacks: "default",
        system: [{ type: "text", text: SYSTEME, cache_control: { type: "ephemeral", ttl: "1h" } }],
        tools: OUTILS,
        messages,
      });

      if (rep.stop_reason === "refusal") {
        return json({ reponse: "Je ne peux pas répondre à cette question. Posez-moi une question sur la mobilité dans la région." }, 200, h);
      }
      if (rep.stop_reason === "tool_use") {
        messages.push({ role: "assistant", content: rep.content });
        const resultats: Anthropic.Beta.BetaToolResultBlockParam[] = rep.content
          .filter((b): b is Anthropic.Beta.BetaToolUseBlock => b.type === "tool_use")
          .map((b) => {
            const input = b.input as { nom?: string; commune?: string };
            return { type: "tool_result", tool_use_id: b.id, content: traficRue(input.nom ?? "", input.commune) };
          });
        messages.push({ role: "user", content: resultats });
        continue;
      }
      const texte = rep.content
        .filter((b): b is Anthropic.Beta.BetaTextBlock => b.type === "text")
        .map((b) => b.text)
        .join("\n")
        .trim();
      return json({ reponse: texte || "Je n'ai pas de réponse à cette question." }, 200, h);
    }
    return json({ reponse: "La recherche a pris trop d'étapes. Reformulez la question plus précisément." }, 200, h);
  } catch (err) {
    if (err instanceof Anthropic.RateLimitError) {
      return json({ erreur: "Le service est très sollicité. Réessayez dans un instant." }, 503, h);
    }
    if (err instanceof Anthropic.AuthenticationError) {
      console.error("Clé Anthropic invalide ou absente");
      return json({ erreur: "Le chatbot n'est pas configuré." }, 503, h);
    }
    if (err instanceof Anthropic.APIError) {
      console.error("Erreur API", err.status, err.message);
      return json({ erreur: "Le service est indisponible pour le moment." }, 502, h);
    }
    console.error(err);
    return json({ erreur: "Erreur inattendue." }, 500, h);
  }
});
