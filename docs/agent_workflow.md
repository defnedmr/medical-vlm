# Agentic kısım: ne yaptık, nasıl çalışıyor, sırada ne var

Branch: `agent-workflow` · Durum: 24.12.2026

Agentic kısım; rapor üretimini, doğrulamayı, benzer vaka aramayı ve soru cevaplamayı sabit bir sırayla çalıştıran LangGraph akışıdır. Sistem bir araştırma prototipidir, tanı koymaz.

İlgili belgeler: [gereksinimler.md](gereksinimler.md), [tasarim.md](tasarim.md) (diyagramlar), [agent_plani.md](agent_plani.md) (akış planı), [sema_plani.md](sema_plani.md) (rapor şeması planı), [proposal](Project_Proposal_Group3.pdf).

## Neredeyiz

**Kısaca:** akışın iskeleti ve model gerektirmeyen parçalar yazıldı, 121 test geçiyor. **Gerçek model, encoder ve gerçek veri bağlı değil: henüz hiçbir sonuç gerçek bir görüntüden gelmiyor.**

| Parça | Durum | Bitmesi için gereken |
|---|---|---|
| Akış: üret → doğrula → ara → cevapla | Sahte modelle çalışıyor | LingShu bağlantısı |
| Arayüz (Gradio) | Demo modunda çalışıyor | Gerçek model, görüntü ön işleme |
| Rapor şeması ve `check_report` | Taslak | Hekim ve Hasan onayı |
| Şablon cevabı ve cevap kontrolleri | Yazıldı, gerçek model cevabıyla denenmedi | Model, soru seti |
| Benzer vaka araması | Yazıldı, yalnız sentetik vektörle denendi | Encoder, vaka kayıtları, hasta bazlı split |
| Retrieval ölçümü (Precision@5, MRR) | Yazıldı, gerçek sonuç yok | Üst satır ve "ilgili vaka" tanımı |
| Veri ön işleme (Hasan) | `dev` branch'inde | Bu branch ile birleştirmek |
| LingShu çalıştırma ve LoRA eğitimi | Repoda yok | GPU kararı, eğitim verisi |
| ROUGE-L, BERTScore, görev tamamlama oranı, gecikme | Yok | Referans raporlar, model |

### Hasan'ın `dev` branch'indeki işi

24.12'de `dev` branch'ine veri ön işleme kodları eklendi (`src/pinhole/`, `src/statik/`, açıklaması `src/OKU_BENI.md`). O açıklamaya göre:

- Pinhole 1769 görüntü, statik 982 görüntü (2005 böbrek).
- DICOM → ön işleme (224×448 kırpma, yüzdelik normalizasyon) → `.npy` dosyaları ve Excel tabloları.
- Etiketler: VUR durumu, taraf, sağ ve sol **VUR derecesi**.

Yalnız `OKU_BENI.md` dosyasını okuyup kodda arama yaptım; betikleri çalıştırmadım ve incelemedim. Veri repoda yok.

**Agentic kısmı etkileyen ve önce konuşulması gerekenler:**

1. **Rapor metni görünmüyor.** Etiketler VUR derecesi; `OKU_BENI.md` rapor metinlerinden söz etmiyor. Oysa rapor üretimi, şema ve ROUGE-L/BERTScore referans rapor ister. Rapor metinleri var mı? Yoksa sistemin çıktısı ne olacak? Taslak şemada VUR derecesi alanı **yok**.
2. **Hasta bazlı train/validation/test ayrımı görmedim.** Arama indeksi ve bütün ölçümler buna bağlı.
3. **Görüntü biçimi farklı.** Veri `.npy` kırpımları; arayüz sıradan görüntü dosyası alıyor. Uygulamada modelden önce aynı ön işleme çalışmalı.
4. **Gizlilik.** `OKU_BENI.md`'ye göre ara CSV'lerde hasta adları var. Bu branch'te `.gitignore` artık veri hattının klasörlerini (`*_Calisma/`, `audit*/`, `*preprocessed*/`, `*_dataset*/` vb.) ve `*.csv`, `*.xlsx`, `*.npy` dosyalarını yok sayıyor. **`dev` branch'inde bu koruma henüz yok.** Uzantısız DICOM dosyaları yalnız `*_Calisma/` altındaysa korunur.

`dev` ile bu branch aynı dosyalara dokunmuyor; deneme birleştirmesi çakışmasız.

