# Gereksinimler

**Multi-Agent Medical AI** · CSE 491, Grup 3 · Durum: 24.12.2026

Renal DMSA görüntülerinden yapılandırılmış taslak rapor üreten, benzer geçmiş vakaları getiren araştırma prototipi. Tanı koymaz; her çıktı hekim incelemesi içindir.

Tasarım diyagramları: [tasarim.md](tasarim.md) · Kaynak: [proposal](Project_Proposal_Group3.pdf)

## 1. Kapsam

| Kapsam içinde | Kapsam dışında |
|---|---|
| Veri setinin incelenmesi ve ön işlenmesi | Sıfırdan bir görme-dil modeli eğitmek |
| LingShu 7B ile ince ayar denemeleri, mümkünse 32B | Hekimin yerine geçmek, otonom klinik karar |
| Yapılandırılmış taslak rapor üretimi | Uzman doğrulaması olmadan klinik kullanım |
| Benzer vaka getirme | 32B ince ayarının başarılacağını garanti etmek |
| Parçaları agentic bir akışta birleştirmek ve ölçmek | |

## 2. Aktörler

| Aktör | Rolü |
|---|---|
| **Hekim** | Görüntü yükler, taslak raporu ve benzer vakaları inceler, soru sorar. Asıl kullanıcı. |
| **Araştırmacı** | Modeli eğitir, sistemi ölçer. |
| **Veri mühendisi** | Veri setini hazırlar, hasta bazlı bölmeyi yapar. |

## 3. Kullanım durumları

```mermaid
flowchart LR
    hekim["Hekim"]
    arastirmaci["Araştırmacı"]
    veri["Veri mühendisi"]

    subgraph sistem["Sistem"]
        uc1(["UC-1 Taslak rapor üret"])
        uc2(["UC-2 Benzer vaka bul"])
        uc3(["UC-3 Tam değerlendirme ve soru sor"])
        uc4(["UC-4 Performansı ölç"])
        uc5(["UC-5 Veri setini hazırla"])
        uc6(["UC-6 Modeli ince ayarla"])
        dogrula(["Raporu doğrula"])
        kontrol(["Cevabı kontrol et"])
    end

    hekim --- uc1
    hekim --- uc2
    hekim --- uc3
    arastirmaci --- uc4
    arastirmaci --- uc6
    veri --- uc5

    uc1 -.->|include| dogrula
    uc3 -.->|include| uc1
    uc3 -.->|include| uc2
    uc3 -.->|include| kontrol

    classDef planned stroke-dasharray: 6 4
    class uc6 planned
```

Kesikli çerçeve: repoda henüz yok.

### UC-1 Taslak rapor üret

| | |
|---|---|
| **Aktör** | Hekim |
| **Ön koşul** | En az bir görüntü (POST, ANT, sol veya sağ pinhole) |
| **Ana akış** | 1. Görüntüler yüklenir. 2. "Generate draft report" seçilir. 3. Sistem raporu üretir ve doğrular. 4. Taslak, durum etiketiyle gösterilir. |
| **Alternatif** | Doğrulama hatası: rapor hata listesiyle yeniden üretilir (toplam en fazla 3 deneme). Düzelmezse "unvalidated" uyarısıyla gösterilir. Çıktı hiç okunamazsa "failed". |
| **Son durum** | Geçerli ya da uyarılı rapor, aynı görüntüler için önbellekte |

### UC-2 Benzer vaka bul

| | |
|---|---|
| **Aktör** | Hekim |
| **Ön koşul** | En az bir görüntü |
| **Ana akış** | 1. Görüntüler yüklenir. 2. "Find similar cases" seçilir. 3. En benzer k eğitim vakası skor ve raporlarıyla listelenir. |
| **Alternatif** | Uygun vaka yoksa "No similar cases found" gösterilir. |
| **Kural** | Sorgulanan hastanın kendi vakaları listelenmez. |

### UC-3 Tam değerlendirme ve soru sor

| | |
|---|---|
| **Aktör** | Hekim |
| **Ön koşul** | En az bir görüntü; soru isteğe bağlı, İngilizce |
| **Ana akış** | 1. Rapor üretilir (ya da önbellekten alınır). 2. Benzer vakalar getirilir. 3. Soru yalnız rapordan cevaplanır. 4. Cevap, okunduğu rapor alanlarıyla gösterilir. |
| **Alternatif** | Cevap kontrolü geçmezse bir kez daha istenir, yine geçmezse rapordan kurulan şablon cümle gösterilir ve bu belirtilir. Rapor "failed" ise soru cevaplanmaz. |

## 4. Fonksiyonel gereksinimler

`FR-x` maddeleri proposal'dandır (özgün metin İngilizce). `FR-x.y` alt maddeleri bizim ayrıntılandırmamızdır, **hocaya onaylatılmadı**.

**Durum:** **Hazır** = kodda var, sahte model ya da sentetik veriyle test edildi (gerçek veriyle doğrulanmadı) · **Kısmen** · **Yok**

### FR-1 İnce ayarlı LingShu modeli · Must

