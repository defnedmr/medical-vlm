# Graph Report - medical-vlm  (2026-12-24)

## Corpus Check
- 18 files · ~9,088 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .lock 1)

## Summary
- 199 nodes · 376 edges · 12 communities (9 shown, 3 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 44 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `de56be23`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- CSE 491 Project Proposal (Group 3)
- run_exam
- ui.py
- Agent ve araçlar planı (kodlamadan önce)
- Agentic kısım: ne yaptık, nasıl çalışıyor, sırada ne var
- test_graph.py
- Storage (Parquet, SQLite, file-based)
- build_graph
- Rapor şeması kullanım planı
- medical-vlm
- test_ui.py

## God Nodes (most connected - your core abstractions)
1. `build_graph()` - 22 edges
2. `run_exam()` - 16 edges
3. `MockModel` - 14 edges
4. `Agentic kısım: ne yaptık, nasıl çalışıyor, sırada ne var` - 13 edges
5. `build_ui()` - 12 edges
6. `Image` - 12 edges
7. `State` - 12 edges
8. `MockRetriever` - 11 edges
9. `mock_check_report()` - 11 edges
10. `setup()` - 11 edges

## Surprising Connections (you probably didn't know these)
- `Held-out test set` --semantically_similar_to--> `Patient-level splits / training-only retrieval index`  [INFERRED] [semantically similar]
  docs/Project_Proposal_Group3.pdf → README.md
- `LingShu (7B / 32B)` --semantically_similar_to--> `LingShu`  [INFERRED] [semantically similar]
  README.md → docs/Project_Proposal_Group3.pdf
- `6. Gerçek parçaları takmak` --references--> `answer_question()`  [INFERRED]
  docs/agent_workflow.md → src/agent/graph.py
- `6. Gerçek parçaları takmak` --references--> `run_exam()`  [INFERRED]
  docs/agent_workflow.md → src/agent/run.py
- `Veri güvenliği` --references--> `report()`  [INFERRED]
  docs/agent_workflow.md → src/app/ui.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Agentic dev tooling (graphify, rtk, ponytail)** — readme_graphify, readme_rtk, readme_ponytail, claude_tooling [EXTRACTED 1.00]
- **Orchestrator routes report generation, validation, and retrieval** — readme_langgraph_orchestrator, readme_report_generation, readme_output_validation, readme_similar_case_retrieval, readme_gradio_interface [EXTRACTED 1.00]
- **Evaluation metrics suite** — docs_project_proposal_group3_report_metrics, docs_project_proposal_group3_retrieval_metrics, docs_project_proposal_group3_system_metrics, docs_project_proposal_group3_held_out_test_set [EXTRACTED 1.00]

## Communities (12 total, 3 thin omitted)

### Community 0 - "CSE 491 Project Proposal (Group 3)"
Cohesion: 0.07
Nodes (39): Project rules for Claude Code, Tooling, Agentic workflow, Functional requirements FR-1..FR-7, Held-out test set, HuatuoGPT-Vision, LingShu, MediVLM (+31 more)

### Community 1 - "run_exam"
Cohesion: 0.17
Nodes (10): exam_key(), run_exam(), Image, setup(), image(), test_cached_report_alone_runs_no_step(), test_failed_generation_is_tried_again(), test_other_images_or_view_get_their_own_report() (+2 more)

### Community 2 - "ui.py"
Cohesion: 0.18
Nodes (10): 6. Gerçek parçaları takmak, Veri güvenliği, answer_text(), build_ui(), full(), report(), run(), similar() (+2 more)

### Community 3 - "Agent ve araçlar planı (kodlamadan önce)"
Cohesion: 0.11
Nodes (18): 0. Dil kararı, 1. Genel akış ve ortak veri yapısı, 2. Model yerine mock (paralel geliştirmeyi mümkün kılan parça), 3. validate, 4.1 Ne yapılır, 4.2 Prompt kuralları, 4.3 Çıktı biçimi, 4.4 Otomatik kontrol (model cevabına güvenmeden) (+10 more)

### Community 4 - "Agentic kısım: ne yaptık, nasıl çalışıyor, sırada ne var"
Cohesion: 0.13
Nodes (16): 10. Öneriler (henüz karar verilmedi), 11. Açık sorular ve ekipten beklenenler, 12. Sıradaki adımlar, 1. Buraya nasıl geldik, 2. Çalıştırma, 3. Akış, 4. Girdi ve çıktı, 5. Dosyalar (+8 more)

### Community 5 - "test_graph.py"
Cohesion: 0.18
Nodes (13): parse_report(), mock_check_report(), MockModel, MockRetriever, main(), run(), test_full_assessment(), test_parse_report() (+5 more)

### Community 8 - "build_graph"
Cohesion: 0.14
Nodes (8): after_retrieve(), after_validate(), build_graph(), route_task(), Answer, Model, Retriever, State

### Community 9 - "Rapor şeması kullanım planı"
Cohesion: 0.15
Nodes (10): upload_ttl_seconds, 1. Temel fikir, 2. Eğitim verisi, 3. Alanları kim doldurur, 4. "Bilmiyorum" kuralı, 5. Görüntü birimi, 6. Çıkarım (agent), 7. Değerlendirme (+2 more)

### Community 11 - "test_ui.py"
Cohesion: 0.23
Nodes (7): png(), test_each_tab_returns_one_value_per_output(), test_run_without_images_is_rejected(), test_unreadable_report_is_shown_and_not_answered(), test_unvalidated_report_lists_its_errors(), test_uploaded_file_is_not_converted(), ui()

## Knowledge Gaps
- **11 isolated node(s):** `medical-vlm`, `Report metrics (ROUGE-L, BERTScore, RaTEScore)`, `LLaMA-Factory`, `Work plan WP1-WP7`, `Retrieval metrics (Precision@5, MRR)` (+6 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 76 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Agent ve araçlar planı (kodlamadan önce)` connect `Agent ve araçlar planı (kodlamadan önce)` to `Rapor şeması kullanım planı`?**
  _High betweenness centrality (0.120) - this node is a cross-community bridge._
- **Are the 7 inferred relationships involving `build_graph()` (e.g. with `after_retrieve()` and `after_validate()`) actually correct?**
  _`build_graph()` has 7 INFERRED edges - model-reasoned connections that need verification._
- **What connects `medical-vlm`, `Report metrics (ROUGE-L, BERTScore, RaTEScore)`, `LLaMA-Factory` to the rest of the system?**
  _11 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `CSE 491 Project Proposal (Group 3)` be split into smaller, more focused modules?**
  _Cohesion score 0.0666049953746531 - nodes in this community are weakly interconnected._
- **Why does `Agentic kısım: ne yaptık, nasıl çalışıyor, sırada ne var` connect `Agentic kısım: ne yaptık, nasıl çalışıyor, sırada ne var` to `Rapor şeması kullanım planı`, `ui.py`?**
  _High betweenness centrality (0.084) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `build_ui()` (e.g. with `full()` and `report()`) actually correct?**
  _`build_ui()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `Agent ve araçlar planı (kodlamadan önce)` be split into smaller, more focused modules?**
  _Cohesion score 0.1111111111111111 - nodes in this community are weakly interconnected._