## 1. Buraya nasıl geldik

1. İki plan dosyasını proposal, README ve repo ile karşılaştırdık.
2. Üç temel sorun çıktı:
   - Planların "var" dediği şema ve `check_report` repoda yok.
   - `.gitignore` içindeki `data/` kuralı `src/data/` klasörünü de yok sayıyordu; oraya konan şema commit'e girmezdi. **Düzeltildi.**
   - Planlarda birkaç mantık hatası var (bkz. §9).
3. Karar: şemayı beklemeden, mock'larla baştan sona çalışan ince bir graf kurmak. Gerçek parçalar sonradan aynı arayüzlere takılacak.
4. Grafı, mock'ları ve testleri yazdık.
5. Ardından rapor önbelleğini ve Gradio arayüzünü ekledik.
6. Plan dosyalarından taslak rapor şemasını ve `check_report`'u yazdık.
7. Şablon cevabını ve cevap kontrollerini ekledik.
8. Benzer vaka aramasını yazdık; görüntüyü vektöre çeviren encoder henüz yok.
9. Retrieval ölçümünü (Precision@5, MRR, rastgele baseline) yazdık (şu an toplam 121 test).

## 2. Çalıştırma

[uv](https://docs.astral.sh/uv/) kurulu olmalı; Python 3.10+.

```bash
uv sync
uv run pytest
uv run ruff check .
```

Arayüzü açmak için (yalnız bu bilgisayardan erişilir, adres terminalde yazar):

```bash
uv run python -m src.app.ui
```

Parola istemek için başlatmadan önce `MEDVLM_UI_AUTH="kullanıcı:parola"` ortam değişkenini verin.

Grafı elle denemek için repo kökünde `uv run python` açın:

```python
from src.agent.graph import build_graph
from src.agent.mocks import MockModel, MockRetriever
from src.validation.report_checks import check_report

graph = build_graph(MockModel(), MockRetriever(), check_report)
result = graph.invoke({
    "task": "full",
    "exam_id": "demo",
    "images": [{"path": "none.png", "view": "POST", "side": None}],
    "question": "Is there a scar in the left kidney?",
})
print(result["status"])  # ok
print(result["trace"])   # ['generate: attempt 1', 'validate: 0 error(s), ok',
                         #  'retrieve: 1 case(s)', 'answer']
```

## 3. Akış

```mermaid
flowchart TD
    s([girdi]) -->|"report, full"| generate
    s -->|similar| retrieve
    s -->|"full, rapor önbellekte"| retrieve
    s -->|"report, rapor önbellekte"| e
    generate --> validate
    validate -->|"hata var, deneme hakkı var"| generate
    validate -->|report| e([sonuç])
    validate -->|full| retrieve
    retrieve -->|"full, soru var, durum failed değil"| answer_question
    retrieve --> e
    answer_question --> e
```

| `task` | Arayüzdeki karşılığı | Çalışan adımlar |
|---|---|---|
| `report` | Generate report | generate → validate |
| `similar` | Find similar cases | retrieve |
| `full` | Full assessment | generate → validate → retrieve (+ soru varsa answer) |

| Adım | Ne yapar |
|---|---|
| `generate` | Modelden rapor metnini (ham JSON) alır. |
| `validate` | Metni ayrıştırır, `check_report` çalıştırır. Hata varsa hata listesiyle yeniden ürettirir: en fazla `max_retries` (şu an 2, yani toplam 3 üretim). |
| `retrieve` | Benzer vakaları getirir. |
| `answer_question` | Yalnız rapor JSON'u ve soruyla cevap alır; görüntü göndermez. Cevabı kontrol eder; geçmezse nedenleriyle bir kez daha ister, yine geçmezse şablon cevabını gösterir. |

Görevi **LLM değil arayüz seçer**. ReAct döngüsü yok: akış sabit olduğu için gerek yok, davranış da test edilebilir kalıyor.

### Rapor önbelleği

Rapor muayene başına **bir kez** üretilir ([run.py](../src/agent/run.py)). Sonraki sorular ve sekmeler aynı raporu kullanır; `trace` içinde `report: reused from cache` görünür.

- Anahtar, görüntü **içeriğinden** (ve görünüm/taraftan) hesaplanır. Görüntü değişirse eski rapor kullanılmaz.
- `ok` ve `unvalidated` raporlar saklanır; `failed` saklanmaz, bir sonraki tıklamada yeniden denenir.
- Bellekte durur, sunucu kapanınca silinir. Diske yazılacaksa yok sayılan bir klasöre yazın ve anahtara model sürümünü ekleyin.

### Arayüz

[ui.py](../src/app/ui.py): solda dört görüntü kutusu (POST, ANT, sol pinhole, sağ pinhole), sağda üç sekme vardır: **Generate report**, **Find similar cases**, **Full assessment** (soru kutusuyla). Dar ekranda sekmeler görüntülerin altına iner, telefonda sığmayan sekmeler `…` menüsüne girer.

- Görüntü değiştirilince veya kaldırılınca bütün sonuçlar silinir: bir muayenenin sonucu başka görüntünün yanında kalmaz.
- Aynı anda tek çalıştırma yapılır; iki düğme aynı raporu iki kez üretemez.
- Yüklenen dosya dönüştürülmeden modele gider (Gradio'nun varsayılanı kayıplı WebP'ye çevirebiliyor).
- Üstteki "Demo mode" uyarısı mock kullanıldığını söyler.
- Arayüz metinleri İngilizce; Gradio'nun ekran okuyucu etiketleri tarayıcı dilinde kalır. Gradio'nun alt bilgisi gizli.

Sonuçlar ham JSON yerine kartlar olarak gösterilir ([render.py](../src/app/render.py)):

- Durum satırı: işaret, başlık ve etiket (Passed / Not passed / Failed).
- Sol ve sağ böbrek ayrı kartlarda. `null` "Not reported", boş liste "None listed" yazar; ikisi karışmaz.
- Cevap, hangi rapor alanından okunduğuyla birlikte; benzer vakalar skorlarıyla; en altta açılır "Ran N steps" listesi.
- Ham JSON hâlâ **Raw report JSON** altında.
- Modelden ve veriden gelen her metin HTML'e kaçırılarak (escape) basılır.

Görünüm [theme.py](../src/app/theme.py) içinde:

- Bileşenler [Beautiful UI](https://www.beautifului.dev)'dakilere benzetildi (görev satırı, bağlam kartı, düşünme izi, soru çubuğu, etiketler). O proje React ve MIT lisanslı; bizim arayüz Gradio olduğu için CSS ile yeniden yazıldı, nötr renk değerleri oradan alındı.
- Renkler nötr gri ve siyah; renk yalnız küçük durum işaretlerinde. Açık ve koyu tema sistem ayarını izler. Görüntü kutuları film gibi siyah.
- Yazı tipi sistemin kendisi: dışarıya istek atılmaz.
- Boş kutulardaki böbrek çizimi L/R harflerini standart gösterime göre koyar: POST'ta sol böbrek solda, ANT'ta sağda. **Bizim görüntülerin de böyle gösterildiği hekimle doğrulanmalı.**
- Soru çubuğunda Enter de değerlendirmeyi başlatır.

## 4. Girdi ve çıktı

Hepsi tek bir `state` sözlüğünde taşınır ([state.py](../src/agent/state.py)).

**Girdi:** `task`, `exam_id`, `images` (her biri `path`, `view`: ANT/POST/pinhole, `side`: left/right/None), isteğe bağlı `question`.

**Çıktı:**

| Alan | İçerik |
|---|---|
| `status` | `ok`, `unvalidated` veya `failed` (aşağıda) |
| `report`, `report_errors` | Ayrıştırılmış rapor ve kalan hatalar |
| `raw_report`, `attempts` | Modelin son ham metni ve deneme sayısı |
| `similar_cases` | `{case_id, score, report}` listesi |
| `answer` | `{verdict, answer, used_fields}` |
| `answer_flags` | Model cevabı reddedildiyse nedenleri; boşsa cevap modelindir |
| `trace` | Adım adım kayıt; rapor içeriği taşımaz |

| `status` | Anlamı | Soru cevaplanır mı |
|---|---|---|
| `ok` | Rapor geçerli | Evet |
| `unvalidated` | Okundu ama doğrulamadan geçmedi; arayüzde uyarıyla gösterilmeli | Evet |
| `failed` | Hiç ayrıştırılamadı (ör. kesik JSON); `report` boş | Hayır |

`similar` akışında rapor üretilmediği için `status` yoktur.

`verdict` değerleri: `yes`, `no`, `possible`, `not_reported`, `not_in_schema`; evet/hayır olmayan sorularda `None`.

### Rapor şeması (taslak)

[dmsa_report.schema.json](../src/data/schemas/dmsa_report.schema.json), `sema_plani.md` ve `agent_plani.md` içindeki alanlardan yazıldı. **Hekim onaylamadı.**

Model `kidneys` ve `impression` doldurur; `case_id`, `report_meta`, `split_function`, `evidence`, `unmapped` isteğe bağlıdır. `split_function` yalnız `null` olabilir (model yüzde uydurmasın).

| Her böbrek için | Değerler |
|---|---|
| `status` | visualized, not_visualized |
| `position` | normal, ectopic |
| `size`, `size_severity` | normal, small, atrophic, enlarged; mild, moderate, severe |
| `uptake`, `uptake_severity`, `uptake_extent` | normal, reduced, absent; mild, moderate, severe; focal, diffuse |
| `defects.present`, `defects.sites[]` | true/false; her odakta `pole` (upper, mid, lower), `interpretation` (scar, acute_pyelonephritis, indeterminate), `certainty` (definite, possible) |

Her bulgu `null` olabilir: "raporda geçmiyor" demektir, "normal" demek değildir.

[report_checks.py](../src/validation/report_checks.py) önce şemaya, sonra alanlar arası tutarlılığa bakar:

- Defekt var deniyorsa en az bir odak listelenmeli; odak listelenmişse `present` true olmalı.
- Tutulum şiddeti ve yaygınlığı yalnız `uptake: reduced` iken; boyut şiddeti yalnız anormal boyutta.
- Görüntülenmeyen böbrekte başka bulgu olamaz.

Plan çelişkilerinde şimdilik şu kararları aldık: `not_reported` rapor şemasında yok (raporda `null`; `not_reported` yalnız cevap `verdict`'i); `technical_notes` yalnız `"suboptimal"` ya da `null`.

### Şablon cevabı ve cevap kontrolleri

[answers.py](../src/agent/answers.py) iki iş yapar.

**Şablon:** verilen alanlardan model kullanmadan cümle kurar, ör. `kidneys.left.defects` → "A definite cortical defect consistent with scarring is seen in the upper pole of the left kidney." Reddedilen cevabın yerine geçer; değerlendirmede referans cevaptır. Birbirine bağlı alanlar (`size` + `size_severity` gibi) birlikte okunur.

**Kontroller** (model cevabı kullanıcıya gitmeden):

- Gösterilen alanlar gerçek mi, en az biri var mı.
- Sol/sağ: cevapta geçen taraf gösterilen alanlarda var mı, iddia o tarafta doğru mu.
- Cevaptaki bulgu, kutup, şiddet sözcükleri o alanların değerleriyle destekleniyor mu.
- Olumsuz cümle ("no scar") raporda olan ya da o alanlarda hiç yazmayan bir bulguyu inkâr ediyor mu.
- Alan `null` iken kesin ifade; `possible` bulgu için kesin dil.
- Raporda olmayan sayı, yüzde ya da şema dışı bulgu (hidronefroz, kist…).

**Sınırı:** anahtar kelime kontrolüdür. Geçmesi "doğru" demek değil, "çelişki bulunamadı" demektir: "diğeri de öyle" gibi göndermeler ve listede olmayan sözcükler geçer. Şüpheli durumda reddetme yönünde davranır, o yüzden doğru bir cevap da şablonla değiştirilebilir. Gerçek model bağlanınca ne sıklıkta yanıldığı ölçülmeli.

### Benzer vaka araması

[search.py](../src/retrieval/search.py) içindeki `VectorRetriever(encode, cases)` vakaları vektör benzerliğine (kosinüs) göre sıralar ve ilk `top_k` tanesini döndürür (`{case_id, score, report}`; hasta kimliği dönmez). `encode(images)` bir muayene için tek vektör verir; henüz bağlı bir encoder yok, testler sentetik vektör kullanıyor. Demo hâlâ sahte retriever ile çalışır.

Her vaka kaydı: `case_id`, `patient_id`, `split`, `image_hashes` (her görüntü için `file_hash`), `vector`, `report`.

- Tüm split'lerin kayıtlarını verin: indekse yalnız **train** girer; bir hasta hem train'de hem başka split'teyse kurulum hata verir.
- Sorgudaki görüntü dosyası indeksteki bir dosyayla birebir aynıysa o **hastanın tüm vakaları** elenir.
- **Sınırı:** aynı hastanın takip muayenesi ya da yeniden dışa aktarılmış görüntüsü tanınmaz. Bunun için arayüzden hasta kimliği gelmeli.

### Retrieval ölçümü

[retrieval_metrics.py](../src/evaluation/retrieval_metrics.py) içindeki `evaluate(cases, split="validation")`, o split'teki vakaları train indeksinde aratır ve ortalama **Precision@5** ile **MRR** verir. Sorgular vektörleriyle gelir, encoder ve görüntü gerekmez. Raporlar **referans** rapor olmalı, üretilen taslak değil.

"İlgili vaka" iki tanımla ayrı ayrı hesaplanır (**hekim onaylamadı**). İkisinde de yalnız `defects.present` ve `uptake` bakılır, sol sol ile, sağ sağ ile karşılaştırılır:

| Anahtar | İlgili sayılma koşulu |
|---|---|
| `same_findings` | Sorgu raporunun yazdığı her bulgu vakada aynı |
| `shared_finding` | En az bir ortak anormal bulgu; normal sorgu için vakanın da normal olması |

- `null` normal sayılmaz; hiçbir bulgu yazmayan sorgu atlanır (`skipped`).
- Her skorun yanında `random_precision` ve `random_mrr` var: aynı aday vakalar rastgele sıralansaydı beklenen değer. Örneklemeyle değil, formülle hesaplanır.
- Bir skoru tek başına değil rastgele değeriyle birlikte okuyun: normal vaka çoksa rastgele sıralama da yüksek çıkar (sentetik denemede `precision` 0.58 civarı, rastgele de 0.58).

## 5. Dosyalar

| Dosya | İçerik |
|---|---|
| [src/agent/state.py](../src/agent/state.py) | State ile model, retrieval ve doğrulayıcı sözleşmeleri |
| [src/agent/graph.py](../src/agent/graph.py) | Adımlar, yönlendirme, JSON ayrıştırma |
| [src/agent/run.py](../src/agent/run.py) | Muayeneyi çalıştırma ve rapor önbelleği |
| [src/agent/answers.py](../src/agent/answers.py) | Şablon cevabı ve cevap kontrolleri |
| [src/retrieval/search.py](../src/retrieval/search.py) | Benzer vaka araması |
| [src/evaluation/retrieval_metrics.py](../src/evaluation/retrieval_metrics.py) | Precision@5, MRR, rastgele baseline |
| [src/agent/mocks.py](../src/agent/mocks.py) | Sahte model ve retriever |
| [src/data/schemas/dmsa_report.schema.json](../src/data/schemas/dmsa_report.schema.json) | Rapor şeması (taslak) |
| [src/validation/report_checks.py](../src/validation/report_checks.py) | `check_report` |
| [src/app/ui.py](../src/app/ui.py) | Gradio arayüzü ve düğme işlevleri |
| [src/app/render.py](../src/app/render.py) | Sonuçları HTML'e çevirme |
| [src/app/theme.py](../src/app/theme.py) | Renkler ve bileşen stilleri (CSS) |
| [src/app/__init__.py](../src/app/__init__.py) | Gradio'nun gizlilik ayarları |
| [configs/agent.json](../configs/agent.json) | `max_retries`, `max_answer_retries` |
| [configs/retrieval.json](../configs/retrieval.json) | `top_k` |
| [configs/app.json](../configs/app.json) | Yüklenen dosyaların saklanma süresi (saniye) |
| [tests/unit/](../tests/unit/) | 121 test: akış, önbellek, arayüz, rapor ve cevap kontrolü, arama ve ölçümü |

`mocks.py` içindeki örnek rapor uydurma değerlerdir; taslak şemaya uyar.

## 6. Gerçek parçaları takmak

Graf değişmez, yalnız `build_graph(model, retriever, check_report)` argümanları değişir. Arayüzde bu çağrı `ui.py` içindeki `main()` fonksiyonundadır; gerçek model bağlanınca `MOCK_NOTICE` da kaldırılır.

| Parça | İmza | Dikkat |
|---|---|---|
| Model | `generate(images, errors) -> str` | Ham metin döndürün. `errors` ilk denemede boş; doluysa prompt'a ekleyin. `max_new_tokens` yüksek olsun. |
| Model | `answer(report, question, flags) -> Answer` | Temperature 0. `flags` ilk denemede boş; doluysa prompt'a ekleyin, yoksa aynı cevap gelir. |
| Retriever | `retrieve(exam_id, images) -> list[dict]` | **Arama hazır** (`VectorRetriever`). Eksik olan `encode` ve vaka kayıtları. İndeksteki ve sorgudaki görüntüler aynı `encode` ile işlenmeli. |
| Doğrulayıcı | `check_report(report) -> list[str]` | **Taslak hazır.** Boş liste = geçerli. Şemanın kullandığı kuralları kendisi denetler, tanımadığı kuralda hata verir; gerekirse `uv add jsonschema` ile değiştirin. |

Bilinmesi gerekenler:

- LangGraph, `State` içinde tanımlı olmayan anahtarları sessizce atar. Yeni alanı önce `State`'e ekleyin.
- Düğüm adı state anahtarıyla aynı olamaz (bu yüzden `answer_question`).
- Önceki sonuçtan yalnız `report`, `report_errors` ve `status` geri verilebilir (üretim atlanır). Bunu `run_exam` yapar; arayüz yazarken onu kullanın.
- `exam_id` şu an görüntü içeriğinin özeti. Arama aynı **hastayı** bundan tanıyamaz, yalnız birebir aynı görüntü dosyasını tanır: arayüze bir hasta kimliği alanı ya da eşleme gerekecek.

### Veri güvenliği

- Gerçek model bağlanınca `raw_report`, `report`, `similar_cases` ve `question` hasta verisi taşır: loglamayın, commit etmeyin.
- LangGraph ile birlikte `langsmith` paketi de kuruluyor. `LANGSMITH_TRACING` ve `LANGCHAIN_TRACING_V2` değişkenlerini **ayarlamayın**; izleme açılırsa rapor içeriği dış servise gider.
- Arayüz yalnız `127.0.0.1` adresinde dinler, `share=False`, Gradio telemetrisi kapalı, `HF_HUB_OFFLINE=1`. Parola isteğe bağlıdır (`MEDVLM_UI_AUTH`); hasta verisiyle kullanmadan önce ayarlayın (NFR-1).
- Yüklenen görüntülerin kopyaları `data/gradio_tmp/` içinde durur (git'e girmez), bir saat sonra ve sunucu düzgün kapatılınca (Ctrl+C) silinir. Süreç zorla öldürülürse kopyalar **kalır**; klasörü elle silin.

## 7. Plandan ayrıldığımız yerler

| agent_plani.md | Kodda | Neden |
|---|---|---|
| `generate` sözlük döndürür | Ham metin döndürür | Kesik JSON'un da akışta bir yolu olsun |
| Cevap: `answer` + `used_fields` | Ek olarak `verdict` | "No scar is seen" gibi olumsuz cevaplar kesin karşılaştırılabilsin |
| Düğüm adı `answer` | `answer_question` | LangGraph kısıtı |
| `retrieve` görüntü alır | `exam_id` de alır | Aynı hasta sonuçlardan çıkarılabilsin |
| FAISS `IndexFlatIP` | numpy ile tam arama | Normalize vektörde aynı sıralama; yeni paket indirmek gerekmedi. Proposal yalnız "uygun bir indeks" diyor, FAISS şart değil. |

Plan dosyaları henüz bu farklara göre güncellenmedi.

## 8. Henüz olmayanlar

- Cevap kontrollerinin gerçek model cevaplarıyla ölçümü ve 50–100 soruluk test seti.
- Gerçek model ve uygulamada görüntü ön işleme.
- ROUGE-L / BERTScore, görev tamamlama oranı ve gecikme ölçümü.
- Retrieval için: encoder ve vaka kayıtlarını üretip diske yazan betik.
- Retrieval ölçümünde güven aralığı (rastgeleden anlamlı fark için) ve anormal sorguların ayrı skoru.
- `check_report` görüntü türünü bilmiyor: statik bir raporda tek böbrek olsa da geçer.
- Pinhole'a özel davranış: görüntü bilgisi `view`/`side` taşıyor ama akış ayrım yapmıyor.
- Raporu zorla yeniden üretme düğmesi.

## 9. Planlarda düzeltilmesi gerekenler

- **agent_plani §4.4, kontrol 2:** anahtar kelime kontrolü "No scar is seen" cevabını büyük olasılıkla "desteksiz" sayar. *Kodda çözüldü:* olumsuz cümle ayrı kurala bakar.
- **§4.4, yeniden deneme:** temperature 0 ve aynı prompt aynı cevabı verir. *Kodda çözüldü:* nedenler `flags` ile modele geri veriliyor.
- **§4.7:** kontrol 2 NFR-4'ü ölçmez. NFR-4 üretilen *raporu* referansla karşılaştırmayı ister.
- **§5:** retrieval sonuçlarını modelin tahminine göre elemek, yanlış taslağı bile destekler gösterir. Elemek yerine "taslakla uyuşmuyor" etiketi.
- **§3 atfı:** templar çalışmasında kesilme, yerel modellerle *şablon* üretiminde JSON ayrıştırma hatalarının en sık nedeni; rapor üretimi için ölçülmüş değil.
- **agent_plani:** pinhole hiç ele alınmamış.
- **sema_plani §1:** eski "alanları seç → şablon" akışını anlatıyor, §6 ile çelişiyor.
- **sema_plani §4:** raporda geçmeyen bilgi hem `null` hem `"not_reported"`.
- **sema_plani §3/§4:** `technical_notes` bir yerde girdiden, diğerinde rapordaki belirsizlikten geliyor.

## 10. Öneriler (henüz karar verilmedi)

- Rapor → JSON çıkarımından 100–200 raporu elle denetlemek. `check_report` rapora sadakati ölçmez; eğitim ve metrikler bu etiketlere dayanıyor.
- Kısıtlı JSON çözümleme (xgrammar, outlines).
- Daha sade cevap adımı: model yalnız alanı seçsin, cümleyi şablon kursun.
- Görüntü normalizasyonu eğitim, çıkarım ve retrieval'da tek fonksiyon; yatay flip yok (ANT görüntüde sol-sağ aynalıdır).
- Retrieval'da LingShu embedding'i ile BiomedCLIP'i kıyaslamak; anormal sorgularda P@5'i ayrı vermek.
- Değerlendirmede "hep normal" baseline'ı, sınıf bazlı duyarlılık ve task completion rate senaryoları; ROUGE-L/BERTScore için referans dili.

## 11. Açık sorular ve ekipten beklenenler

- [ ] **Rapor mu, VUR derecesi mi (Hasan ve hoca):** `dev`'deki etiketler VUR derecesi. Rapor metinleri var mı? Şemaya VUR derecesi eklenmeli mi?
- [ ] **Taslak şema onayı (hekim ve Hasan).** Ekipte başka bir şema yazan varsa karşılaştırılmalı. Sorular:
  - Alanlar ve değerler gerçek raporlardaki ifadeleri karşılıyor mu? At nalı böbrek, çift toplayıcı sistem, hidronefroz için ayrı alan yok.
  - `small` ile `atrophic` ayrı tutulmalı mı?
  - Odak yeri için üst/orta/alt kutup yeterli mi?
  - `technical_notes` alanını hat mı, model mi dolduracak?
- [ ] **Veri (Hasan):** birkaç sentetik örnek JSON, görüntü formatı ve görünüm/taraf bilgisi, rapor metinlerinin yeri ve muayeneyle eşleşmesi, hasta bazlı split.
- [ ] **Retrieval:** ANT ve POST tek vektöre nasıl indirilecek? Aynı hastanın birkaç muayenesi ilk 5'i doldurabilir; hasta başına tek sonuç mu?
- [ ] **Değerlendirme (Defne):** 50–100 İngilizce soru (hasta verisi içermez), JSON olarak; `*.csv` git'e girmez.
- [ ] **Hekim:** raporda yazılmaması "normal" mi demek? "İlgili vaka" nasıl tanımlanır? (Koddaki iki tanım §4'te; sol ve sağ ayrı sayılıyor.)
- [ ] **Hoca:** görevi menüden seçmek FR-5 için yeterli mi, router düğümü gerekir mi?
- [ ] **Ekip:** LingShu hangi GPU'da, nasıl çalıştırılacak?

## 12. Sıradaki adımlar

1. Rapor metinleri ve hasta bazlı split sorularını netleştirmek; rapor üretimi, şema ve ölçümler buna bağlı.
2. Bu branch'i `dev` ile birleştirmek (veri dosyası kuralları `dev`'e de gelsin).
3. Taslak şemayı hekim ve Hasan'la onaylatmak.
4. Retrieval encoder'ı (BiomedCLIP; model indirmek gerekiyor) ve indeks betiği.
5. Gerçek LingShu bağlantısı ve cevap kontrollerinin ölçülmesi.
