# كتب الحديث من OpenITI

مقسومة لكل جزء بـ `tools/bihar/split.py <ملف OpenITI> <مجلد> <اسم الكتاب>`، والقائمة في `index.json`. زر «أضف كتب الحديث» في المكتبة (لصاحبها بس) يرفع أي جزء مو موجود.

| الكتاب | ملف OpenITI |
|---|---|
| من لا يحضره الفقيه (٤ أجزاء) | 0400AH/…/0381IbnBabawayhSaduq.ManLaYahduruhuFaqih.Shia001149Vols-ara1.mARkdown |
| تهذيب الأحكام | 0475AH/…/0460ShaykhTusi.TahdhibAhkam.Shia001161Vols-ara1.completed |
| الاستبصار | 0475AH/…/0460ShaykhTusi.Istibsar.Shia001157Vols-ara1.completed |
| المحاسن | 0275AH/…/0274AhmadBarqi.Mahasin.Shia001115Vols-ara1 |
| بصائر الدرجات | 0300AH/…/0290IbnHasanSaffar.BasairDarajat.Shia001117-ara1 |
| وسائل الشيعة (آل البيت، ٣٠ جزءاً) | 1125AH/…/1104IbnHasanHurrCamili.WasailShica.Shia001187Vols-ara1 |
| مستدرك الوسائل | 1325AH/…/1320NuriTabarsi.MustadrakWasail.Shia001237Vols-ara1.mARkdown |
| تفسير القمي | 0350AH/…/0329IbnIbrahimQummi.Tafsir.Shia002337Vols-ara1 |
| تفسير العياشي | 0325AH/…/0320IbnMascudCayyashi.Tafsir.Shia002335Vols-ara1 |
| التبيان | 0475AH/…/0460ShaykhTusi.Tibyan.Shia002341Vols-ara1 |
| مجمع البيان | 0550AH/…/0548IbnHasanTabarsi.TafsirMajmacBayan.Shia002359Vols-ara1 |
| الأمالي، عيون أخبار الرضا، الخصال، كمال الدين، معاني الأخبار (الصدوق) | 0400AH/…/0381IbnBabawayhSaduq.* |
| الغيبة للنعماني | 0400AH/…/0380IbnIbrahimNucmani.Ghayba.Shia001281-ara1 |
| الغيبة والأمالي للطوسي | 0475AH/…/0460ShaykhTusi.Ghayba / .Amali |
| الإرشاد والأمالي للمفيد | 0425AH/…/0413ShaykhMufid.Irshad / .Amali |
| نهج البلاغة | 0425AH/…/0406SharifRadi.NahjBalagha.Shia20200618-ara1.mARkdown |

التفاسير تنحط في قسم «القرآن الكريم» (الحقل `cat` في index.json)، والإرشاد في «سيرة»، والباقي في «روايات».

