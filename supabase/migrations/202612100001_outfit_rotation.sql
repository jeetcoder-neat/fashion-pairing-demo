create table public.outfit_rotation (
    user_id uuid not null references auth.users(id) on delete cascade,
    outfit_id uuid not null,
    last_worn_date date not null,
    primary key (user_id, outfit_id),
    foreign key (user_id, outfit_id)
        references public.outfits(user_id, id) on delete cascade
);

alter table public.outfit_rotation enable row level security;

create policy outfit_rotation_owner_access on public.outfit_rotation
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

grant select, insert, update, delete on public.outfit_rotation to authenticated, service_role;
