# Tasarım

**Multi-Agent Medical AI** · CSE 491, Grup 3 · Durum: 24.12.2026

Gereksinimler: [gereksinimler.md](gereksinimler.md) · Akışın anlatımı: [agent_workflow.md](agent_workflow.md)

**Kesikli çerçeve** bu branch'te henüz olmayan parçadır.

Çizimlerin kaynağı `diagrams/` içindeki `.mmd` ve `.svg` dosyalarıdır; kaynağı değiştirince PNG kendiliğinden güncellenmez.

## 1. Bileşenler

![Bileşen diyagramı](diagrams/bilesenler.png)

Demo şu an `MockModel` ve `MockRetriever` ile çalışır. `VectorRetriever` yazıldı ama encoder olmadığı için uygulamaya bağlı değil.

## 2. Veri akışı

Bütün veri yerel makinelerde kalır.

![Veri akışı diyagramı](diagrams/veri-akisi.png)

`dev` branch'indeki ön işleme ve etiketler bu branch'ten incelenmedi; ayrıntı [agent_workflow.md](agent_workflow.md) "Neredeyiz" bölümünde.

## 3. Sınıf diyagramları

Python'da sınıf olmayan modüller `«module»` olarak gösterilir.

### 3.1 Akış ve sözleşmeler

![Sınıf diyagramı: akış ve sözleşmeler](diagrams/sinif-akis.png)

### 3.2 Benzer vaka araması ve ölçümü

![Sınıf diyagramı: benzer vaka araması ve ölçümü](diagrams/sinif-arama.png)

### 3.3 Rapor veri modeli (taslak şema)

![Sınıf diyagramı: rapor veri modeli](diagrams/sinif-rapor.png)

- En az bir böbrek bulunur. Pinhole yalnız gösterdiği tarafı doldurur.
- Her bulgu `null` olabilir: "raporda geçmiyor" demektir, "normal" demek değildir.
- Kesin tanım: [dmsa_report.schema.json](../src/data/schemas/dmsa_report.schema.json).

## 4. Sıra diyagramı: tam değerlendirme

![Sıra diyagramı: tam değerlendirme](diagrams/sira-tam-degerlendirme.png)

## 5. Etkinlik diyagramı: görevler

![Etkinlik diyagramı: görevler](diagrams/etkinlik.png)

Soru yalnız tam değerlendirmede ve rapor okunabiliyorsa cevaplanır.

## 6. Durum diyagramı: rapor

![Durum diyagramı: rapor](diagrams/durum-rapor.png)
