# Tasarım

**Multi-Agent Medical AI** · CSE 491, Grup 3 · Durum: 24.12.2026

Gereksinimler: [gereksinimler.md](gereksinimler.md) · Akışın anlatımı: [agent_workflow.md](agent_workflow.md)

**Kesikli çerçeve** bu branch'te henüz olmayan parçadır.

## 1. Bileşenler

```mermaid
flowchart TB
    hekim["Hekim"] --> ui

    subgraph app["Arayüz · src/app"]
        ui["ui.py"] --> render["render.py"]
        ui --> theme["theme.py"]
    end

    subgraph agent["Agent · src/agent"]
        run["run.py"] --> graph_py["graph.py"]
        graph_py --> answers["answers.py"]
    end

    ui --> run
    graph_py --> model["Model arayüzü"]
    graph_py --> retriever["Retriever arayüzü"]
    graph_py --> checks["report_checks.py"]
    checks --> schema["dmsa_report.schema.json"]

    model --- mockm["MockModel"]
    model --- lingshu["LingShu"]
    retriever --- mockr["MockRetriever"]
    retriever --- search["search.py · VectorRetriever"]
    search --> encoder["Encoder"]
    search --> index["Vaka indeksi"]
    metrics["retrieval_metrics.py"] --> search

    classDef planned stroke-dasharray: 6 4
    class lingshu,encoder,index planned
```

Demo şu an `MockModel` ve `MockRetriever` ile çalışır. `VectorRetriever` yazıldı ama encoder olmadığı için uygulamaya bağlı değil.

## 2. Veri akışı

Bütün veri yerel makinelerde kalır.

```mermaid
flowchart LR
    dicom[("DICOM")] --> prep["Ön işleme (dev branch)"]
    prep --> data[(".npy + etiket tabloları")]
    data --> split["Hasta bazlı split"]

    split -->|train| lora["LoRA ince ayar"]
    lora --> lingshu["LingShu"]
    split -->|train| enc["Encoder"]
    enc --> index[("Vaka indeksi")]
    split -->|"validation / test"| eval["Değerlendirme (yalnız arama kodu var)"]

    exam["Yeni muayene"] --> prep2["Aynı ön işleme"]
    prep2 --> lingshu
    prep2 --> enc
    lingshu --> report["Taslak rapor"]
    index --> similar["Benzer vakalar"]

    classDef planned stroke-dasharray: 6 4
    class split,lora,lingshu,enc,index,prep2 planned
```

`dev` branch'indeki ön işleme ve etiketler bu branch'ten incelenmedi; ayrıntı [agent_workflow.md](agent_workflow.md) "Neredeyiz" bölümünde.

## 3. Sınıf diyagramları

Python'da sınıf olmayan modüller `«module»` olarak gösterilir.

### 3.1 Akış ve sözleşmeler

```mermaid
classDiagram
    direction TB

    class State {
        <<TypedDict>>
        +task: Task
        +exam_id: str
        +images: list~Image~
        +question: str
        +raw_report: str
        +report: dict
        +report_errors: list~str~
        +attempts: int
        +status: Status
        +similar_cases: list~dict~
        +answer: Answer
        +answer_flags: list~str~
        +trace: list~str~
    }
    class Image {
        <<TypedDict>>
        +path: str
        +view: ANT, POST, pinhole
        +side: left, right, None
    }
    class Answer {
        <<TypedDict>>
        +verdict: Verdict
        +answer: str
        +used_fields: list~str~
    }
    class Model {
        <<interface>>
        +generate(images, errors) str
        +answer(report, question, flags) Answer
    }
    class Retriever {
        <<interface>>
        +retrieve(exam_id, images) list~dict~
    }
    class MockModel {
        +generate(images, errors) str
        +answer(report, question, flags) Answer
    }
    class MockRetriever {
        +retrieve(exam_id, images) list~dict~
    }
    class graph_py["graph"] {
        <<module>>
        +build_graph(model, retriever, check_report) CompiledGraph
        +parse_report(raw) dict
    }
    class run {
        <<module>>
        +run_exam(graph, cache, task, images, question) State
        +exam_key(images) str
    }
    class answers {
        <<module>>
        +check_answer(report, answer) list~str~
        +template_answer(report, used_fields) Answer
    }
    class report_checks {
        <<module>>
        +check_report(report) list~str~
    }

    State o-- "1..*" Image
    State o-- "0..1" Answer
    MockModel ..|> Model
    MockRetriever ..|> Retriever
    run ..> graph_py : invoke
    graph_py ..> State : günceller
    graph_py ..> Model
    graph_py ..> Retriever
    graph_py ..> answers
    graph_py ..> report_checks
```

### 3.2 Benzer vaka araması ve ölçümü

