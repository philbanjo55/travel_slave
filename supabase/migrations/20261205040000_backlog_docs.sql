-- Phil's backlog as a markdown document he can ask about (5 Dec 2026: "Make it a markdown file we save and update to
-- my database so I can ask and get updates from it"). Same text as docs/BACKLOG.md. Backend only (RLS on, no policy).
-- Update: upsert key 'backlog' with the file's text whenever docs/BACKLOG.md changes.
create table if not exists public.backlog_docs (
  key text primary key,
  body text not null,
  updated_at timestamptz not null default now()
);
comment on table public.backlog_docs is 'Phil''s backlog (markdown), mirror of docs/BACKLOG.md; key backlog.';
