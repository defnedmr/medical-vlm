# Graph Report - medical-vlm  (2026-12-24)

## Corpus Check
- 30 files · ~18,139 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .lock 1)

## Summary
- 340 nodes · 763 edges · 15 communities (12 shown, 3 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 75 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `6f069f72`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- CSE 491 Project Proposal (Group 3)
- run_exam
- Image
- Agent ve araçlar planı (kodlamadan önce)
- Agentic kısım: ne yaptık, nasıl çalışıyor, sırada ne var
- agent_workflow.md
- Storage (Parquet, SQLite, file-based)
- build_graph
- answers.py
- medical-vlm
- test_retrieval.py
- build_ui
- ui.py
- pytest

## God Nodes (most connected - your core abstractions)
1. `check_report()` - 29 edges
2. `build_graph()` - 29 edges
3. `MockModel` - 21 edges
4. `Image` - 17 edges
5. `check_answer()` - 17 edges
6. `template_answer()` - 16 edges
7. `build_ui()` - 16 edges
8. `run_exam()` - 16 edges
9. `evaluate()` - 15 edges
10. `Agentic kısım: ne yaptık, nasıl çalışıyor, sırada ne var` - 14 edges

## Surprising Connections (you probably didn't know these)
- `Held-out test set` --semantically_similar_to--> `Patient-level splits / training-only retrieval index`  [INFERRED] [semantically similar]
  docs/Project_Proposal_Group3.pdf → README.md
- `LingShu (7B / 32B)` --semantically_similar_to--> `LingShu`  [INFERRED] [semantically similar]
  README.md → docs/Project_Proposal_Group3.pdf
- `Benzer vaka araması` --references--> `file_hash()`  [INFERRED]
  docs/agent_workflow.md → src/agent/run.py
- `7. Plandan ayrıldığımız yerler` --references--> `answer_question()`  [INFERRED]
  docs/agent_workflow.md → src/agent/graph.py
- `6. Gerçek parçaları takmak` --references--> `VectorRetriever`  [INFERRED]
  docs/agent_workflow.md → src/retrieval/search.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Agentic dev tooling (graphify, rtk, ponytail)** — readme_graphify, readme_rtk, readme_ponytail, claude_tooling [EXTRACTED 1.00]
- **Orchestrator routes report generation, validation, and retrieval** — readme_langgraph_orchestrator, readme_report_generation, readme_output_validation, readme_similar_case_retrieval, readme_gradio_interface [EXTRACTED 1.00]
- **Evaluation metrics suite** — docs_project_proposal_group3_report_metrics, docs_project_proposal_group3_retrieval_metrics, docs_project_proposal_group3_system_metrics, docs_project_proposal_group3_held_out_test_set [EXTRACTED 1.00]

## Communities (15 total, 3 thin omitted)

### Community 0 - "CSE 491 Project Proposal (Group 3)"
Cohesion: 0.07
Nodes (39): Project rules for Claude Code, Tooling, Agentic workflow, Functional requirements FR-1..FR-7, Held-out test set, HuatuoGPT-Vision, LingShu, MediVLM (+31 more)

### Community 1 - "run_exam"
Cohesion: 0.31
Nodes (10): 6. Gerçek parçaları takmak, Veri güvenliği, run_exam(), setup(), image(), test_cached_report_alone_runs_no_step(), test_failed_generation_is_tried_again(), test_other_images_or_view_get_their_own_report() (+2 more)

### Community 2 - "Image"
Cohesion: 0.13
Nodes (6): exam_key(), file_hash(), Image, Case, _unit(), VectorRetriever

### Community 3 - "Agent ve araçlar planı (kodlamadan önce)"
Cohesion: 0.11
Nodes (18): 0. Dil kararı, 1. Genel akış ve ortak veri yapısı, 2. Model yerine mock (paralel geliştirmeyi mümkün kılan parça), 3. validate, 4.1 Ne yapılır, 4.2 Prompt kuralları, 4.3 Çıktı biçimi, 4.4 Otomatik kontrol (model cevabına güvenmeden) (+10 more)

### Community 4 - "Agentic kısım: ne yaptık, nasıl çalışıyor, sırada ne var"
Cohesion: 0.09
Nodes (26): 10. Öneriler (henüz karar verilmedi), 11. Açık sorular ve ekipten beklenenler, 12. Sıradaki adımlar, 1. Buraya nasıl geldik, 2. Çalıştırma, 3. Akış, 4. Girdi ve çıktı, 5. Dosyalar (+18 more)

### Community 5 - "agent_workflow.md"
Cohesion: 0.11
Nodes (11): upload_ttl_seconds, 1. Temel fikir, 2. Eğitim verisi, 3. Alanları kim doldurur, 4. "Bilmiyorum" kuralı, 5. Görüntü birimi, 6. Çıkarım (agent), 7. Değerlendirme (+3 more)

### Community 8 - "build_graph"
Cohesion: 0.14
Nodes (7): after_retrieve(), after_validate(), build_graph(), route_task(), Model, Retriever, State

### Community 9 - "answers.py"
Cohesion: 0.12
Nodes (26): check_answer(), _cited(), _clause_flags(), _get(), _leaves(), _other_sentences(), _reported(), _sentences() (+18 more)

### Community 11 - "test_retrieval.py"
Cohesion: 0.28
Nodes (13): case(), ids(), images(), search(), test_a_patient_in_two_splits_is_refused(), test_a_result_carries_no_patient_data(), test_an_unusable_embedding_is_refused(), test_closest_cases_come_first_by_direction_not_length() (+5 more)

### Community 12 - "build_ui"
Cohesion: 0.10
Nodes (26): answer(), cases(), empty(), _fields(), _label(), _not_applicable(), report(), status() (+18 more)

### Community 13 - "ui.py"
Cohesion: 0.11
Nodes (14): parse_report(), _asked_fields(), MockModel, MockRetriever, main(), _schema_errors(), run(), test_full_assessment() (+6 more)

### Community 14 - "pytest"
Cohesion: 0.14
Nodes (16): Retrieval ölçümü, evaluate(), findings(), random_precision(), random_reciprocal_rank(), reciprocal_rank(), same_findings(), shared_finding() (+8 more)

## Knowledge Gaps
- **11 isolated node(s):** `medical-vlm`, `Report metrics (ROUGE-L, BERTScore, RaTEScore)`, `Retrieval metrics (Precision@5, MRR)`, `System metrics (task completion rate, end-to-end latency)`, `BiomedCLIP baseline` (+6 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 111 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `check_report()` connect `Agentic kısım: ne yaptık, nasıl çalışıyor, sırada ne var` to `run_exam`, `answers.py`, `test_retrieval.py`, `build_ui`, `ui.py`?**
  _High betweenness centrality (0.083) - this node is a cross-community bridge._
- **Are the 14 inferred relationships involving `check_report()` (e.g. with `10. Öneriler (henüz karar verilmedi)` and `1. Buraya nasıl geldik`) actually correct?**
  _`check_report()` has 14 INFERRED edges - model-reasoned connections that need verification._
- **What connects `medical-vlm`, `Report metrics (ROUGE-L, BERTScore, RaTEScore)`, `Retrieval metrics (Precision@5, MRR)` to the rest of the system?**
  _11 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `CSE 491 Project Proposal (Group 3)` be split into smaller, more focused modules?**
  _Cohesion score 0.0666049953746531 - nodes in this community are weakly interconnected._
- **Why does `Agent ve araçlar planı (kodlamadan önce)` connect `Agent ve araçlar planı (kodlamadan önce)` to `agent_workflow.md`?**
  _High betweenness centrality (0.083) - this node is a cross-community bridge._
- **Are the 10 inferred relationships involving `build_graph()` (e.g. with `after_retrieve()` and `after_validate()`) actually correct?**
  _`build_graph()` has 10 INFERRED edges - model-reasoned connections that need verification._
- **Should `Image` be split into smaller, more focused modules?**
  _Cohesion score 0.1282051282051282 - nodes in this community are weakly interconnected._