create table public.garments (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users(id) on delete cascade,
    garment_type text not null check (garment_type in ('shirt', 'pants', 'jacket', 'shoes', 'accessory')),
    color text,
    pattern text,
    formality text,
    created_at timestamptz not null default now(),
    unique (user_id, id)
);

create table public.outfits (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users(id) on delete cascade,
    name text not null check (length(trim(name)) > 0),
    created_at timestamptz not null default now(),
    unique (user_id, id)
);

create table public.outfit_garments (
    user_id uuid not null references auth.users(id) on delete cascade,
    outfit_id uuid not null,
    garment_id uuid not null,
    primary key (user_id, outfit_id, garment_id),
    foreign key (user_id, outfit_id)
        references public.outfits(user_id, id) on delete cascade,
    foreign key (user_id, garment_id)
        references public.garments(user_id, id) on delete restrict
);

create index garments_user_id_created_at_idx on public.garments(user_id, created_at desc);
create index outfits_user_id_created_at_idx on public.outfits(user_id, created_at desc);
create index outfit_garments_user_garment_idx on public.outfit_garments(user_id, garment_id);

alter table public.garments enable row level security;
alter table public.outfits enable row level security;
alter table public.outfit_garments enable row level security;

create policy garments_owner_access on public.garments
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

create policy outfits_owner_access on public.outfits
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

create policy outfit_garments_owner_access on public.outfit_garments
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

grant select, insert, update, delete on public.garments, public.outfits, public.outfit_garments
    to authenticated, service_role;
