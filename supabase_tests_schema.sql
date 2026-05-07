
-- =========================================================
-- TABLAS BASE DE LA APP NEUROMUSCULAR ACTUAL
-- =========================================================
create table if not exists public.monitoring (
  id bigint generated always as identity primary key,
  "Fecha" date not null,
  "Jugador" text not null,
  "Microciclo" text default 'MD-1',
  "Posicion" text,
  "Minutos" double precision,
  "CMJ" double precision,
  "RSI_mod" double precision,
  "CMJ_post" double precision,
  "RSI_mod_post" double precision,
  "VMP" double precision,
  "sRPE" double precision,
  "Observaciones" text,
  "updated_at" timestamp default now()
);

create unique index if not exists monitoring_unique_idx on public.monitoring ("Fecha", "Jugador");

create table if not exists public.player_profiles (
  "Jugador" text primary key,
  "Peso_corporal" double precision,
  "Carga_sentadilla" double precision,
  "updated_at" timestamp default now()
);

alter table public.monitoring enable row level security;
alter table public.player_profiles enable row level security;

drop policy if exists "monitoring_select" on public.monitoring;
create policy "monitoring_select" on public.monitoring for select using (true);
drop policy if exists "monitoring_insert" on public.monitoring;
create policy "monitoring_insert" on public.monitoring for insert with check (true);
drop policy if exists "monitoring_update" on public.monitoring;
create policy "monitoring_update" on public.monitoring for update using (true) with check (true);
drop policy if exists "monitoring_delete" on public.monitoring;
create policy "monitoring_delete" on public.monitoring for delete using (true);

drop policy if exists "player_profiles_select" on public.player_profiles;
create policy "player_profiles_select" on public.player_profiles for select using (true);
drop policy if exists "player_profiles_insert" on public.player_profiles;
create policy "player_profiles_insert" on public.player_profiles for insert with check (true);
drop policy if exists "player_profiles_update" on public.player_profiles;
create policy "player_profiles_update" on public.player_profiles for update using (true) with check (true);
drop policy if exists "player_profiles_delete" on public.player_profiles;
create policy "player_profiles_delete" on public.player_profiles for delete using (true);


-- =========================================================
-- MÓDULO TESTS · Supabase SQL
-- Ejecuta este script en Supabase SQL Editor.
-- =========================================================
create extension if not exists pgcrypto;

create table if not exists public.test_sessions (
  id uuid primary key default gen_random_uuid(),
  fecha date not null,
  nombre_sesion text not null,
  contexto text not null check (contexto in ('Profesional','Semi-profesional','Amateur')),
  tests jsonb default '[]'::jsonb,
  notas text,
  created_at timestamp with time zone default now(),
  updated_at timestamp with time zone default now()
);

create table if not exists public.test_player_context (
  id uuid primary key default gen_random_uuid(),
  session_id uuid not null references public.test_sessions(id) on delete cascade,
  jugador text not null,
  posicion text,
  edad double precision,
  peso double precision,
  sexo text,
  created_at timestamp with time zone default now(),
  updated_at timestamp with time zone default now(),
  unique(session_id, jugador)
);

create table if not exists public.test_results (
  id uuid primary key default gen_random_uuid(),
  session_id uuid not null references public.test_sessions(id) on delete cascade,
  fecha date not null,
  jugador text not null,
  posicion text,
  contexto text not null,
  test_bloque text not null,
  variable text not null,
  valor double precision,
  unidad text,
  disponible boolean default true,
  peso_original double precision,
  peso_usado double precision,
  nota_variable double precision,
  clasificacion text,
  fuente text default 'app',
  updated_at timestamp with time zone default now(),
  unique(session_id, jugador, test_bloque, variable)
);

create table if not exists public.test_scores (
  id uuid primary key default gen_random_uuid(),
  session_id uuid not null references public.test_sessions(id) on delete cascade,
  fecha date not null,
  jugador text not null,
  posicion text,
  contexto text not null,
  capacidad text not null,
  nota_final double precision,
  clasificacion text,
  variables_usadas integer,
  variables_esperadas integer,
  updated_at timestamp with time zone default now(),
  unique(session_id, jugador, capacidad)
);

create table if not exists public.elite_references (
  id bigint generated always as identity primary key,
  contexto text not null,
  capacidad text not null,
  variable text not null,
  unidad text,
  direction text not null,
  elite_value double precision,
  editable_notes text,
  updated_at timestamp with time zone default now(),
  unique(contexto, capacidad, variable)
);

alter table public.test_sessions enable row level security;
alter table public.test_player_context enable row level security;
alter table public.test_results enable row level security;
alter table public.test_scores enable row level security;
alter table public.elite_references enable row level security;