> The system shall use a fine-tuned LingShu model adapted to renal nuclear imaging data to identify and interpret relevant image features.

| ID | Gereksinim | Durum | Kod / not |
|---|---|---|---|
| FR-1.1 | Görüntüler modele verilmeden önce eğitimdekiyle aynı ön işlemden geçer. | Kısmen | Ön işleme `dev` branch'inde, uygulamaya bağlı değil |
| FR-1.2 | LingShu 7B üzerinde ince ayar denemeleri yapılır ve temel modelle karşılaştırılır. | Yok | |
| FR-1.3 | Seçilen yaklaşım 32B'ye uygulanır; mümkün değilse 7B kullanılır. | Yok | |
| FR-1.4 | Model, akışa `Model` arayüzüyle bağlanır. | Kısmen | Arayüz hazır (`state.py`), LingShu uygulaması yok |

### FR-2 Yapılandırılmış taslak rapor · Must

> The system shall generate structured draft reports for supported imaging inputs using the selected LingShu model.

| ID | Gereksinim | Durum | Kod / test |
|---|---|---|---|
| FR-2.1 | POST, ANT, sol ve sağ pinhole görüntülerinden en az biri yüklenebilir. | Hazır | `ui.py` · `test_ui.py` |
| FR-2.2 | Rapor, tanımlı şemaya uyan JSON olarak üretilir. | Kısmen | Şema taslak, gerçek model yok |
| FR-2.3 | Aynı görüntüler için rapor bir kez üretilir, sonra önbellekten kullanılır. | Hazır | `run.py` · `test_run.py` |
| FR-2.4 | Rapor taslak olarak sunulur, tanı olmadığı belirtilir. | Hazır | `ui.py` |
| FR-2.5 | Raporda geçmeyen bilgi "Not reported" gösterilir, normal sayılmaz. | Hazır | `render.py` · `test_ui.py` |

### FR-3 Benzer vaka getirme · Must

> The system shall retrieve and display the top-k similar historical cases from the available dataset.

| ID | Gereksinim | Durum | Kod / test |
|---|---|---|---|
| FR-3.1 | Vakalar vektör benzerliğine göre sıralanır; k ayarlanabilir (varsayılan 5). | Hazır | `search.py` · `test_retrieval.py` |
| FR-3.2 | İndekste yalnız eğitim (train) vakaları bulunur. | Hazır | `search.py` · `test_retrieval.py` |
| FR-3.3 | Sorgulanan hastanın vakaları sonuçlarda yer almaz. | Kısmen | Hasta yalnız birebir aynı görüntü dosyasından tanınıyor |
| FR-3.4 | Her sonuç skoru ve raporuyla gösterilir; hasta kimliği gösterilmez. | Hazır | `search.py`, `render.py` |
| FR-3.5 | Muayene görüntüsünden vektör üretilir (encoder). | Yok | |
| FR-3.6 | Vaka indeksi oluşturulur ve saklanır. | Yok | |

### FR-4 Agentic akış · Must

> The system shall integrate report generation, similar-case retrieval, and output validation into an agentic workflow.

| ID | Gereksinim | Durum | Kod / test |
|---|---|---|---|
| FR-4.1 | Adımlar sabit sırayla çalışır: üret → doğrula → ara → cevapla. | Hazır | `graph.py` · `test_graph.py` |
| FR-4.2 | Geçersiz rapor, hata listesiyle yeniden ürettirilir (en fazla 2 kez). | Hazır | `graph.py` · `test_graph.py` |
| FR-4.3 | Sonuç `ok`, `unvalidated` ya da `failed` olarak işaretlenir. | Hazır | `graph.py` · `test_graph.py` |
| FR-4.4 | Rapor, şema ve alanlar arası tutarlılık kurallarıyla doğrulanır. | Kısmen | `report_checks.py` · `test_report_checks.py` (şema taslak) |
| FR-4.5 | Her adım rapor içeriği taşımayan bir kayda (trace) yazılır. | Hazır | `graph.py` |

### FR-5 Göreve göre modül seçimi · Should

> The agent shall select appropriate tools or modules based on the user's task.

| ID | Gereksinim | Durum | Kod / not |
|---|---|---|---|
| FR-5.1 | Kullanıcının seçtiği göreve göre yalnız gereken adımlar çalışır. | Hazır | `graph.py` |
| FR-5.2 | Görev, serbest metinden sistemce seçilir. | Yok | FR-5.1 yeterli mi, hocaya sorulacak |

### FR-6 Başka görüntüleme alanlarına genişleme · Could

> The system could be extended to other medical imaging domains, provided that suitable datasets are available.

| ID | Gereksinim | Durum | Kod / not |
|---|---|---|---|
| FR-6.1 | Model, arama ve doğrulayıcı arayüzler arkasında değiştirilebilir. | Kısmen | Tasarımda destekleniyor, başka alanda denenmedi; şema DMSA'ya özel |

### FR-7 Kullanıcı arayüzü · Should

