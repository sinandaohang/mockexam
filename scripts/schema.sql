-- ============================================================
-- 司南导航 · 题库 schema
-- 在 Supabase Dashboard → SQL Editor 里整段粘贴运行即可（可重复运行）。
-- ============================================================

create extension if not exists pgcrypto;

-- ---------- 表 ----------

create table if not exists public.papers (
  id               uuid primary key default gen_random_uuid(),
  source_paper_id  text unique not null,          -- 源系统 paper_id，导入幂等键
  exam_id          text,
  title            text not null,
  year             int,
  region           text,
  category         text default '行测',
  total_questions  int,
  duration_minutes int,
  is_free          boolean not null default true,
  status           text not null default 'draft' check (status in ('draft','published')),
  source           text default 'qihe',
  created_at       timestamptz not null default now(),
  updated_at       timestamptz not null default now()
);

create table if not exists public.sections (
  id                uuid primary key default gen_random_uuid(),
  paper_id          uuid not null references public.papers(id) on delete cascade,
  source_section_id text,
  name              text not null,
  sort              int not null,
  question_count    int,
  start_question_no int,
  unique (paper_id, sort)
);

create table if not exists public.materials (
  id                 uuid primary key default gen_random_uuid(),
  paper_id           uuid not null references public.papers(id) on delete cascade,
  source_material_id text not null,
  title              text,
  content            text,                          -- html（图片已改写）
  unique (paper_id, source_material_id)
);

create table if not exists public.questions (
  id                 uuid primary key default gen_random_uuid(),
  paper_id           uuid not null references public.papers(id) on delete cascade,
  section_id         uuid references public.sections(id) on delete set null,
  material_id        uuid references public.materials(id) on delete set null,
  source_question_id text,
  question_no        int not null,
  question_type      smallint not null default 1,   -- 1=单选
  stem               text,                          -- html（图片已改写）
  options            jsonb not null default '[]'::jsonb,  -- 有序 html 数组
  correct_options    smallint[] not null default '{}',     -- 正确项，0 基
  analysis           text,                          -- html（图片已改写）
  correct_rate       numeric,                       -- 源题目正确率 %
  is_objective       boolean default true,
  created_at         timestamptz not null default now(),
  unique (paper_id, question_no)
);

create index if not exists idx_questions_paper  on public.questions(paper_id);
create index if not exists idx_sections_paper   on public.sections(paper_id);
create index if not exists idx_materials_paper  on public.materials(paper_id);

-- ---------- RLS：已发布内容公开只读，写入仅 service_role ----------

alter table public.papers    enable row level security;
alter table public.sections  enable row level security;
alter table public.materials enable row level security;
alter table public.questions enable row level security;

drop policy if exists papers_read on public.papers;
create policy papers_read on public.papers
  for select using (status = 'published');

drop policy if exists sections_read on public.sections;
create policy sections_read on public.sections
  for select using (exists (
    select 1 from public.papers p where p.id = sections.paper_id and p.status = 'published'));

drop policy if exists materials_read on public.materials;
create policy materials_read on public.materials
  for select using (exists (
    select 1 from public.papers p where p.id = materials.paper_id and p.status = 'published'));

drop policy if exists questions_read on public.questions;
create policy questions_read on public.questions
  for select using (exists (
    select 1 from public.papers p where p.id = questions.paper_id and p.status = 'published'));

-- 注意：不加 insert/update/delete 策略 → 只有 service_role（绕过 RLS）能写。

-- ---------- 表权限（新项目 service_role 可能没有默认授权，需显式 GRANT） ----------
grant usage on schema public to anon, authenticated, service_role;
grant select on public.papers, public.sections, public.materials, public.questions to anon, authenticated;
grant all    on public.papers, public.sections, public.materials, public.questions to service_role;

-- ---------- Storage：公开图片 bucket ----------

insert into storage.buckets (id, name, public)
values ('question-images', 'question-images', true)
on conflict (id) do update set public = true;