drop policy if exists "test_sessions_select" on public.test_sessions;
create policy "test_sessions_select" on public.test_sessions for select using (true);
drop policy if exists "test_sessions_insert" on public.test_sessions;
create policy "test_sessions_insert" on public.test_sessions for insert with check (true);
drop policy if exists "test_sessions_update" on public.test_sessions;
create policy "test_sessions_update" on public.test_sessions for update using (true) with check (true);
drop policy if exists "test_sessions_delete" on public.test_sessions;
create policy "test_sessions_delete" on public.test_sessions for delete using (true);

drop policy if exists "test_player_context_select" on public.test_player_context;
create policy "test_player_context_select" on public.test_player_context for select using (true);
drop policy if exists "test_player_context_insert" on public.test_player_context;
create policy "test_player_context_insert" on public.test_player_context for insert with check (true);
drop policy if exists "test_player_context_update" on public.test_player_context;
create policy "test_player_context_update" on public.test_player_context for update using (true) with check (true);
drop policy if exists "test_player_context_delete" on public.test_player_context;
create policy "test_player_context_delete" on public.test_player_context for delete using (true);

drop policy if exists "test_results_select" on public.test_results;
create policy "test_results_select" on public.test_results for select using (true);
drop policy if exists "test_results_insert" on public.test_results;
create policy "test_results_insert" on public.test_results for insert with check (true);
drop policy if exists "test_results_update" on public.test_results;
create policy "test_results_update" on public.test_results for update using (true) with check (true);
drop policy if exists "test_results_delete" on public.test_results;
create policy "test_results_delete" on public.test_results for delete using (true);

drop policy if exists "test_scores_select" on public.test_scores;
create policy "test_scores_select" on public.test_scores for select using (true);
drop policy if exists "test_scores_insert" on public.test_scores;
create policy "test_scores_insert" on public.test_scores for insert with check (true);
drop policy if exists "test_scores_update" on public.test_scores;
create policy "test_scores_update" on public.test_scores for update using (true) with check (true);
drop policy if exists "test_scores_delete" on public.test_scores;
create policy "test_scores_delete" on public.test_scores for delete using (true);

drop policy if exists "elite_references_select" on public.elite_references;
create policy "elite_references_select" on public.elite_references for select using (true);
drop policy if exists "elite_references_insert" on public.elite_references;
create policy "elite_references_insert" on public.elite_references for insert with check (true);
drop policy if exists "elite_references_update" on public.elite_references;
create policy "elite_references_update" on public.elite_references for update using (true) with check (true);
drop policy if exists "elite_references_delete" on public.elite_references;
create policy "elite_references_delete" on public.elite_references for delete using (true);

NOTIFY pgrst, 'reload schema';


