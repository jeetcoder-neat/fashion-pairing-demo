alter table public.garment_image_usage
    drop constraint garment_image_usage_image_count_check,
    add constraint garment_image_usage_image_count_check
        check (image_count between 0 and 5);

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
        where public.garment_image_usage.image_count < 5
    returning image_count into v_count;

    if v_count is null then
        return jsonb_build_object('allowed', false, 'remaining', 0, 'resets_at', v_reset);
    end if;
    return jsonb_build_object('allowed', true, 'remaining', 5 - v_count, 'resets_at', v_reset);
end;
$$;
