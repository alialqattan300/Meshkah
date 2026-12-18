# بيانات «راوي»

تبني `data/rawi.json` من نصوص سبعة كتب رجالية في مشروع OpenITI (github.com/OpenITI):

| الكتاب | ملف OpenITI |
|---|---|
| رجال النجاشي | 0450AH/data/0450Najashi/0450Najashi.Rijal/0450Najashi.Rijal.Shia002931-ara1.mARkdown |
| رجال الطوسي | 0475AH/data/0460ShaykhTusi/0460ShaykhTusi.Rijal/0460ShaykhTusi.Rijal.Shia002935-ara1.mARkdown |
| الفهرست | 0475AH/data/0460ShaykhTusi/0460ShaykhTusi.Fihrist/0460ShaykhTusi.Fihrist.Shia002934-ara1.mARkdown |
| اختيار معرفة الرجال (الكشي) | 0475AH/data/0460ShaykhTusi/0460ShaykhTusi.IkhtiyarMacrifatRijal/0460ShaykhTusi.IkhtiyarMacrifatRijal.Shia002932VolsBK1-ara1.mARkdown |
| رجال ابن الغضائري | 0500AH/data/0500IbnHusaynGhadairiWasiti/0500IbnHusaynGhadairiWasiti.Rijal/0500IbnHusaynGhadairiWasiti.Rijal.Shia002936-ara1.completed |
| خلاصة الأقوال | 0750AH/data/0726CallamaHilli/0726CallamaHilli.KhulasatAqwal/0726CallamaHilli.KhulasatAqwal.Shia002940-ara1.completed |
| رجال ابن داود | 0750AH/data/0740IbnDawudHilli/0740IbnDawudHilli.Rijal/0740IbnDawudHilli.Rijal.Masaha004647-ara1.completed |

نزّل الملفات من `https://raw.githubusercontent.com/OpenITI/<المسار بعد master/>` بالأسماء: najashi.txt, tusi_rijal.txt, tusi_fihrist.txt, kashshi.txt, ghadairi.txt, khulasa.txt, ibndawud.txt في مجلد واحد، ثم:

```
python3 parse.py <المجلد>   # يطلع entries.json
python3 build.py            # يطلع rawi.json، انسخه إلى data/rawi.json
```

