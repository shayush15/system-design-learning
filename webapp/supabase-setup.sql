-- Run this once in Supabase Dashboard -> SQL Editor -> New Query

create table if not exists public.topic_progress (
  user_id uuid not null references auth.users(id) on delete cascade,
  slug text not null,
  completed boolean not null default false,
  confidence text not null default 'review' check (confidence in ('review', 'solid', 'mastered')),
  notes text not null default '',
  updated_at timestamptz not null default now(),
  primary key (user_id, slug)
);

alter table public.topic_progress enable row level security;

grant usage on schema public to authenticated;
grant select, insert, update, delete on public.topic_progress to authenticated;

create policy "Users can read own progress"
  on public.topic_progress for select
  using (auth.uid() = user_id);

create policy "Users can insert own progress"
  on public.topic_progress for insert
  with check (auth.uid() = user_id);

create policy "Users can update own progress"
  on public.topic_progress for update
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

create policy "Users can delete own progress"
  on public.topic_progress for delete
  using (auth.uid() = user_id);
