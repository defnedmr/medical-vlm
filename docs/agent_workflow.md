# Agentic kısım: ne yaptık, nasıl çalışıyor, sırada ne var

Branch: `agent-workflow` · Durum: 24.12.2026

Agentic kısım; rapor üretimini, doğrulamayı, benzer vaka aramayı ve soru cevaplamayı sabit bir sırayla çalıştıran LangGraph akışıdır. **Şu an gerçek model, şema ve indeks yok: akış mock'larla (sahte parçalarla) çalışıyor.** Sistem bir araştırma prototipidir, tanı koymaz.

İlgili belgeler: [agent_plani.md](agent_plani.md) (akış planı), [sema_plani.md](sema_plani.md) (rapor şeması planı), [proposal](Project_Proposal_Group3.pdf).

## 1. Buraya nasıl geldik

1. İki plan dosyasını proposal, README ve repo ile karşılaştırdık.
2. Üç temel sorun çıktı:
   - Planların "var" dediği şema ve `check_report` repoda yok.
   - `.gitignore` içindeki `data/` kuralı `src/data/` klasörünü de yok sayıyordu; oraya konan şema commit'e girmezdi. **Düzeltildi.**
   - Planlarda birkaç mantık hatası var (bkz. §9).
3. Karar: şemayı beklemeden, mock'larla baştan sona çalışan ince bir graf kurmak. Gerçek parçalar sonradan aynı arayüzlere takılacak.
4. Grafı, mock'ları ve 18 testi yazdık.

## 2. Çalıştırma

