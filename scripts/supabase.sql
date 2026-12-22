-- Prepara o Supabase para a página pública. Rode uma vez, inteiro, no SQL Editor. Não precisa mudar nada.
-- Cria um espaço (schema) e um usuário que só enxerga esse espaço. A última linha mostra a senha dele.

create extension if not exists vector with schema extensions;
create schema esocial;

do $$
declare
    senha text := replace(gen_random_uuid()::text || gen_random_uuid()::text, '-', '');
begin
    execute format('create role esocial_app login connection limit 20 password %L', senha);
    perform set_config('esocial.senha', senha, false);
end $$;

grant usage, create on schema esocial to esocial_app;
grant usage on schema extensions to esocial_app;
alter role esocial_app set search_path = esocial, extensions;

-- "tabelas_de_fora" deve ser 0: o usuário novo não lê nenhuma tabela de outro projeto.
select
    current_setting('esocial.senha') as senha,
    (
        select count(*)
        from pg_class c join pg_namespace n on n.oid = c.relnamespace
        where c.relkind in ('r', 'v', 'm', 'p', 'f')
            and n.nspname not in ('pg_catalog', 'information_schema', 'extensions', 'esocial')
            and has_schema_privilege('esocial_app', n.oid, 'usage')
            and has_table_privilege('esocial_app', c.oid, 'select')
    ) as tabelas_de_fora;
