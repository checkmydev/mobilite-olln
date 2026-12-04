-- Sondage « Le trafic dans votre rue »
-- Les visiteurs (clé anon) n'accèdent jamais directement à la table :
--   * ils répondent par la fonction repondre_sondage(...)  (une réponse par navigateur, modifiable) ;
--   * ils lisent les résultats agrégés par resultats_sondage() (une rue n'apparaît qu'à partir de 3 réponses).
-- Aucune donnée d'identification n'est stockée (ni nom, ni adresse, ni IP).

create table if not exists public.sondage_rues (
  repondant     uuid primary key,                -- identifiant aléatoire gardé dans le navigateur
  cree_le       timestamptz not null default now(),
  modifie_le    timestamptz not null default now(),
  commune       text not null,
  rue           text not null,
  profil        text,
  trafic        text not null,
  evolution     text,
  moments       text[] not null default '{}',
  vitesse       text,
  poids_lourds  text,
  transit       text,
  bruit         text,
  bruit_nuit    text,
  secu_pied     text,
  secu_velo     text,
  enfants       text,
  mesures       text[] not null default '{}',
  mode          text,
  commentaire   text
);

alter table public.sondage_rues enable row level security;
-- Aucune politique : ni anon ni authenticated ne lisent ou n'écrivent la table directement.
revoke all on public.sondage_rues from anon, authenticated;

create or replace function public.repondre_sondage(r jsonb)
returns void
language plpgsql
security definer
set search_path = public
as $$
declare
  v_id uuid := (r->>'repondant')::uuid;
  v_commune text := left(trim(r->>'commune'), 60);
  v_rue text := left(trim(r->>'rue'), 100);
  v_moments text[] := array(select jsonb_array_elements_text(coalesce(r->'moments', '[]')));
  v_mesures text[] := array(select jsonb_array_elements_text(coalesce(r->'mesures', '[]')));
begin
  if v_id is null or coalesce(v_commune, '') = '' or coalesce(v_rue, '') = '' then
    raise exception 'Commune, rue et identifiant requis';
  end if;
  if (r->>'trafic') is null or (r->>'trafic') not in ('faible', 'acceptable', 'moyen', 'fort', 'inacceptable') then
    raise exception 'Niveau de trafic invalide';
  end if;
  if not v_moments <@ array['matin', 'midi', 'fin de journée', 'soir et nuit', 'week-end'] then
    raise exception 'Moment invalide';
  end if;
  if cardinality(v_mesures) > 3 or not v_mesures <@ array['zone 30', 'ralentisseurs', 'contrôles de vitesse', 'sens unique', 'interdiction aux poids lourds', 'rue scolaire', 'fermeture au transit', 'piste cyclable', 'trottoirs et traversées', 'rien à changer'] then
    raise exception 'Mesures invalides';
  end if;

  insert into public.sondage_rues as s (repondant, commune, rue, profil, trafic, evolution, moments, vitesse, poids_lourds,
    transit, bruit, bruit_nuit, secu_pied, secu_velo, enfants, mesures, mode, commentaire)
  values (v_id, v_commune, v_rue,
    nullif(left(r->>'profil', 40), ''), r->>'trafic', nullif(left(r->>'evolution', 30), ''), v_moments,
    nullif(left(r->>'vitesse', 30), ''), nullif(left(r->>'poids_lourds', 30), ''), nullif(left(r->>'transit', 30), ''),
    nullif(left(r->>'bruit', 30), ''), nullif(left(r->>'bruit_nuit', 30), ''), nullif(left(r->>'secu_pied', 30), ''),
    nullif(left(r->>'secu_velo', 30), ''), nullif(left(r->>'enfants', 30), ''), v_mesures,
    nullif(left(r->>'mode', 30), ''), nullif(left(trim(r->>'commentaire'), 600), ''))
  on conflict (repondant) do update set
    modifie_le = now(), commune = excluded.commune, rue = excluded.rue, profil = excluded.profil,
    trafic = excluded.trafic, evolution = excluded.evolution, moments = excluded.moments, vitesse = excluded.vitesse,
    poids_lourds = excluded.poids_lourds, transit = excluded.transit, bruit = excluded.bruit,
    bruit_nuit = excluded.bruit_nuit, secu_pied = excluded.secu_pied, secu_velo = excluded.secu_velo,
    enfants = excluded.enfants, mesures = excluded.mesures, mode = excluded.mode, commentaire = excluded.commentaire;
end;
$$;

-- Résultats publics : totaux par question et synthèse par rue (rues avec au moins 3 réponses).
-- Les commentaires libres ne sont jamais renvoyés.
create or replace function public.resultats_sondage()
returns jsonb
language sql
stable
security definer
set search_path = public
as $$
  with t as (select * from public.sondage_rues),
  dist as (
    select q, jsonb_object_agg(v, n) as d from (
      select 'trafic' q, trafic v, count(*) n from t group by 2
      union all select 'evolution', evolution, count(*) from t where evolution is not null group by 2
      union all select 'vitesse', vitesse, count(*) from t where vitesse is not null group by 2
      union all select 'poids_lourds', poids_lourds, count(*) from t where poids_lourds is not null group by 2
      union all select 'transit', transit, count(*) from t where transit is not null group by 2
      union all select 'bruit', bruit, count(*) from t where bruit is not null group by 2
      union all select 'bruit_nuit', bruit_nuit, count(*) from t where bruit_nuit is not null group by 2
      union all select 'secu_pied', secu_pied, count(*) from t where secu_pied is not null group by 2
      union all select 'secu_velo', secu_velo, count(*) from t where secu_velo is not null group by 2
      union all select 'enfants', enfants, count(*) from t where enfants is not null group by 2
      union all select 'commune', commune, count(*) from t group by 2
      union all select 'moments', m, count(*) from t, unnest(moments) m group by 2
      union all select 'mesures', m, count(*) from t, unnest(mesures) m group by 2
    ) x group by q
  ),
  rues as (
    select rue, commune, count(*) n,
      round(avg(case trafic when 'faible' then 1 when 'acceptable' then 2 when 'moyen' then 3 when 'fort' then 4 else 5 end), 1) trafic_moyen,
      count(*) filter (where trafic in ('fort', 'inacceptable')) trafic_fort,
      count(*) filter (where bruit in ('gênant', 'très gênant')) bruit_genant,
      count(*) filter (where secu_pied in ('peu sûr', 'dangereux') or secu_velo in ('peu sûr', 'dangereux')) insecurite,
      count(*) filter (where vitesse in ('trop rapide', 'dangereuse')) vitesse_excessive
    from t group by rue, commune having count(*) >= 3
  )
  select jsonb_build_object(
    'total', (select count(*) from t),
    'questions', coalesce((select jsonb_object_agg(q, d) from dist), '{}'),
    'rues', coalesce((select jsonb_agg(to_jsonb(rues) order by trafic_moyen desc, n desc) from rues), '[]')
  );
$$;

revoke all on function public.repondre_sondage(jsonb) from public;
revoke all on function public.resultats_sondage() from public;
grant execute on function public.repondre_sondage(jsonb) to anon, authenticated;
grant execute on function public.resultats_sondage() to anon, authenticated;
