-- بحث الأبيات: تكتب بيت أو جزء منه ويطلع لك الكتاب والصفحة.
-- يبحث في نفس جدول midad_pages (صفحات كل الكتب النصية)، بفهرس ثاني يساوي حروف الشعر الشعبي
-- والفارسية بالعربية (چ=ك، گ=ق، ڤ=ف، پ=ب، ژ=ز، ک=ك، ی=ي)، لأن midad_norm يشيلها فتنقسم الكلمة.

create or replace function public.midad_vnorm(s text) returns text
language sql immutable parallel safe cost 2000 set search_path to 'public'
as $$ select public.midad_norm(translate(s, 'چگڤپژکیۀەڨ', 'كقفبزكيههق')) $$;

-- the forms a typed word takes in the books: with و ف ب ل ك before it, «لل» for «ال» after ل,
-- and without a و or ف that was typed before it
create or replace function public.midad_vforms(w text) returns text[]
language plpgsql immutable set search_path to 'public'
as $$
declare b text[] := array[w]; o text[] := '{}'; x text;
begin
  if length(w) < 2 then return array[w]; end if;
  if length(w) >= 4 and left(w, 1) in ('و', 'ف') then b := b || substr(w, 2); end if;
  foreach x in array b loop
    o := o || x || ('و' || x) || ('ف' || x) || ('ب' || x) || ('ل' || x) || ('ك' || x);
    if x like 'ال%' and length(x) > 3 then o := o || ('لل' || substr(x, 3)) || ('ولل' || substr(x, 3)) || ('فلل' || substr(x, 3)); end if;
  end loop;
  return array(select distinct f from unnest(o) f);
end $$;

-- the words one after another
create or replace function public.midad_vphrase(ws text[]) returns tsquery
language sql immutable set search_path to 'public'
as $$ select nullif(array_to_string(array(
  select '(' || array_to_string(public.midad_vforms(w), '|') || ')' from unnest(ws) with ordinality a(w, i) order by i), ' <-> '), '')::tsquery $$;

-- 1) the typed words in the same order (exact = true)
-- 2) when the verse has a wrong or missing word: pages that have a run of 2–4 of its words, and all its
--    words but one within the length of the verse (exact = false, score = how many of the words)
-- pri: books listed first (the poetry section); books: search only these
create or replace function public.midad_verse_find(q text, books text[] default null, pri text[] default null,
  lim integer default 20, off integer default 0)
returns table(bk text, u integer, p integer, t text, exact boolean, score integer, total bigint, nb bigint, part boolean)
language plpgsql stable set search_path to 'public'
as $function$
#variable_conflict use_column
declare
  ws text[]; m int; tq tsquery; t0 timestamptz := clock_timestamp(); cut boolean := false; r record;
  rb text[] := '{}'; ru int[] := '{}'; rx boolean[] := '{}'; rs int[] := '{}';
  stop text[] := array['في','من','على','علي','عن','الى','الي','يا','ما','لا','لم','لن','ان','او','ثم','قد','هو','هي','كل','اذا','بها','به','له','لها','مع','ذا','لي','بي','قد','وما','ولا','فلا','يوم'];
  sig int[] := '{}'; fa text[] := '{}'; fq int[] := '{}'; f text; csz int; ch text[] := '{}'; need int; best int; k int; i int;