`split.py` ينظّف النص بـ `tools/bihar/clean.py`: يشيل رموز OpenITI (`NoteV…` و`$` و`PageV…MP…` و`ms` و`~~` و`## EDITOR|`) وروابط الآيات `<a class="quran">`، ورموز كتب الرجال (`$$` و`$$$` و`@QUR@04` و`~:section:` و`[empty]`)، ويكتب فاصل الشطرين `%~%` نجمة ` * `، ويحط «باب» عنوان في الوسائل والمحاسن والبصائر، و«المجلس» عنوان في أمالي الطوسي والمفيد. ولتنظيف الأجزاء الموجودة: `python3 tools/bihar/clean.py data/classics`، وكل جزء يتغير ياخذ `rev` أعلى في `index.json` فالزر يرفعه من جديد.
| بشارة المصطفى، الخصائص الفاطمية، قصص الأنبياء (الراوندي والجزائري)، مقتل الحسين لأبي مخنف، فضل زيارة الحسين، اللهوف، مناقب آل أبي طالب | نسخها الأساسية في OpenITI (قسم «سيرة») |
| كتب الرجال (٣٤ كتاباً، قسم «رجال») | نسخها الأساسية في OpenITI، المجلدات rj_* |
| مسالك الأفهام (١٥ جزءاً)، الروضة البهية (جزءان، طبعة حاشية سلطان العلماء)، مدارك الأحكام (٨ أجزاء)، جواهر الكلام (٤٣ جزءاً) | 0975AH و1025AH و1275AH، قسم «فقه». في المسالك والمدارك خط «──────────» يفصل المتن عن الشرح |
| الكافي (٨ أجزاء) | 0350AH/…/0329IbnYacqubKulayni.Kafi.Shia001122Vols-ara1.mARkdown (روايات) |
| شرح أصول الكافي للمازندراني (١٢ جزءاً) | 1100AH/…/1081MuhammadSalihMazandarani.SharhUsulKafi.Shia001174Vols-ara1 (روايات) |
| منهاج الصالحين للسيد الخوئي (جزءان)، وللسيد محمد صادق الروحاني (جزءان)، وللشيخ وحيد الخراساني (٣ أجزاء) | 1425AH/…/1413TajDinKhui.MinhajSalihin.Shia000723Vols-ara1 و1450AH/…/1450SadiqRuhani.MinhajSalihin.Shia000801Vols-ara1 و1450AH/…/1450WahidKhurasani.MinhajSalihin.Shia000806Vols-ara1 (قسم «فقه») |
| معجم رجال الحديث للسيد الخوئي (٢٤ جزءاً) | 1425AH/…/1413TajDinKhui.MucjamRijal.Shia002992Vols-ara1 (قسم «رجال»)، بعد إصلاح عناوين تراجمه بـ `tools/rawi/khoei/fix.py` |
| تكملة منهاج الصالحين والمسائل المنتخبة ومناسك الحج للسيد محمد صادق الروحاني (قسم «فقه») | 1450AH/…/1450SadiqRuhani.TakmilatMinhajSalihin.Shia000764-ara1 و1450SadiqRuhani.MasailMuntakhaba.Shia000763-ara1 و1450SadiqRuhani.ManasikHajj.Shia000784-ara1 |
| تقريرات بحث الميرزا النائيني: فوائد الأصول للكاظمي (٣ مجلدات: ج١-٢، ج٣، ج٤)، أجود التقريرات للسيد الخوئي (جزءان)، منية الطالب للخوانساري (٣ أجزاء)، المكاسب والبيع للآملي (جزءان)، كتاب الصلاة للكاظمي (جزءان) | مو من OpenITI: فوائد الأصول من «مكتبة الحوزة المقروءة» (alhawzaonline.com)، والباقي ملفات PDF نصية من مكتبة تراث الأنبياء (hz.turathalanbiaa.com). التحويل في `tools/naini` (قسما «أصول الفقه» و«فقه») |
| مناسك الحج للشيخ وحيد الخراساني (قسم «فقه») | مو في OpenITI ولا في موقع الشيخ (صار فارسي بس)، فانسحب نصه من مكتبة أهل البيت الرقمية (ablibrary.net، الكتاب 2997، 380 صفحة) وتحوّل بـ `tools/ablibrary/manasik.py`. الحقل `src` في index.json يحفظ المصدر |
| ديوان شعلات الأحزان لملا محسن البحراني (قسم «شعر») | PDF مصوّر بلا نص أرسله صاحب المكتبة، انكتب صفحة صفحة من الصور مثل ما هو بدون تصحيح، وصار EPUB في `data/classics/diwans/` (القواعد والمحوّل في `tools/diwans`). زر الاستيراد يرفع ملف الـ EPUB نفسه |
| الأربعون مصاباً - الجزء الثاني لـالميرزا عادل أشكناني (قسم «سيرة») | PDF مصوّر بلا نص أرسله صاحب المكتبة، منقول صفحة صفحة من الصور كما هو، في `data/classics/diwans/arb2.epub` |
| ديوان الشيخ صالح الكواز الحلي لـالشيخ صالح الكواز (قسم «شعر») | PDF مصوّر بلا نص أرسله صاحب المكتبة، منقول صفحة صفحة من الصور كما هو، في `data/classics/diwans/kawwaz.epub` |
| الأربعون مصاباً - الجزء الأول لـالميرزا عادل أشكناني (قسم «سيرة») | PDF مصوّر بلا نص أرسله صاحب المكتبة، منقول صفحة صفحة من الصور كما هو، في `data/classics/diwans/arb1.epub` |
| أدب الطف أو شعراء الحسين للسيد جواد شبر (١٠ أجزاء، قسم «شعر») | من مكتبة أهل البيت الرقمية (ablibrary.net، الكتب 8448 إلى 8457، طبعة دار المرتضى). انسحبت الصفحات بـ `tools/ablibrary/adab_taff_fetch.py`، وتحوّلت لسطور بقواعد `tools/diwans/RULES.md` بـ `adab_taff_txt.py` (عناوين الشعراء `##`، الأبيات صدر وعجز، الهوامش)، وصارت EPUB بـ `tools/diwans/build_epub.py` في `data/classics/adab_taff/` |
| ديوان السيد رضا الهندي (قسم «شعر») | من مكتبة أهل البيت الرقمية (ablibrary.net، الكتاب 2174، جمع السيد موسى الموسوي، دار الأضواء). انسحبت الصفحات بـ `tools/ablibrary/fetch_book.py`، وتحوّلت لسطور بقواعد `tools/diwans/RULES.md` بـ `tools/ablibrary/diwan_txt.py` (الأبيات المكتوبة «صدر * عجز» صارت صدر وعجز)، وصارت EPUB بـ `tools/diwans/build_epub.py` في `data/classics/diwan_hindi/` |
| موسوعة أدب المحنة للسيد محمد علي الحلو، والمجالس العاشورية في المآتم الحسينية للشيخ عبد الله آل درويش، والمختار من القصائد والأشعار للشيخ مجد الدين النجفي (قسم «شعر») | من مكتبة أهل البيت الرقمية (ablibrary.net، الكتب 6801 و4579 و14528)، بنفس طريقة ديوان الهندي، في `data/classics/adab_muhsin/` و`majalis_ashura/` و`mukhtar_qasaid/` |
| دلائل الصدق لنهج الحق للشيخ محمد حسن المظفر (٧ أجزاء)، والمراجعات للسيد عبد الحسين شرف الدين، وأصل الشيعة وأصولها للشيخ محمد حسين كاشف الغطاء (قسم «عقائد») | من مكتبة أهل البيت الرقمية (ablibrary.net، الكتب 2225 إلى 2230 و14486، و4266، و1617). كتب نثر، فسطورها المطبوعة ترجع فقرات بـ `tools/ablibrary/prose_txt.py` (العناوين `##` للفهرس و`###` داخل الفصل، والأبيات صدر وعجز، والهوامش)، وصارت EPUB بـ `tools/diwans/build_epub.py` في `data/classics/dalail_sidq/` و`murajaat/` و`asl_shia/` |
| الغدير في الكتاب والسنة والأدب للشيخ عبد الحسين الأميني (١١ جزء، قسم «عقائد») | من مكتبة أهل البيت الرقمية (ablibrary.net، الكتب 2825 و2829 إلى 2836 و2826 و2827 = ج1 إلى ج11، طبعة دار الكتاب العربي)، بنفس طريقة دلائل الصدق، في `data/classics/ghadir/` |
