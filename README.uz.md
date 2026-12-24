# Kichik til modellarini oʻzbek va ingliz tillarida baholash

[Interaktiv tajriba](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/) · [English](README.md) · [Maʼlumotlar](data/scenarios.tsv) · [Toʻliq natijalar](results/summary.md) · [Har bir misol boʻyicha javoblar](results/decisions.tsv)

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

Natijalar kichik sunʼiy toʻplam va bitta soʻrov shakliga tegishli. Matnlar, tarjimalar va javoblar sunʼiy intellekt yordamida tayyorlangan. Ularni ikki tilni biladigan mustaqil mutaxassislar hali tekshirmagan. Tajribada modelning uchta variant orasidagi tanlovi baholanadi.

## Model A harfini tanlaydimi yoki birinchi qatorni?

[Dastlabki tajribada](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#n02/uz/refuted/smol-q8/ABC/0) A harfi doim birinchi qatorda edi. [Yangi tajribada](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#n02/uz/refuted/smol-q8/BCA/0) javoblar matnini joyida qoldirib, harflarning oʻrnini almashtirish mumkin. Har bir misol uchun toʻqqiz xil tartib tekshirildi.

A harfi ikkinchi yoki uchinchi qatorda kelgan 432 ta oʻzbekcha soʻrovdan 419 tasida SmolLM2 uchta harf orasida eng yuqori ballni A ga berdi. Model lugʻatidagi barcha tokenlarni solishtirganda esa jami 648 ta oʻzbekcha soʻrovdan faqat 9 tasida javob harfi birinchi oʻringa chiqdi. Qolgan 639 tasida eng yuqori ballni `Ma` tokeni oldi. Faqat birinchi token asosida toʻliq javobni aniqlab boʻlmaydi.

[Tajriba usuli](experiments/layouts.md) · [Barcha natijalar](experiments/layouts/summary.md)

## Natijalarni qayta hisoblash

Python 3.11 yoki undan yangi versiya yetarli. Saqlangan ballar asosida ishlash uchun modelni yuklab olish shart emas.

```bash
python3 -m evaluation.inspect n02 --prompts
python3 -m evaluation.report --output reproduced/pilot
python3 -m evaluation.study
python3 -m unittest discover -s tests -v
```

Modellarni kompyuterda ishga tushirish uchun [asosiy qoʻllanmaga](README.md#run-the-models-locally) qarang.
