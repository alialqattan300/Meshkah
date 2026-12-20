-- مشكاة: تحديث الحماية (ديسمبر ٢٠٢٦). الصقه كامل في SQL Editor واضغط Run مرة وحدة.
-- آمن إذا انشغّل أكثر من مرة. supabase-setup.sql صار فيه نفس الشي للمشاريع الجديدة.

-- ١) الأدمن ما ينعطى إلا بعد ما يتأكد الإيميل
-- قبل: أي أحد يسجّل بإيميل المالك ينحط أدمن فوراً، حتى قبل ما يثبت إن الإيميل له.
create or replace function public.midad_grant_owner() returns trigger
language plpgsql security definer set search_path = ''
as $$
begin
  if new.email_confirmed_at is not null
     and lower(new.email) in ('ali.alqattan.aa@hotmail.com', 'ali.alqattan.aa@gmail.com') then
    insert into public.midad_admins (user_id) values (new.id) on conflict do nothing;
  end if;
  return new;
end $$;
revoke execute on function public.midad_grant_owner() from anon, authenticated, public;
drop trigger if exists midad_grant_owner on auth.users;
create trigger midad_grant_owner after insert or update of email_confirmed_at on auth.users
  for each row execute function public.midad_grant_owner();
-- يشيل أي أدمن إيميله للحين ما تأكد
delete from public.midad_admins a using auth.users u where u.id = a.user_id and u.email_confirmed_at is null;

-- ٢) الحد اليومي للذكاء الاصطناعي: الفحص والتسجيل بخطوة وحدة
-- قبل: لو أحد أرسل طلبات كثيرة بنفس اللحظة، كلها تعدّي الحد لأن العدّ يصير قبل التسجيل.
create or replace function public.midad_ai_take(user_limit integer, admin_limit integer, admin_only boolean default false)
returns text
language plpgsql volatile security definer set search_path = ''
as $$
declare
  uid uuid := auth.uid();
  is_admin boolean;
  n integer;
begin
  if uid is null then return 'not_granted'; end if;
  -- one request of the same user at a time, until this transaction ends
  perform pg_advisory_xact_lock(hashtext('midad_ai_take'), hashtext(uid::text));
  is_admin := exists (select 1 from public.midad_admins where user_id = uid);
  if admin_only and not is_admin then return 'not_granted'; end if;
  select count(*) into n from public.midad_ai_usage
    where user_id = uid and created_at > now() - interval '24 hours';
  if n >= least(case when is_admin then admin_limit else user_limit end, 1000) then return 'rate_limited'; end if;
  insert into public.midad_ai_usage (user_id) values (uid);
  return 'ok';
end $$;
revoke execute on function public.midad_ai_take(integer, integer, boolean) from anon, public;
grant execute on function public.midad_ai_take(integer, integer, boolean) to authenticated;

-- ٣) حذف الحساب من داخل التطبيق (Apple تطلبه لأي تطبيق فيه تسجيل)
-- يحذف حساب المستخدم نفسه بس، ومعه ملاحظاته وسجل استخدامه (on delete cascade).
-- الكتب اللي أضافها الأدمن تبقى للمكتبة (added_by يصير فاضي).
create or replace function public.midad_delete_me() returns void
language plpgsql volatile security definer set search_path = ''
as $$
declare uid uuid := auth.uid();
begin
  if uid is null then raise exception 'not signed in'; end if;
  begin
    update storage.objects set owner = null where owner = uid;
  exception when others then null; -- older storage schemas: nothing to unlink
  end;
  delete from auth.users where id = uid;
end $$;
revoke execute on function public.midad_delete_me() from anon, public;
grant execute on function public.midad_delete_me() to authenticated;

-- ٤) بحث الأبيات للمسجّلين بس (مثل باقي المكتبة)
do $$ begin
  if to_regprocedure('public.midad_verse_find(text, text[], text[], integer, integer)') is not null then
    revoke execute on function public.midad_verse_find(text, text[], text[], integer, integer) from anon, public;
    grant execute on function public.midad_verse_find(text, text[], text[], integer, integer) to authenticated;
  end if;
end $$;

-- ٥) جداول midad_pages و midad_hadith: المسجّل يقرا، والأدمن بس يكتب
-- هالجدولين موب موجودين في supabase-setup.sql، فما كان واضح منو يقدر يكتب فيهم.
-- هذا يشيل أي سياسات قديمة عليهم ويحط السياسات الصحيحة.
do $$
declare t text; p record;
begin
  foreach t in array array['midad_pages', 'midad_hadith'] loop
    if to_regclass('public.' || t) is not null then
      for p in select policyname from pg_policies where schemaname = 'public' and tablename = t loop
        execute format('drop policy %I on public.%I', p.policyname, t);
      end loop;
      execute format('alter table public.%I enable row level security', t);
      execute format('revoke all on public.%I from anon', t);
      execute format('create policy "signed-in users read" on public.%I for select to authenticated using (true)', t);
      execute format('create policy "admins add" on public.%I for insert to authenticated with check ((select public.midad_is_admin()))', t);
      execute format('create policy "admins edit" on public.%I for update to authenticated using ((select public.midad_is_admin())) with check ((select public.midad_is_admin()))', t);
      execute format('create policy "admins delete" on public.%I for delete to authenticated using ((select public.midad_is_admin()))', t);
    end if;
  end loop;
end $$;

-- ٦) تقرير: الدوال اللي تشتغل بصلاحيات أعلى من المستخدم (security definer)، ومنو يقدر يشغّلها.
-- المتوقع: midad_is_admin, midad_grant_owner, midad_ai_take, midad_delete_me بس.
-- لو طلع غيرها (مثل midad_hadith_search أو midad_pages_find)، دز لي تعريفها.
select p.proname as function_name,
       p.prosecdef as security_definer,
       has_function_privilege('anon', p.oid, 'execute') as anon_can_run
from pg_proc p join pg_namespace n on n.oid = p.pronamespace
where n.nspname = 'public' and p.proname like 'midad%'
order by p.prosecdef desc, p.proname;
