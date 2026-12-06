create function public.save_outfit_with_garments(
    p_user_id uuid,
    p_name text,
    p_shirt_id uuid,
    p_pants_id uuid
)
returns uuid
language plpgsql
as $$
declare
    new_outfit_id uuid;
begin
    if not exists (
        select 1 from public.garments
        where id = p_shirt_id and user_id = p_user_id and garment_type = 'shirt'
    ) or not exists (
        select 1 from public.garments
        where id = p_pants_id and user_id = p_user_id and garment_type = 'pants'
    ) then
        raise exception 'Invalid outfit garments';
    end if;

    insert into public.outfits (user_id, name)
    values (p_user_id, p_name)
    returning id into new_outfit_id;

    insert into public.outfit_garments (user_id, outfit_id, garment_id)
    values (p_user_id, new_outfit_id, p_shirt_id), (p_user_id, new_outfit_id, p_pants_id);

    return new_outfit_id;
end;
$$;

revoke all on function public.save_outfit_with_garments(uuid, text, uuid, uuid) from public, anon, authenticated;
grant execute on function public.save_outfit_with_garments(uuid, text, uuid, uuid) to service_role;