- `parse.py` يقسم كل كتاب لتراجم.
- `build.py` يجمع تراجم نفس الراوي من الكتب (بالاسم والنسبة)، ويستخرج ألفاظ التوثيق والجرح والمذهب مع جملتها، والأئمة اللي روى عنهم، وشيوخه وتلاميذه من «روى عن» و«روى عنه» وأسانيد الكتب.
- كل هذا آلي، فممكن يجمع شخصين بنفس الاسم أو يفرّق نفس الشخص. الصفحة تعرض نص كل ترجمة وقائمة «رواة بأسماء مشابهة» عشان القارئ يتأكد.
- `salam.py`: كل راوٍ في اسمه «عليه السلام» حكمه «ثقة» وبدون مذهب (بتري، واقفي، زيدي…)، وتنشال عنه ألفاظ الجرح. `build.py` يشغله قبل ما يكتب الملف، وتقدر تشغله على `data/rawi.json` مباشرة: `python3 salam.py ../../data/rawi.json`.
- `rerule.py`: يعيد الأحكام (الحكم، المذهب، والألفاظ مع جملتها) لكل راوٍ في `data/rawi.json` من نص تراجمه المحفوظ فيه، بقواعد `build.py` الحالية، ثم يطبق `salam.py`. ما يحتاج `entries.json`، وما يغيّر الأسماء ولا التجميع ولا الروابط: `python3 tools/rawi/rerule.py data/rawi.json`.
- المذهب (واقفي، زيدي، فطحي…) يُكتب على الراوي من كلام كتب الرجال نفسها عنه. حكايات الكشي والتعليقات (الوحيد، الكرباسي، الداماد…) تذكر مذاهب غيره وهي تناقش، فما تحدده؛ وجامع الرواة والتحرير الطاووسي يُحسبان إذا كان المذهب في أول الترجمة.
- `split.py`: رجلان بنفس الاسم جمعهم التجميع في صفحة وحدة (علي بن حسان الواسطي، ثقة؛ وعلي بن حسان بن كثير الهاشمي، ضعيف). `build.py` يفرّق تراجمهم قبل ما يبني الصفحات، والترجمة اللي تذكر الاثنين («أما الواسطي فهو ثقة، وأما الذي عندنا… فهو كذاب») يعطي كل واحد منها كلامه. على ملف موجود: `python3 tools/rawi/split.py data/rawi.json` ثم `rerule.py`. وفي `tools/hadith/link.py`: «علي بن حسان» اللي يروي عن عمه عبد الرحمن بن كثير هو الهاشمي، والباقي الواسطي.
- `fixes.py`: أحكام صُحّحت باليد بعد مراجعة كل راوٍ مقابل ترجمته (١٢ ديسمبر ٢٠٢٦): مذهب أو حكم مأخوذ من جملة عن رجل ثاني في نفس الترجمة، أو مذهب تقول الترجمة إنه رجع عنه («كان زيديا ثم انتقل») أو يذكره المؤلف بشك («لعله»، «فتأمل»)، أو حكم فاتته القواعد («وكان ثقة» بعد «روى عنه»). `build.py` و`rerule.py` يطبّقونها بعد `split.py`. وفيه `VERDICT`: حكم قرّره صاحب البرنامج لراوٍ مختلف فيه بعد قراءة تراجمه (١٣ ديسمبر ٢٠٢٦: عيسى بن عبد الله الهاشمي ممدوح، والهمذاني وكيل الناحية مختلف فيه)، والألفاظ تبقى في الصفحة مثل ما في الكتب. 
- `homonyms.py`: الصفحات اللي جمعت أكثر من رجل بنفس الاسم (ترجمتين من النجاشي أو الفهرست أو ابن الغضائري لرجلين مختلفين) تنفرق، وكل رجل ياخذ ترجماته من بداية كل ترجمة. الصفحة تبقى برقمها لصاحب اسمها، والرجال الثانين ياخذون صفحات جديدة آخر القائمة، فما يتغيّر رقم أي راوٍ. `build.py` يشغّله بعد ترقيم الرواة، وعلى ملف موجود: `python3 tools/rawi/homonyms.py data/rawi.json`. القائمة في `merged-pages.md`. أسانيد الأحاديث ما تغيّرت، وتبقى تشير لنفس الصفحات.
- `khoei.py`: يضيف «معجم رجال الحديث» للسيد الخوئي (OpenITI: `1425AH/data/1413TajDinKhui/1413TajDinKhui.MucjamRijal/1413TajDinKhui.MucjamRijal.Shia002992Vols-ara1`، باسم `khoei.txt`) إلى `data/rawi.json` بدون إعادة البناء: `python3 tools/rawi/khoei.py <المجلد> data/rawi.json`. كل ترجمة تنضم لصفحة الراوي اللي بنفس الاسم، أو للاسم الأطول الوحيد اللي يبدأ فيه، أو لاسم يقول الخوئي إنه هو («= آدم بن إسحاق»)؛ والباقي ياخذ صفحات جديدة آخر القائمة، فما يتغيّر رقم أي راوٍ. من كلامه ينحسب خلاصة رأيه بس («وكيف كان فالرجل ثقة»، «فالرجل مجهول الحال»، «لم تثبت وثاقته»، «ثقة، لأنه من مشايخ النجاشي»)، مو اللي ينقله عن غيره ولا كلامه عن الطريق أو عن رجل ثاني (`khoei_rulings` في `build.py`)، ورأيه يدخل الحكم العام بس إذا ما حكم عليه كتاب أقدم. الترجمة الطويلة تنقص لـ١٥٠٠ حرف وتنحط بعدها جمل رأيه.
