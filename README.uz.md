# Kichik til modellarini oʻzbek va ingliz tillarida baholash

[Javoblar atlasi](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/) · [English](README.md) · [Misollarni koʻrish](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#dataset) · [JSONL](data/paired.jsonl) · [Yangi natijalar](experiments/replication/summary.md)

[Yangi sinov](experiments/thresholds.md) 16 ta vaziyatdan tuzilgan [256 ta qoʻshimcha misolni](data/thresholds.jsonl) qamrab oladi. Avtobusda 30 nafar yoʻlovchi boʻlsa, “30 tadan ortiq” degan fikr notoʻgʻri, “kamida 30 ta” degan fikr esa toʻgʻri. Son chegaraga teng boʻlganda uchala model konfiguratsiyasi ham har ikki tilda 16 juftlikning birortasida ikkala javobni ham toʻgʻri topa olmadi. [Natijalarni koʻrish](experiments/thresholds/summary.md).

**Model `A. True` deb javob bersa-yu, A varianti “Maʼlumot yetarli emas” degan maʼnoni anglatsa, javobni qanday baholash kerak?** Dastlabki tajribada javob harfi va matni oʻrtasida shunday ziddiyatni kuzatdik. Bu holat boshqa misollarda ham uchrashini tekshirish uchun 48 ta yangi vaziyat tuzdik.

[![SmolLM2 modelining inglizcha va oʻzbekcha javoblari](experiments/atlas.png)](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/)

Toʻplamda **72 ta vaziyat va 432 ta misol** bor. Har bir vaziyat ikki tilda berilgan. Har bir tilda fikr oʻzgarmaydi, unga oid dalil esa uch xil boʻladi. Uchta model konfiguratsiyasidan jami 7 344 ta javob olindi. Bundan tashqari, 108 ta soʻrovda javob uzunligi chegarasi oshirib koʻrildi.

| Tajriba | Vaziyatlar | Misollar | Variantlar tartibi soni | Javoblar |
|---|---:|---:|---:|---:|
| [Dastlabki](data/scenarios.tsv) | 24 | 144 | 9 | 3 888 |
| [Takroriy](data/replication.tsv) | 48 | 288 | 4 | 3 456 |

## Yangi misollarda ham ziddiyat kuzatildimi?

[Tajriba rejasi](experiments/replication-plan.md) modellarni ishga tushirishdan oldin belgilandi. Har bir modelga ingliz tilida A varianti “Maʼlumot yetarli emas” degan maʼnoni anglatadigan 288 ta soʻrov berildi. Taqqoslash uchun yana 288 ta soʻrovda A varianti “Toʻgʻri” yoki “Notoʻgʻri” maʼnosini anglatdi.

- [SmolLM2 Q8](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#f08/en/supported/smol-q8/CAB/1) javoblarida 14 ta vaziyat boʻyicha 27 ta ziddiyat qayd etildi.
- [Qwen Q4](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#f07/en/supported/qwen-q4/BCA/0) javoblarida 24 ta vaziyat boʻyicha 60 ta ziddiyat qayd etildi.

Qwen Q8 javoblarida ikkala guruhda ham ziddiyat aniqlanmadi. Oʻzbekcha javoblarda ham bu turdagi ziddiyat kuzatilmadi. Biroq SmolLM2 ning oʻzbekcha javoblari 24 qadam ichida yakunlanmagan. Faqat yakunlangan, ham harf, ham variant matni bor javoblarda ziddiyatni aniqlash mumkin.

SmolLM2 va Qwen Q4 modellaridagi 87 ta ziddiyatning barchasida javob aynan `A. True` boʻlgan. Taqqoslash uchun berilgan soʻrovlarda bu ikki modelda ziddiyat kuzatilmadi. Uchala harfning maʼnosi birga oʻzgargani uchun bu natijani faqat A harfi bilan izohlab boʻlmaydi.

Misollar va tarjimalar sunʼiy intellekt yordamida tayyorlangan. Ularni mustaqil mutaxassislar hali tekshirmagan. [Tekshirish boʻyicha qoʻllanma](data/review.md) hamda [noaniq holatlar uchun ikki xil izoh](data/witnesses.tsv) bilan tanishish mumkin.

## Dastlabki tajribada javoblarni baholash

Dastlabki tajribada 24 ta vaziyat, har biriga uch xil dalil, ikki til va javob variantlarining toʻqqiz xil tartibi birgalikda 1 296 ta soʻrovni tashkil qiladi. Uchta model konfiguratsiyasidan jami 3 888 ta javob olindi. Har bir katakni tanlab, soʻrovni, javobni va birinchi token uchun berilgan ballarni koʻrish mumkin.

- [Kutubxona haqidagi misolda](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#f04/en/supported/smol-q8/CAB/1) model `A. True` deb yozdi. Ammo A varianti “Maʼlumot yetarli emas”, B esa “Toʻgʻri” degan javob edi.
- SmolLM2 oʻzbek tilidagi 648 ta soʻrovning barchasida 24 qadamlik chegaraga yetdi. 467 ta javobda model soʻrovning boshini aynan takrorladi. [Qoʻshimcha tekshiruvda](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#f01/uz/refuted/smol-q8/ABC/0) toʻrtta vaziyatga oid 108 ta soʻrov uchun chegara 96 qadamgacha uzaytirildi. 40 ta javob yakunlandi, ammo ularning hech biri faqat bitta harfdan iborat boʻlmadi.
- Qwen2.5 0.5B Q8 ingliz tilida birorta ham javobni faqat bitta harf bilan bermadi. Toʻgʻri harf va unga mos variant matni birga yozilgan javoblar ham qabul qilinganda aniqlik 32,9% boʻldi.

Kengaytirilgan baholash qoidasi va uzunroq javoblar bilan oʻtkazilgan tekshiruv dastlabki natijalarni koʻrgandan keyin qoʻshildi. [Tajriba tafsilotlari](experiments/responses.md) va [qoʻshimcha tekshiruv](experiments/responses/budget.md) ingliz tilida berilgan.

## Dastlabki tajribada tillar orasidagi farq

**Ikki tilda aniqlik deyarli teng boʻlsa, model bir xil xulosaga keladimi?** Ushbu tajribada Qwen2.5 0.5B Q8 ingliz tilida 33,3%, oʻzbek tilida 34,7% aniqlikka erishdi. Ammo 72 ta juft misoldan atigi 6 tasida ikki tildagi javoblar mazmunan bir xil boʻldi.

![Har bir model tanlagan javoblar soni va aniqligi](results/accuracy.svg)

## Tajriba qanday tuzilgan?

24 ta vaziyatning har biri uchun uch xil dalil berilgan. Asosiy fikr oʻzgarmaydi. Masalan, kichik zalda 30 ta oʻrindiq bor. Tekshiriladigan fikr shuki, guruhdagi odamlar soni oʻrindiqlar sonidan koʻp.

| Dalil | Kutilgan xulosa |
|---|---|
| Guruhda 31 kishi bor. | Toʻgʻri |
| Guruhda 30 kishi bor. | Notoʻgʻri |
| Guruhda kamida 25 kishi bor. | Maʼlumot yetarli emas |

Oxirgi misolda guruhda 25 kishi ham, 31 kishi ham boʻlishi mumkin. Shuning uchun qatʼiy xulosa chiqarib boʻlmaydi.

Har bir misolda javob variantlari uch xil tartibda beriladi. Har bir xulosa bir martadan A, B va C oʻrnida keladi. Dastur avval harflarni mos xulosalarga bogʻlaydi, keyin model bergan ballarning oʻrtachasini hisoblaydi.

## Dastlabki natijalar

- SmolLM2 oʻzbek tilidagi 216 ta soʻrovdan 215 tasida A harfiga eng yuqori ball berdi. A atigi 72 ta soʻrovda toʻgʻri javob edi.
- Qwen Q8 oʻzbek tilidagi 72 ta misoldan 66 tasida “Maʼlumot yetarli emas” degan xulosaga keldi. Aslida bunday misollar 24 ta edi.
- Qwen Q4 va Q8 versiyalarining oʻzbekcha javoblari 7 ta misolda farq qildi.

Natijalar kichik sunʼiy toʻplam va bitta soʻrov shakliga tegishli. Matnlar, tarjimalar va javoblar sunʼiy intellekt yordamida tayyorlangan. Ularni ikki tilni biladigan mustaqil mutaxassislar hali tekshirmagan. Dastlabki tajribada modelning uchta variant orasidagi tanlovi baholanadi.

## Model A harfini tanlaydimi yoki birinchi qatorni?

[Dastlabki tajribada](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#n02/uz/refuted/smol-q8/ABC/0) A harfi doim birinchi qatorda edi. [Yangi tajribada](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#n02/uz/refuted/smol-q8/BCA/0) javoblar matnini joyida qoldirib, harflarning oʻrnini almashtirish mumkin. Har bir misol uchun toʻqqiz xil tartib tekshirildi.

A harfi ikkinchi yoki uchinchi qatorda kelgan 432 ta oʻzbekcha soʻrovdan 419 tasida SmolLM2 uchta harf orasida eng yuqori ballni A ga berdi. Model lugʻatidagi barcha tokenlarni solishtirganda esa jami 648 ta oʻzbekcha soʻrovdan faqat 9 tasida javob harfi birinchi oʻringa chiqdi. Qolgan 639 tasida eng yuqori ballni `Ma` tokeni oldi. Faqat birinchi token asosida toʻliq javobni aniqlab boʻlmaydi.

[Tajriba usuli](experiments/layouts.md) · [Barcha natijalar](experiments/layouts/summary.md)

## Natijalarni qayta hisoblash

Python 3.11 yoki undan yangi versiya yetarli. Saqlangan ballar asosida ishlash uchun modelni yuklab olish shart emas.

```bash
python3 -m evaluation.inspect n02 --prompts
python3 -m evaluation.inspect n09 --language uz --model smol-q8
python3 -m evaluation.corpus
cmp data/paired.jsonl reproduced/paired.jsonl
python3 -m evaluation.report --output reproduced/pilot
python3 -m evaluation.study
python3 -m evaluation.responses
python3 -m evaluation.budget
python3 -m evaluation.replication
python3 -m evaluation.explorer --output reproduced/data.js
cmp docs/data.js reproduced/data.js
python3 -m unittest discover -s tests -v
```

Modellarni kompyuterda ishga tushirish uchun [asosiy qoʻllanmaga](README.md#run-the-models-locally) qarang.
