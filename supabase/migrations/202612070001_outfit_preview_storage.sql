alter table public.outfits add column image_path text;

insert into storage.buckets (
    id, name, public, file_size_limit, allowed_mime_types
)
values (
    'outfit-previews',
    'outfit-previews',
    false,
    5242880,
    array['image/jpeg', 'image/png', 'image/webp']
)
on conflict (id) do update
set public = false,
    file_size_limit = excluded.file_size_limit,
    allowed_mime_types = excluded.allowed_mime_types;
