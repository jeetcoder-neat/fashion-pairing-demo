alter table public.garments
    add column image_path text,
    add column mannequin text check (mannequin in ('female', 'male'));

insert into storage.buckets (id, name, public)
values ('garment-thumbnails', 'garment-thumbnails', false)
on conflict (id) do update set public = false;

create table public.garment_image_usage (
    user_id uuid not null references auth.users(id) on delete cascade,
    usage_date date not null,
    image_count integer not null default 0 check (image_count between 0 and 2),
    primary key (user_id, usage_date)
);
alter table public.garment_image_usage enable row level security;

create or replace function public.reserve_garment_image(p_user_id uuid)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare
    v_count integer;
    v_reset timestamptz := ((now() at time zone 'UTC')::date + 1) at time zone 'UTC';
begin
    insert into public.garment_image_usage (user_id, usage_date, image_count)
    values (p_user_id, (now() at time zone 'UTC')::date, 1)
    on conflict (user_id, usage_date) do update
        set image_count = public.garment_image_usage.image_count + 1
        where public.garment_image_usage.image_count < 2
    returning image_count into v_count;

    if v_count is null then
        return jsonb_build_object('allowed', false, 'remaining', 0, 'resets_at', v_reset);
    end if;
    return jsonb_build_object('allowed', true, 'remaining', 2 - v_count, 'resets_at', v_reset);
end;
$$;

create or replace function public.release_garment_image(p_user_id uuid)
returns void language sql security definer set search_path = '' as $$
    update public.garment_image_usage
    set image_count = greatest(image_count - 1, 0)
    where user_id = p_user_id and usage_date = (now() at time zone 'UTC')::date;
$$;

revoke all on function public.reserve_garment_image(uuid) from public, anon, authenticated;
revoke all on function public.release_garment_image(uuid) from public, anon, authenticated;
grant execute on function public.reserve_garment_image(uuid) to service_role;
grant execute on function public.release_garment_image(uuid) to service_role;
