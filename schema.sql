-- 1. Create tables if they do not exist
create table if not exists public.todo_lists (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null check (char_length(trim(title)) > 0),
  created_at timestamptz not null default now()
);

create table if not exists public.todo_items (
  id uuid primary key default gen_random_uuid(),
  list_id uuid not null references public.todo_lists(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null check (char_length(trim(title)) > 0),
  notes text not null default '',
  is_done boolean not null default false,
  created_at timestamptz not null default now()
);

-- 2. Indexes for fast user-scoped and list-scoped queries
create index if not exists idx_todo_lists_user_id on public.todo_lists(user_id);
create index if not exists idx_todo_items_list_id on public.todo_items(list_id);
create index if not exists idx_todo_items_user_id on public.todo_items(user_id);

-- 3. Enable Row-Level Security (RLS) on both tables
alter table public.todo_lists enable row level security;
alter table public.todo_items enable row level security;

-- 4. Apply strict user-isolation RLS policies
drop policy if exists "Users manage own lists" on public.todo_lists;
drop policy if exists "Users manage own items" on public.todo_items;

create policy "Users manage own lists"
  on public.todo_lists
  for all
  to authenticated
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

create policy "Users manage own items"
  on public.todo_items
  for all
  to authenticated
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

-- 5. Verification query: both tables must return rowsecurity = true
select tablename, rowsecurity
from pg_tables
where schemaname = 'public'
  and tablename in ('todo_lists', 'todo_items');