[uv](https://docs.astral.sh/uv/) kurulu olmalı; Python 3.10+.

```bash
uv sync
uv run pytest
uv run ruff check .
```

Elle denemek için repo kökünde `uv run python` açın:

```python
from src.agent.graph import build_graph
from src.agent.mocks import MockModel, MockRetriever, mock_check_report

graph = build_graph(MockModel(), MockRetriever(), mock_check_report)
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
| `answer_question` | Yalnız rapor JSON'u ve soruyla cevap alır; görüntü göndermez. |

Görevi **LLM değil arayüz seçer**. ReAct döngüsü yok: akış sabit olduğu için gerek yok, davranış da test edilebilir kalıyor.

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
| `trace` | Adım adım kayıt; rapor içeriği taşımaz |

| `status` | Anlamı | Soru cevaplanır mı |
|---|---|---|
| `ok` | Rapor geçerli | Evet |
| `unvalidated` | Okundu ama doğrulamadan geçmedi; arayüzde uyarıyla gösterilmeli | Evet |
| `failed` | Hiç ayrıştırılamadı (ör. kesik JSON); `report` boş | Hayır |

`similar` akışında rapor üretilmediği için `status` yoktur.

`verdict` değerleri: `yes`, `no`, `possible`, `not_reported`, `not_in_schema`; evet/hayır olmayan sorularda `None`.

## 5. Dosyalar

| Dosya | İçerik |
|---|---|
| [src/agent/state.py](../src/agent/state.py) | State ile model, retrieval ve doğrulayıcı sözleşmeleri |
| [src/agent/graph.py](../src/agent/graph.py) | Adımlar, yönlendirme, JSON ayrıştırma |
| [src/agent/mocks.py](../src/agent/mocks.py) | Sahte model, retriever, doğrulayıcı |
| [configs/agent.json](../configs/agent.json) | `max_retries` |
| [tests/unit/test_graph.py](../tests/unit/test_graph.py) | 18 test |

`mocks.py` içindeki örnek rapor plandaki örnekten alındı; **gerçek şemaya karşı doğrulanmadı.**

## 6. Gerçek parçaları takmak

Graf değişmez, yalnız `build_graph(model, retriever, check_report)` argümanları değişir.

| Parça | İmza | Dikkat |
|---|---|---|
| Model | `generate(images, errors) -> str` | Ham metin döndürün. `errors` ilk denemede boş; doluysa prompt'a ekleyin. `max_new_tokens` yüksek olsun. |
| Model | `answer(report, question) -> Answer` | Temperature 0. |
| Retriever | `retrieve(exam_id, images) -> list[dict]` | Yalnız **train split** ve sorgulanan hasta **hariç**. Graf bunu denetlemez, sizin kodunuz sağlamalı. |
| Doğrulayıcı | `check_report(report) -> list[str]` | Boş liste = geçerli. `jsonschema` gerekirse `uv add jsonschema`. |

Bilinmesi gerekenler:

- LangGraph, `State` içinde tanımlı olmayan anahtarları sessizce atar. Yeni alanı önce `State`'e ekleyin.
- Düğüm adı state anahtarıyla aynı olamaz (bu yüzden `answer_question`).
- Her çağrıda temiz bir state verin; önceki sonucu girdi olarak geri vermeyin.

### Veri güvenliği

- Gerçek model bağlanınca `raw_report`, `report`, `similar_cases` ve `question` hasta verisi taşır: loglamayın, commit etmeyin.
- LangGraph ile birlikte `langsmith` paketi de kuruluyor. `LANGSMITH_TRACING` ve `LANGCHAIN_TRACING_V2` değişkenlerini **ayarlamayın**; izleme açılırsa rapor içeriği dış servise gider.
- Gradio eklenirken: `share=False`, `auth=`, `GRADIO_ANALYTICS_ENABLED=False`. Model yüklerken `HF_HUB_OFFLINE=1`.

## 7. Plandan ayrıldığımız yerler

| agent_plani.md | Kodda | Neden |
|---|---|---|
| `generate` sözlük döndürür | Ham metin döndürür | Kesik JSON'un da akışta bir yolu olsun |
| Cevap: `answer` + `used_fields` | Ek olarak `verdict` | "No scar is seen" gibi olumsuz cevaplar kesin karşılaştırılabilsin |
| Düğüm adı `answer` | `answer_question` | LangGraph kısıtı |
| `retrieve` görüntü alır | `exam_id` de alır | Aynı hasta sonuçlardan çıkarılabilsin |

Plan dosyaları henüz bu farklara göre güncellenmedi.

## 8. Henüz olmayanlar

- Gradio arayüzü.
- Rapor önbelleği: şu an her `full` çağrısı raporu yeniden üretir.
- Cevap kontrolleri (`answer_flags`) ve şablon cevabı: gerçek şema gerekiyor.
- Gerçek model, retrieval ve doğrulayıcı.
- Pinhole'a özel davranış: görüntü bilgisi `view`/`side` taşıyor ama akış ayrım yapmıyor.

## 9. Planlarda düzeltilmesi gerekenler

- **agent_plani §4.4, kontrol 2:** anahtar kelime kontrolü "No scar is seen" cevabını büyük olasılıkla "desteksiz" sayar. `verdict` üzerinden karşılaştırma daha güvenli.
- **§4.4, yeniden deneme:** temperature 0 ve aynı prompt aynı cevabı verir; bayraklar prompt'a eklenmeli.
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

- [ ] **Şema ve `check_report` kimde?** Repoya push edilmeli.
- [ ] **Veri (Hasan):** birkaç sentetik örnek JSON, görüntü formatı ve görünüm/taraf bilgisi, rapor metinlerinin yeri ve muayeneyle eşleşmesi, hasta bazlı split.
- [ ] **Değerlendirme (Defne):** 50–100 İngilizce soru (hasta verisi içermez).
- [ ] **Hekim:** raporda yazılmaması "normal" mi demek? "İlgili vaka" nasıl tanımlanır?
- [ ] **Hoca:** görevi menüden seçmek FR-5 için yeterli mi, router düğümü gerekir mi?
- [ ] **Ekip:** LingShu hangi GPU'da, nasıl çalıştırılacak?

## 12. Sıradaki adımlar

1. Şema ve doğrulayıcıyı repoya almak.
2. Mock'larla Gradio arayüzü ve rapor önbelleği.
3. Şablon cevabı ve cevap kontrolleri.
4. Retrieval (diğerleriyle paralel yürüyebilir).
5. Gerçek LingShu bağlantısı.