> The system should provide a user interface to demonstrate report generation, similar-case retrieval, and the agentic workflow.

| ID | Gereksinim | Durum | Kod / test |
|---|---|---|---|
| FR-7.1 | Web arayüzü üç görevi ayrı sekmelerde sunar. | Hazır | `ui.py` · `test_ui.py` (demo modu) |
| FR-7.2 | Görüntü değişince eski sonuçlar silinir. | Hazır | `ui.py` |
| FR-7.3 | Raporun ham JSON'u görülebilir. | Hazır | `ui.py` |

### Ek gereksinimler (proposal'da yok, `agent_plani.md`'den)

| ID | Gereksinim | Durum | Kod / test |
|---|---|---|---|
| EK-1 | Rapor hakkında İngilizce soru sorulabilir; cevap yalnız rapordan verilir ve kullanılan alanlar gösterilir. | Kısmen | Sahte model · `test_answers.py` |
| EK-2 | Model cevabı rapora karşı kontrol edilir; geçmezse şablon cümle gösterilir. | Hazır | `answers.py` · `test_answers.py` (anahtar kelime kontrolü) |

## 5. Fonksiyonel olmayan gereksinimler

`NFR-x` maddeleri ve doğrulama yöntemleri proposal'dandır.

| ID | Gereksinim | Nasıl doğrulanacak |
|---|---|---|
| NFR-1 | The system shall protect patient data and restrict access to authorized users. | Veri işleme, erişim kısıtı ve anonimleştirme incelemesi |
| NFR-2 | The system shall process supported inputs within an acceptable response time. | Uçtan uca gecikme ölçümü |
| NFR-3 | The system shall use a modular architecture that allows individual components to be updated independently. | Model, arama ve agent modüllerinin ayrı test edilip değiştirilebilmesi |
| NFR-4 | The system shall minimize hallucinations in generated reports. | Raporların referansla karşılaştırılması, desteksiz bulguların belirlenmesi |

| ID | Alt gereksinim | Durum | Not |
|---|---|---|---|
| NFR-1.1 | Arayüz yalnız yerel adreste dinler; dış paylaşım ve telemetri kapalı. | Hazır | |
| NFR-1.2 | Erişim parolayla kısıtlanır. | Kısmen | İsteğe bağlı; gerçek veriyle zorunlu olmalı |
| NFR-1.3 | Hasta verisi, indeks ve model ağırlıkları git'e girmez. | Kısmen | Bu branch'te kurallar var, `dev`'de henüz yok |
| NFR-1.4 | Yüklenen dosya kopyaları 1 saat sonra silinir. | Hazır | Süreç zorla öldürülürse kalır |
| NFR-1.5 | Veri anonimleştirilir. | Doğrulanmadı | Ara CSV'lerde hasta adı olduğu belirtiliyor |
| NFR-2.1 | Kabul edilebilir yanıt süresi için hedef değer belirlenir ve ölçülür. | Yok | Hedef henüz tanımlı değil |
| NFR-3.1 | Model, arama ve doğrulayıcı ayrı sözleşmelerle bağlanır. | Hazır | [tasarim.md](tasarim.md) §3 |
| NFR-4.1 | Şemaya uymayan ya da tutarsız rapor işaretlenir. | Hazır | Şema taslak |
| NFR-4.2 | Model yüzde değeri üretemez (`split_function` yalnız `null`). | Hazır | |
| NFR-4.3 | Raporla desteklenmeyen cevaplar engellenir. | Kısmen | Anahtar kelime kontrolü, gerçek modelle ölçülmedi |
| NFR-4.4 | Üretilen raporlar referans raporlarla karşılaştırılır. | Yok | Referans rapor metinleri gerekiyor |

## 6. Başarı ölçütleri

| Alan | Ölçüt (proposal) | Durum |
|---|---|---|
| Rapor üretimi | ROUGE-L, BERTScore; mümkünse RaTEScore; klinik doğruluk ayrıca incelenir | Yok |
| Benzer vaka | Precision@5, MRR | Kod hazır (`retrieval_metrics.py`), gerçek sonuç yok |
| İnce ayar | 7B temel ve ince ayarlı model aynı validation verisinde; eğitim süresi, en yüksek GPU belleği | Yok |
| Sistem bütünlüğü | Görev tamamlama oranı, uçtan uca gecikme | Yok |
| Son değerlendirme | Eğitim ve seçimde kullanılmamış test seti; sınırlılıklar ve hata örnekleri | Yok |

## 7. Açık noktalar

Gereksinimleri etkileyen sorular (tam liste: [agent_workflow.md](agent_workflow.md) §11):

1. **Rapor metinleri var mı?** `dev` branch'indeki etiketler VUR derecesi; FR-2, EK-1 ve rapor ölçütleri referans rapor varsayıyor.
2. **Rapor şeması** hekim onayı bekliyor.
3. **Hasta bazlı train/validation/test bölmesi** FR-3 ve bütün ölçümler için gerekli.
4. **"İlgili vaka" tanımı** Precision@5 ve MRR için hekimle netleşmeli.