-- Carga inicial opcional de referencias élite editables.
insert into public.elite_references (contexto, capacidad, variable, unidad, direction, elite_value, editable_notes)
values
('Profesional', 'Salto', 'CMJ altura', 'cm', 'higher', 50.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'Salto', 'RSI mod', 'u.a.', 'higher', 0.8, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'Salto', 'Potencia relativa CMJ', 'W/kg', 'higher', 55.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'Fuerza', '1RM relativa', 'kg/kg', 'higher', 2.2, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'Fuerza', 'L0 relativa', 'kg/kg', 'higher', 2.4, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'Fuerza', 'Área C-V', 'u.a.', 'higher', 220.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'Fuerza', 'V0 C-V', 'm/s', 'higher', 2.8, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'Fuerza', '1RM absoluta', 'kg', 'higher', 170.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'Aceleración', '0-5 m', 's', 'lower', 1.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'Aceleración', '0-10 m', 's', 'lower', 1.72, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'Aceleración', 'F0 rel.', 'N/kg', 'higher', 8.6, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'Aceleración', 'RFmax', '%', 'higher', 48.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'Aceleración', 'Pmax rel.', 'W/kg', 'higher', 20.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'Velocidad', 'Velocidad máxima', 'm/s', 'higher', 9.5, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'Velocidad', '20-30 m', 's', 'lower', 1.08, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'Velocidad', 'V0', 'm/s', 'higher', 9.5, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'Velocidad', '0-30 m', 's', 'lower', 4.05, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'Velocidad', 'Pmax rel.', 'W/kg', 'higher', 20.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'Capacidad intermitente', 'VIFT', 'km/h', 'higher', 22.5, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'Capacidad intermitente', 'VO2max estimado', 'ml/kg/min', 'higher', 60.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'Capacidad intermitente', 'Distancia total 30-15', 'm', 'higher', 3800.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'Capacidad intermitente', 'FC recuperación 1''', 'ppm', 'higher', 35.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'Capacidad intermitente', 'RPE final', '0-10', 'target', null, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'Capacidad intermitente', 'FC máxima alcanzada (%)', '%', 'higher', 95.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'RSA', 'Tiempo medio RSA', 's', 'lower', 4.25, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'RSA', '% decremento RSA', '%', 'lower', 3.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'RSA', 'Mejor sprint RSA', 's', 'lower', 4.1, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'RSA', 'Peor sprint RSA', 's', 'lower', 4.45, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Profesional', 'RSA', 'Tiempo total RSA', 's', 'lower', 25.5, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'Salto', 'CMJ altura', 'cm', 'higher', 45.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'Salto', 'RSI mod', 'u.a.', 'higher', 0.7, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'Salto', 'Potencia relativa CMJ', 'W/kg', 'higher', 50.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'Fuerza', '1RM relativa', 'kg/kg', 'higher', 1.9, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'Fuerza', 'L0 relativa', 'kg/kg', 'higher', 2.1, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'Fuerza', 'Área C-V', 'u.a.', 'higher', 190.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'Fuerza', 'V0 C-V', 'm/s', 'higher', 2.6, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'Fuerza', '1RM absoluta', 'kg', 'higher', 145.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'Aceleración', '0-5 m', 's', 'lower', 1.05, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'Aceleración', '0-10 m', 's', 'lower', 1.8, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'Aceleración', 'F0 rel.', 'N/kg', 'higher', 8.2, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'Aceleración', 'RFmax', '%', 'higher', 46.5, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'Aceleración', 'Pmax rel.', 'W/kg', 'higher', 18.8, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'Velocidad', 'Velocidad máxima', 'm/s', 'higher', 9.1, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'Velocidad', '20-30 m', 's', 'lower', 1.12, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'Velocidad', 'V0', 'm/s', 'higher', 9.2, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'Velocidad', '0-30 m', 's', 'lower', 4.2, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'Velocidad', 'Pmax rel.', 'W/kg', 'higher', 18.8, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'Capacidad intermitente', 'VIFT', 'km/h', 'higher', 21.5, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'Capacidad intermitente', 'VO2max estimado', 'ml/kg/min', 'higher', 57.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'Capacidad intermitente', 'Distancia total 30-15', 'm', 'higher', 3350.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'Capacidad intermitente', 'FC recuperación 1''', 'ppm', 'higher', 32.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'Capacidad intermitente', 'RPE final', '0-10', 'target', null, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'Capacidad intermitente', 'FC máxima alcanzada (%)', '%', 'higher', 95.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'RSA', 'Tiempo medio RSA', 's', 'lower', 4.4, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'RSA', '% decremento RSA', '%', 'lower', 4.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'RSA', 'Mejor sprint RSA', 's', 'lower', 4.25, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'RSA', 'Peor sprint RSA', 's', 'lower', 4.65, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Semi-profesional', 'RSA', 'Tiempo total RSA', 's', 'lower', 26.4, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'Salto', 'CMJ altura', 'cm', 'higher', 40.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'Salto', 'RSI mod', 'u.a.', 'higher', 0.6, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'Salto', 'Potencia relativa CMJ', 'W/kg', 'higher', 45.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'Fuerza', '1RM relativa', 'kg/kg', 'higher', 1.6, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'Fuerza', 'L0 relativa', 'kg/kg', 'higher', 1.8, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'Fuerza', 'Área C-V', 'u.a.', 'higher', 160.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'Fuerza', 'V0 C-V', 'm/s', 'higher', 2.4, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'Fuerza', '1RM absoluta', 'kg', 'higher', 120.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'Aceleración', '0-5 m', 's', 'lower', 1.1, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'Aceleración', '0-10 m', 's', 'lower', 1.9, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'Aceleración', 'F0 rel.', 'N/kg', 'higher', 7.9, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'Aceleración', 'RFmax', '%', 'higher', 45.5, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'Aceleración', 'Pmax rel.', 'W/kg', 'higher', 17.6, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'Velocidad', 'Velocidad máxima', 'm/s', 'higher', 8.8, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'Velocidad', '20-30 m', 's', 'lower', 1.18, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'Velocidad', 'V0', 'm/s', 'higher', 8.9, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'Velocidad', '0-30 m', 's', 'lower', 4.35, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'Velocidad', 'Pmax rel.', 'W/kg', 'higher', 17.6, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'Capacidad intermitente', 'VIFT', 'km/h', 'higher', 20.5, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'Capacidad intermitente', 'VO2max estimado', 'ml/kg/min', 'higher', 54.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'Capacidad intermitente', 'Distancia total 30-15', 'm', 'higher', 3000.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'Capacidad intermitente', 'FC recuperación 1''', 'ppm', 'higher', 28.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'Capacidad intermitente', 'RPE final', '0-10', 'target', null, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'Capacidad intermitente', 'FC máxima alcanzada (%)', '%', 'higher', 93.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'RSA', 'Tiempo medio RSA', 's', 'lower', 4.6, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'RSA', '% decremento RSA', '%', 'lower', 5.0, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'RSA', 'Mejor sprint RSA', 's', 'lower', 4.4, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'RSA', 'Peor sprint RSA', 's', 'lower', 4.9, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.'),
('Amateur', 'RSA', 'Tiempo total RSA', 's', 'lower', 27.6, 'Valor élite predeterminado según los baremos internos iniciales del documento TESTS PRETEMPORADA.')
on conflict (contexto, capacidad, variable) do nothing;

NOTIFY pgrst, 'reload schema';
