# Agent ve araçlar planı (kodlamadan önce)

Bağlam: [sema_plani.md](sema_plani.md) §6 ve proposal WP-4 / WP6. Bu belge akışın her parçasının **ne yaptığını, nasıl çalıştığını ve nasıl test edileceğini** açıklar.

**Karar (2026-11-25):** soru→şema alanı eşlemesi (eski `route` düğümü) kaldırıldı. Muayene sorularını LingShu, yalnızca şema JSON'u ve soruyu metin olarak alarak cevaplar. Proposal'da bu eşleme yok; proposal'daki "task routing" (FR-5, WP-4) **görev seçimidir** (rapor / benzer vaka / tam değerlendirme), bu hâlâ geçerli (bkz. §6).

## 0. Dil kararı

**Sistem İngilizce:** kullanıcı soruları, prompt'lar, cevaplar, arayüz metinleri ve model çıktısı (şema enum değerleri). Türkçe yalnızca ekip içi belgeler ve sohbet içindir. Kaynak raporların dilini bilmiyorum; rapor→şema çıkarımı (sema_plani §2) o dile göre yapılır, kullanıcıya bakan her şey İngilizce kalır.

## 1. Genel akış ve ortak veri yapısı

```
muayene (görüntüler) ──► generate ──► validate ──► [önbellek: tam şema JSON]
                                                        │
kullanıcı sorusu ───────────────────────────────────────┤
                                                        ▼
                                          answer (LingShu, metin) ──► cevap + kullanılan alanlar
```