begin
  ws := array(select x from regexp_split_to_table(trim(public.midad_vnorm(coalesce(q, ''))), '\s+') x where x <> '');
  ws := ws[1:16];
  m := coalesce(array_length(ws, 1), 0);
  if m = 0 or (m = 1 and length(ws[1]) < 3) then return; end if;

  tq := public.midad_vphrase(ws);
  -- execute: with the query written in, the planner takes the index (a cursor with a parameter read the whole table)
  for r in execute 'select x.bk, x.u from public.midad_pages x where to_tsvector(''simple'', public.midad_vnorm(x.t)) @@ $1 and ($2 is null or x.bk = any($2))'
      using tq, books loop
    rb := rb || r.bk; ru := ru || r.u; rx := rx || true; rs := rs || m;
    if clock_timestamp() - t0 > interval '4 seconds' then cut := true; exit; end if;
  end loop;

  -- the words that count in step 2: two letters or more, not the little ones like «في» and «يا»
  for i in 1 .. m loop
    -- a word that comes twice in the verse counts once
    if length(ws[i]) >= 2 and not ws[i] = any(stop) and not ws[i] = any(coalesce(ws[1:i - 1], '{}')) then
      sig := sig || i;
      foreach f in array public.midad_vforms(ws[i]) loop fa := fa || f; fq := fq || i; end loop;
    end if;
  end loop;
  -- all of them for a short verse, all but one for a longer one
  need := coalesce(array_length(sig, 1), 0); if need > 3 then need := need - 1; end if;
  -- only when the words in order found nothing: a verse found as typed needs no near ones
  if need >= 3 and not cut and coalesce(array_length(rb, 1), 0) = 0 then
    csz := case when m <= 5 then 2 when m <= 8 then 3 else 4 end;
    for i in 1 .. m - csz + 1 loop
      -- a run counts when it has two words of three letters or more that are not little words
      if (select count(*) from unnest(ws[i:i + csz - 1]) w where length(w) >= 3 and not w = any(stop)) >= 2 then
        ch := ch || ('(' || public.midad_vphrase(ws[i:i + csz - 1])::text || ')');
      end if;
    end loop;
    if array_length(ch, 1) is not null then
      tq := array_to_string(ch, ' | ')::tsquery;
      for r in execute 'select x.bk, x.u, x.t from public.midad_pages x where to_tsvector(''simple'', public.midad_vnorm(x.t)) @@ $1 and ($2 is null or x.bk = any($2))'
          using tq, books loop
        if exists (select 1 from unnest(rb, ru) s(b, uu) where s.b = r.bk and s.uu = r.u) then continue; end if;
        -- the most of the verse's words found in any stretch as long as the verse and three words more
        with h as (select a.pos, ff.q from unnest(regexp_split_to_array(public.midad_vnorm(r.t), ' ')) with ordinality a(w, pos)
                   join unnest(fa, fq) ff(f, q) on ff.f = a.w)
        select max(c) into best from (select count(distinct h2.q) c from h h1 join h h2 on h2.pos between h1.pos and h1.pos + m + 3 group by h1.pos) z;
        if coalesce(best, 0) >= need then rb := rb || r.bk; ru := ru || r.u; rx := rx || false; rs := rs || best; end if;
        k := coalesce(array_length(rb, 1), 0);
        if clock_timestamp() - t0 > interval '6 seconds' or k >= 2000 then cut := true; exit; end if;
      end loop;
    end if;
  end if;

  return query with mm as (select * from unnest(rb, ru, rx, rs) z(bk, u, ex, sc)),
    o as (select mm.*, count(*) over () tot from mm
          order by mm.ex desc, (pri is not null and mm.bk = any(pri)) desc, mm.sc desc, mm.bk, mm.u
          limit least(greatest(lim, 1), 50) offset greatest(off, 0))
    select o.bk, o.u, x.p, x.t, o.ex, o.sc, o.tot, (select count(distinct mm.bk) from mm), cut
    from o join public.midad_pages x on x.bk = o.bk and x.u = o.u
    order by o.ex desc, (pri is not null and o.bk = any(pri)) desc, o.sc desc, o.bk, o.u;
end $function$;

revoke execute on function public.midad_verse_find(text, text[], text[], integer, integer) from anon, public;
grant execute on function public.midad_verse_find(text, text[], text[], integer, integer) to authenticated;

-- the index for the search above (built once; new pages go into it by themselves)
create index if not exists midad_pages_vfts on public.midad_pages using gin (to_tsvector('simple', public.midad_vnorm(t)));
