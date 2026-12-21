-- مشكاة: الدخول كضيف (ديسمبر ٢٠٢٦). الصقه كامل في SQL Editor واضغط Run مرة وحدة. آمن إذا انشغّل أكثر من مرة.
-- الضيف (بدون حساب، دور anon) يقرا المكتبة بس: قائمة الكتب، ملفات الكتب، صفحاتها، الأحاديث، والبحث فيها.
-- ما ينعطى أي كتابة: ولا ملاحظات (midad_user_books) ولا Claude (midad_ai_take) ولا رفع كتب. ملاحظاته تنحفظ على جهازه بس.
-- للرجوع: شغّل الجزء اللي تحت «للتراجع» آخر الملف.

-- ١) قائمة الكتب
drop policy if exists "guests read the library" on public.midad_books;
create policy "guests read the library" on public.midad_books for select to anon using (true);

-- ٢) صفحات الكتب النصية والأحاديث (للبحث في الكتب والأحاديث والأبيات)
do $$
declare t text;
begin
  foreach t in array array['midad_pages', 'midad_hadith'] loop
    if to_regclass('public.' || t) is not null then
      execute format('grant select on public.%I to anon', t);
      execute format('drop policy if exists "guests read" on public.%I', t);
      execute format('create policy "guests read" on public.%I for select to anon using (true)', t);
    end if;
  end loop;
end $$;

-- ٣) ملفات الكتب: بس الملفات المسجّلة في midad_books، وملف الأقسام
drop policy if exists "midad: guests read library books" on storage.objects;
create policy "midad: guests read library books" on storage.objects for select to anon
  using (bucket_id = 'midad-books' and (name = '_meta/categories.json'
         or exists (select 1 from public.midad_books b where b.storage_path = name)));

-- فهرس صغير عشان فحص «الملف مسجّل في المكتبة» يكون سريع
create index if not exists midad_books_storage_path on public.midad_books (storage_path);

-- ٤) دوال البحث (كلها تشتغل بصلاحيات اللي يطلبها، فالقراءة بس)
do $$
declare f text;
begin
  foreach f in array array[
    'public.midad_hadith_search(text, text[], text, integer, integer)',
    'public.midad_hadith_topic(jsonb, text[], text[], integer, integer)',
    'public.midad_pages_find(text[], text[], integer, integer)',
    'public.midad_verse_find(text, text[], text[], integer, integer)'
  ] loop
    if to_regprocedure(f) is not null then execute 'grant execute on function ' || f || ' to anon'; end if;
  end loop;
end $$;

-- تقرير: المتوقع anon يقرا الجداول الأربعة، وما يكتب في أي جدول
select c.relname as table_name,
       has_table_privilege('anon', c.oid, 'select') as anon_select_grant,
       exists (select 1 from pg_policies p where p.schemaname = 'public' and p.tablename = c.relname and 'anon' = any (p.roles) and p.cmd = 'SELECT') as anon_read_policy,
       exists (select 1 from pg_policies p where p.schemaname = 'public' and p.tablename = c.relname and 'anon' = any (p.roles) and p.cmd <> 'SELECT') as anon_write_policy
from pg_class c join pg_namespace n on n.oid = c.relnamespace
where n.nspname = 'public' and c.relkind = 'r' and c.relname like 'midad%'
order by 1;

-- للتراجع (إذا تبي تسكّر الدخول كضيف):
-- drop policy if exists "guests read the library" on public.midad_books;
-- drop policy if exists "guests read" on public.midad_pages;   revoke select on public.midad_pages from anon;
-- drop policy if exists "guests read" on public.midad_hadith;  revoke select on public.midad_hadith from anon;
-- drop policy if exists "midad: guests read library books" on storage.objects;  drop index if exists public.midad_books_storage_path;
-- revoke execute on function public.midad_hadith_topic(jsonb, text[], text[], integer, integer) from anon;
-- revoke execute on function public.midad_pages_find(text[], text[], integer, integer) from anon;
-- revoke execute on function public.midad_verse_find(text, text[], text[], integer, integer) from anon;