```mermaid
classDiagram
    direction LR

    class Retriever {
        <<interface>>
        +retrieve(exam_id, images) list~dict~
    }
    class VectorRetriever {
        +encode: Encoder
        +cases: list~Case~
        +vectors: ndarray
        +top_k: int
        +rank(vector, exclude) list
        +retrieve(exam_id, images) list~dict~
    }
    class Case {
        <<TypedDict>>
        +case_id: str
        +patient_id: str
        +split: train, validation, test
        +image_hashes: list~str~
        +vector: ndarray
        +report: dict
    }
    class Encoder {
        <<callable>>
        +encode(images) ndarray
    }
    class retrieval_metrics {
        <<module>>
        +evaluate(cases, split, top_k) dict
        +same_findings(query, case) bool
        +shared_finding(query, case) bool
        +reciprocal_rank(hits) float
        +random_precision(relevant, total, k) float
        +random_reciprocal_rank(relevant, total) float
    }

    VectorRetriever ..|> Retriever
    VectorRetriever o-- "0..*" Case : yalnız train
    VectorRetriever ..> Encoder
    retrieval_metrics ..> VectorRetriever : rank
```

### 3.3 Rapor veri modeli (taslak şema)

```mermaid
classDiagram
    direction TB

    class Report {
        +case_id: str
        +impression: str
        +split_function: null
        +evidence: list~str~
        +unmapped: list~str~
    }
    class ReportMeta {
        +technical_notes: suboptimal
        +comparison: str
    }
    class Kidney {
        +status: visualized, not_visualized
        +position: normal, ectopic
        +size: normal, small, atrophic, enlarged
        +size_severity: Severity
        +uptake: normal, reduced, absent
        +uptake_severity: Severity
        +uptake_extent: focal, diffuse
    }
    class Defects {
        +present: bool
    }
    class DefectSite {
        +pole: upper, mid, lower
        +interpretation: scar, acute_pyelonephritis, indeterminate
        +certainty: definite, possible
    }
    class Severity {
        <<enumeration>>
        mild
        moderate
        severe
    }

    Report *-- "0..1" ReportMeta
    Report *-- "0..1" Kidney : left
    Report *-- "0..1" Kidney : right
    Kidney *-- "1" Defects
    Defects *-- "0..*" DefectSite
    Kidney ..> Severity
```

- En az bir böbrek bulunur. Pinhole yalnız gösterdiği tarafı doldurur.
- Her bulgu `null` olabilir: "raporda geçmiyor" demektir, "normal" demek değildir.
- Kesin tanım: [dmsa_report.schema.json](../src/data/schemas/dmsa_report.schema.json).

## 4. Sıra diyagramı: tam değerlendirme

```mermaid
sequenceDiagram
    actor H as Hekim
    participant UI as Arayüz
    participant R as run_exam
    participant G as Graf
    participant M as Model
    participant V as check_report
    participant S as Retriever
    participant A as answers

    H->>UI: görüntüler ve soru
    UI->>R: run_exam("full", images, question)
    R->>G: invoke(state)

    opt Rapor önbellekte yoksa
        loop hata kalmayana kadar, en fazla 3 deneme
            G->>M: generate(images, errors)
            M-->>G: ham JSON
            G->>V: check_report(report)
            V-->>G: hata listesi
        end
    end

    G->>S: retrieve(exam_id, images)
    S-->>G: en benzer k vaka

    opt Soru var ve rapor okunabiliyorsa
        loop kontrol geçene kadar, en fazla 2 deneme
            G->>M: answer(report, question, flags)
            M-->>G: cevap
            G->>A: check_answer(report, cevap)
            A-->>G: flags
        end
        opt Hâlâ geçmiyorsa
            G->>A: template_answer(report, used_fields)
            A-->>G: şablon cevap
        end
    end

    G-->>R: state
    R->>R: ok / unvalidated raporu önbelleğe yaz
    R-->>UI: sonuç
    UI-->>H: durum, cevap, rapor, benzer vakalar, adımlar
```

## 5. Etkinlik diyagramı: görevler

```mermaid
flowchart TD
    start((" ")) --> task{"Görev?"}
    task -->|"rapor, tam"| cached{"Önbellekte?"}
    task -->|"benzer vaka"| retrieve["Benzer vakaları getir"]

    cached -->|hayır| generate["Rapor üret"]
    generate --> validate["Doğrula"]
    validate --> retry{"Yeniden?"}
    retry -->|"hata var, hak var"| generate
    retry -->|hayır| full{"Tam görev?"}
    cached -->|evet| full

    full -->|evet| retrieve
    full -->|hayır| done(((" ")))

    retrieve --> ask{"Soru?"}
    ask -->|"var"| answer["Cevapla ve kontrol et"]
    ask -->|"yok"| done
    answer --> done
```

Soru yalnız tam değerlendirmede ve rapor okunabiliyorsa cevaplanır.

## 6. Durum diyagramı: rapor

```mermaid
stateDiagram-v2
    state "Üretiliyor" as generating
    state "Doğrulanıyor" as validating

    [*] --> generating
    generating --> validating
    validating --> generating: hata var, deneme hakkı var
    validating --> ok: hata yok
    validating --> unvalidated: hak bitti, JSON okunabiliyor
    validating --> failed: hak bitti, JSON okunamıyor

    ok --> [*]: önbelleğe yazılır
    unvalidated --> [*]: uyarıyla gösterilir, önbelleğe yazılır
    failed --> [*]: saklanmaz, sonraki istekte yeniden denenir
```
