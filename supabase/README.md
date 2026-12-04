# Mise en service du sondage et du chatbot (Supabase)

Le site est statique (GitHub Pages). Deux fonctions ont besoin d'un serveur, fourni par un projet Supabase :

| Élément | Fichier | Rôle |
|---|---|---|
| Sondage « Le trafic dans votre rue » | `migrations/20261204000000_sondage_rues.sql` | Table `sondage_rues`, fermée au public ; les visiteurs répondent par `repondre_sondage()` et lisent des résultats agrégés par `resultats_sondage()` (une rue n'apparaît qu'à partir de 3 réponses, les commentaires libres ne sortent jamais). |
| Chatbot | `functions/chat/` | Relais vers l'API Claude. La clé Anthropic reste dans les secrets Supabase ; le navigateur ne la voit jamais. |

## Étapes (à faire une fois)

Les commandes utilisent la CLI Supabase via `npx`, depuis la racine du dépôt.

1. **Projet Supabase.** Créez un projet dédié sur supabase.com (région Europe, par exemple Francfort), ou réutilisez-en un. Notez sa référence (`abcd1234…`, visible dans l'URL du tableau de bord).

2. **Connexion et liaison.**
   ```bash
   npx supabase login
   npx supabase link --project-ref <référence>
   ```

3. **Base de données du sondage.**
   ```bash
   npx supabase db push
   ```
   (ou collez le contenu du fichier `.sql` dans l'éditeur SQL du tableau de bord).

4. **Clé Anthropic.** Tapez-la vous-même dans votre terminal ; ne la collez ni dans le code ni dans une conversation :
   ```bash
   npx supabase secrets set ANTHROPIC_API_KEY=sk-ant-...
   ```
   Fixez aussi une limite de dépense mensuelle sur console.anthropic.com (Settings → Limits) : c'est la seule vraie protection contre un usage abusif.

5. **Déploiement du chatbot.**
   ```bash
   npx supabase functions deploy chat --no-verify-jwt
   ```
   `--no-verify-jwt` laisse les visiteurs anonymes appeler la fonction ; la fonction n'accepte que les origines listées dans `ORIGINES_AUTORISEES` (par défaut `https://checkmydev.github.io` et `localhost:8000`). Pour en changer : `npx supabase secrets set ORIGINES_AUTORISEES=https://exemple.be,https://autre.be`.

6. **Brancher le site.** Dans `index.html`, renseignez la constante `CFG` en tête du script :
   ```js
   const CFG={supabaseUrl:"https://<référence>.supabase.co",supabaseAnon:"<clé anon publique>"};
   ```
   La clé anon se trouve dans Project Settings → API. Elle est publique par conception : elle ne donne accès qu'aux deux fonctions du sondage.

## Mettre à jour les connaissances du chatbot

Après toute modification des données de `index.html` ou de `osm-data.json` :
```bash
node chatbot/build.mjs
npx supabase functions deploy chat --no-verify-jwt
```
Le script régénère `contexte.md` (servi avec le site, utilisé par la version claude.ai) et `functions/chat/donnees.ts`.

## Coût et limites

- Modèle : Claude Opus 5.5, effort `low`. La base de connaissances (≈ 30 000 jetons) est mise en cache une heure : une question coûte de l'ordre de 1 à 3 centimes, plus une écriture de cache par heure d'activité.
- La fonction limite chaque conversation à 16 messages de 1 500 caractères et à 30 questions par heure et par adresse IP (limite par instance, indicative).
- Lire les réponses brutes du sondage (commentaires compris) : tableau de bord Supabase → Table Editor → `sondage_rues`, ou export CSV.
