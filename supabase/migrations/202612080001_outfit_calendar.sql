create table public.calendar_days (
    user_id uuid not null references auth.users(id) on delete cascade,
    calendar_date date not null,
    outfit_id uuid not null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    primary key (user_id, calendar_date),
    foreign key (user_id, outfit_id)
        references public.outfits(user_id, id) on delete cascade
);

create function public.set_calendar_day_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
    new.updated_at := now();
    return new;
end;
$$;

create trigger calendar_days_updated_at
    before update on public.calendar_days
    for each row execute function public.set_calendar_day_updated_at();

alter table public.calendar_days enable row level security;

create policy calendar_days_owner_access on public.calendar_days
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

grant select, insert, update, delete on public.calendar_days to authenticated, service_role;