- Model **muayene başına bir kez** görüntüden tam şemayı üretir (`generate`), `validate` kontrol eder, sonuç önbelleğe yazılır.
- Her soru için LingShu **görüntüsüz**, yalnızca önbellekteki JSON ve soruyla çağrılır (`answer`). Görüntü işlenmediği için çağrı kısa ve hızlıdır.
- Her adım aynı **state** sözlüğünü alır ve günceller (LangGraph'ın temel fikri):

```python
state = {
  "exam_id": "...", "images": [...],        # girdi
  "report": {...},                          # şema JSON (generate üretir)
  "report_errors": [],                      # validate doldurur
  "question": "Is there a scar in the left kidney?",
  "answer": "...", "used_fields": ["kidneys.left.defects"],
  "answer_flags": [],                       # answer kontrolünün uyarıları
  "trace": [...],                           # her adımın kaydı (arayüzde gösterilir)
}
```

| İş akışı | Çalışan adımlar |
|---|---|
| Generate report | generate → validate |
| Find similar cases | retrieve |
| Full assessment | generate → validate → retrieve (+ soru varsa answer) |

## 2. Model yerine mock (paralel geliştirmeyi mümkün kılan parça)

`generate(images) -> dict` (şema JSON) bir arayüzün arkasında durur. Şimdilik **sabit, şemaya uyan örnek JSON'lar** döndürür. LingShu hazır olunca yalnızca bu fonksiyonun içi değişir. `answer` için de aynı: arayüz `answer(report, question) -> {answer, used_fields}`; mock sürümü §4.5'teki şablon cevabını verir.

Mock'a birkaç farklı JSON koyun: normal böbrekler, sol üst kutupta skar, tek böbrek yok, belirsiz (`possible`), bir de **bilerek geçersiz** JSON (validate döngüsü için).

## 3. validate

[`check_report`](../src/validation/report_checks.py) bir rapor sözlüğü alır ve **hata mesajları listesi** döndürür (boşsa geçerli). Önce JSON şemasına, sonra alanlar arası tutarlılığa bakar (ör. `defects.present` true ama `sites` boş).

```
rapor üret → check_report → hata yok → önbelleğe yaz
                          → hata var, deneme < N → hata listesini prompt'a ekleyip yeniden üret
                          → hata var, deneme = N → raporu "unvalidated" işaretle, yine de göster
```

- Hata mesajları okunabilir ("left: defects.present is true but no sites are listed"); doğrudan düzeltme talimatı olarak modele verilebilir.
- N `configs/` altına girer; başlangıç için 2.
- Gerçek model JSON'u **yarıda kesebilir** ([templar](https://arxiv.org/abs/2610.05247) bunu en sık hata nedeni olarak raporluyor); `max_new_tokens` yüksek tutulmalı.
- Kaç kez yeniden üretim gerektiği loglanır; bu "şema geçerlilik oranı"nı verir.

## 4. answer: muayene sorusunu LingShu cevaplar

### 4.1 Ne yapılır

LingShu'ya (görüntü yok) şunlar verilir: sistem talimatı, önbellekteki tam şema JSON'u, soru. Model hangi alana bakacağına kendisi karar verir; konu listesi, anahtar kelime tablosu ya da embedding gerekmez. Şemada olmayan bilgi istenirse ("How old is the patient?") talimat gereği "not available in the report" der.

### 4.2 Prompt kuralları

- Yalnızca JSON'daki bilgiyle cevap ver; çıkarım yapma.
- `null` alan → "not reported". `null` "normal" demek değildir ([sema_plani §4](sema_plani.md)).
- `certainty: possible` → "possible/probable" ifadesi kullan; kesin dil kullanma.
- Cevap kısa, İngilizce, klinik yorum eklemeden.
- Temperature 0 (tekrarlanabilirlik).

### 4.3 Çıktı biçimi

Serbest metin değil, yapılandırılmış:

```json
{"answer": "A definite cortical defect consistent with scarring is seen in the upper pole of the left kidney.",
 "used_fields": ["kidneys.left.defects"]}
```

Arayüzde cevabın yanında `used_fields` gösterilir (sema_plani §6'daki "kullanılan alanlar gösterilir" kuralı korunuyor).

### 4.4 Otomatik kontrol (model cevabına güvenmeden)

Her cevap, kullanıcıya gösterilmeden önce kontrol edilir; sorun varsa `answer_flags`'e yazılır:

1. `used_fields` içindeki her yol JSON'da gerçekten var mı?
2. Cevapta geçen anahtar terimler (scar, atrophic, ectopic, upper pole… ve left/right) **o alanların değerlerinde** destekleniyor mu? Cevapta olup alanlarda olmayan terim = "unsupported".
3. Alan `null` iken cevap kesin bir ifade veriyor mu?
4. `possible` alan için kesin dil kullanılmış mı?

Kontrol başarısızsa: bir kez yeniden dene, yine başarısızsa **şablon cevabına** dön (§4.5) ve bayrağı göster.

### 4.5 Şablon: baseline ve geri dönüş

Her enum değerinin bir cümle parçası vardır, alan değerlerinden cümle kurulur (deterministik, model yok):

```
kidneys.left.defects = {present: true, sites: [{pole: upper, interpretation: scar, certainty: definite}]}
→ "A definite cortical defect consistent with scarring is seen in the upper pole of the left kidney."
```

Şablon iki iş görür: (a) kontrol başarısız olduğunda geri dönüş, (b) değerlendirmede **referans**: model cevabı, şablonun aynı alandan kurduğu cevapla karşılaştırılır. Yani modelin alanı doğru okuyup okumadığı ölçülebilir.

### 4.6 Ince ayar riski

Görüntü→JSON için LoRA ile ince ayarlanmış model, metinle soru-cevapta zayıflamış olabilir. Ölçmeden bilinmez. Sırayla denenecekler:

1. Cevap adımında **LoRA adaptörünü kapatıp** temel LingShu'yu kullan (aynı model dosyası, ek veri gerekmez).
2. Yetmezse eğitim verisine görüntüsüz (JSON + soru → cevap) örnekler ekle.

### 4.7 Değerlendirme

Elle yazılmış 50–100 İngilizce soru (hasta verisi içermez; repoya girebilir) + her biri için beklenen alan(lar) ve beklenen cevap (şablondan). Ölçülenler:

- model cevabı ↔ şablon cevabı uyuşması,
- **desteksiz içerik oranı** (§4.4 kontrol 2; proposal NFR-4),
- `null` alanlarda yanlış kesin ifade oranı,
- şemada olmayan sorulara doğru "not available" oranı,
- aynı soruya tekrarlı çağrıda tutarlılık,
- gecikme (soru başına).

Sorular farklı ifadelerle ve hekimin gerçekte nasıl soracağına göre yazılmalı. Bu test setini model olmadan da yazabilirsiniz; model hazır olunca koşulur.

Kontrol fonksiyonları (§4.4) model olmadan, hazır model çıktıları ("iyi" ve "kötü" örnek cevaplar) ile birim test edilir.

## 5. retrieve: benzer vaka

**Yapılan:** görüntüyü vektöre çevir, geçmiş vakaların vektörleriyle karşılaştır, en yakın k tanesini getir. Metin üretiminden bağımsız çalışır (proposal: "independently of text generation").

1. **Embedding:** BiomedCLIP görüntü kodlayıcısı ([BiomedCLIP + FAISS örneği](https://arxiv.org/abs/2502.15040)). Statik ANT ve POST görüntüsünün tek vektöre nasıl indirileceği (ortalama / birleştirme) açık soru; ikisi de P@5 ile karşılaştırılır.
2. **İndeks:** FAISS, normalize vektör + `IndexFlatIP`. ~2000 vaka için tam arama yeterli.
3. **Yalnızca train split** indekse girer (CLAUDE.md). Test/validation vakaları yalnızca sorgu olur.
4. **Çıktı:** top-k vaka kimliği, benzerlik skoru, vakanın şema JSON'u.

**Değerlendirme (Precision@5, MRR):** "ilgili vaka" tanımı gerekir. Öneri: ilgili tarafın `defects.present` ve `uptake` değerleri aynıysa ilgili ([RadEval](https://arxiv.org/abs/2509.18030) en az bir etiket örtüşmesini isabet sayıyor; kıyas için ikisi de hesaplanabilir). Tanım hekimle netleşmeli. **Rastgele retrieval baseline'ı** her zaman ölçülür; BiomedCLIP rastgeleyi anlamlı geçmiyorsa bu bulgu raporlanır.

**Risk:** [When Retrieval Hurts](https://arxiv.org/abs/2609.31733) (BiomedCLIP, göğüs röntgeni): benzerliği hastalıktan çok anatomi ve çekim koşulları belirliyor, normal vaka anormal emsal getirebiliyor. DMSA'da da olabilir; ölçmeden bilinmez. Önlem: benzer vakalar rapor üretimine **girdi verilmez**, ayrı gösterilir; sonuçlar üretilen raporun `defects.present` / `uptake` değerleriyle uyuşmayanlar elenerek yeniden sıralanabilir (denenecek).

## 6. LangGraph iskeleti ve görev seçimi

Akış sabit olduğundan **sabit kenarlı `StateGraph`** yeter; LLM'in araç seçtiği ReAct döngüsü ([MedRAX](https://arxiv.org/abs/2502.02673) tarzı) gerekmez. Düğümler: `generate`, `validate`, `retrieve`, `answer`. Koşullu kenarlar: validate hatalıysa generate'e dön (en fazla N); iş akışına göre retrieve/answer atla; answer kontrolü başarısızsa şablona düş. Her düğüm `trace`'e kayıt ekler.

**Görev seçimi (proposal FR-5 / WP-4 "task routing", Should):** hangi iş akışının çalışacağı. Şimdilik arayüzde kullanıcı seçer (üç sekme). Agent'ın kendi seçim yaptığı bir düğüm (serbest metin istek → görev adı) istenirse eklenir; bunun gerekip gerekmediği hocayla netleşmeli (§9).

## 7. Gradio arayüzü

Üç sekme: Generate report, Find similar cases, Full assessment (+ soru kutusu). Cevabın yanında kullanılan alanlar, `answer_flags` ve trace gösterilir. Başta mock ile çalışır. Metinler İngilizce.

## 8. Dosya yerleşimi ve iş bölümü

| Dosya/klasör | İçerik |
|---|---|
| `src/agent/` | state, grafik, düğümler (generate + answer arayüzü ve mock'ları, şablon, answer kontrolü, prompt) |
| `src/validation/` | `check_report` (var) |
| `src/retrieval/` | embedding, FAISS indeks, sıralama |
| `src/app/` | Gradio |
| `tests/unit/` | answer kontrol testleri, şablon testleri, mock + graph testi |
| `tests/evaluation/` | soru seti (§4.7) |
| `configs/` | N (yeniden deneme), k, model/adaptör ayarı, temperature |

Birbirinden bağımsız ve aynı anda yürütülebilecek parçalar: (1) answer (prompt + kontrol + şablon + soru seti), (2) retrieval, (3) graph + mock + Gradio. Ortak sözleşme: state sözlüğü ve şema JSON. Gerçek LingShu bağlantısı, adaptör kapalı/açık karşılaştırması ve gecikme ölçümü modele bağlı, sonra gelir.

## 9. Başlamadan önce netleşmesi gerekenler

- [ ] Kaynak raporların dili (rapor→şema çıkarımı için)
- [ ] "Raporda yazılmaması normal mi demek?" (sema_plani §4, hekime) — `not_reported` cevaplarını etkiler
- [ ] Retrieval'da "ilgili vaka" tanımı (hekimle)
- [ ] Statik ANT/POST'un tek vektöre indirgenmesi (denenecek)
- [ ] Hasta bazlı split hazır mı (retrieval indeksi ve değerlendirme buna bağlı)
- [ ] Görev seçimi: kullanıcı menüsü yeterli mi, yoksa agent düğümü mü? (hocaya)
- [ ] Metin cevabı için adaptör kapalı temel model yeterli mi? (deneyle)
