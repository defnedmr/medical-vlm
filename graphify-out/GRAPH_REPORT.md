# Graph Report - medical-vlm  (2026-12-24)

## Corpus Check
- 25 files · ~16,243 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .lock 1)

## Summary
- 284 nodes · 601 edges · 14 communities (10 shown, 4 thin omitted)
- Extraction: 89% EXTRACTED · 11% INFERRED · 0% AMBIGUOUS · INFERRED: 65 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `10afc119`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- CSE 491 Project Proposal (Group 3)
- run_exam
- ui.py
- Agent ve araçlar planı (kodlamadan önce)
- Agentic kısım: ne yaptık, nasıl çalışıyor, sırada ne var
- mocks.py
- Storage (Parquet, SQLite, file-based)
- build_graph
- answers.py
- medical-vlm
- build_ui
- test_answers.py

## God Nodes (most connected - your core abstractions)
1. `build_graph()` - 27 edges
2. `check_report()` - 27 edges
3. `MockModel` - 19 edges
4. `check_answer()` - 17 edges
5. `template_answer()` - 16 edges
6. `build_ui()` - 16 edges
7. `run_exam()` - 16 edges
8. `Image` - 15 edges
9. `MockRetriever` - 14 edges
10. `Agentic kısım: ne yaptık, nasıl çalışıyor, sırada ne var` - 14 edges

## Surprising Connections (you probably didn't know these)
- `Held-out test set` --semantically_similar_to--> `Patient-level splits / training-only retrieval index`  [INFERRED] [semantically similar]
  docs/Project_Proposal_Group3.pdf → README.md
- `LingShu (7B / 32B)` --semantically_similar_to--> `LingShu`  [INFERRED] [semantically similar]
  README.md → docs/Project_Proposal_Group3.pdf
- `7. Plandan ayrıldığımız yerler` --references--> `answer_question()`  [INFERRED]
  docs/agent_workflow.md → src/agent/graph.py
- `3. Akış` --references--> `answer_question()`  [INFERRED]
  docs/agent_workflow.md → src/agent/graph.py
- `6. Gerçek parçaları takmak` --references--> `answer_question()`  [INFERRED]
  docs/agent_workflow.md → src/agent/graph.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Agentic dev tooling (graphify, rtk, ponytail)** — readme_graphify, readme_rtk, readme_ponytail, claude_tooling [EXTRACTED 1.00]
- **Orchestrator routes report generation, validation, and retrieval** — readme_langgraph_orchestrator, readme_report_generation, readme_output_validation, readme_similar_case_retrieval, readme_gradio_interface [EXTRACTED 1.00]
- **Evaluation metrics suite** — docs_project_proposal_group3_report_metrics, docs_project_proposal_group3_retrieval_metrics, docs_project_proposal_group3_system_metrics, docs_project_proposal_group3_held_out_test_set [EXTRACTED 1.00]

## Communities (14 total, 4 thin omitted)

### Community 0 - "CSE 491 Project Proposal (Group 3)"
Cohesion: 0.07
Nodes (39): Project rules for Claude Code, Tooling, Agentic workflow, Functional requirements FR-1..FR-7, Held-out test set, HuatuoGPT-Vision, LingShu, MediVLM (+31 more)

### Community 1 - "run_exam"
Cohesion: 0.39
Nodes (8): run_exam(), setup(), image(), test_cached_report_alone_runs_no_step(), test_failed_generation_is_tried_again(), test_other_images_or_view_get_their_own_report(), test_report_is_generated_once_per_exam(), test_unvalidated_report_stays_unvalidated_when_reused()

### Community 2 - "ui.py"
Cohesion: 0.13
Nodes (4): upload_ttl_seconds, exam_key(), _well(), to_images()

### Community 3 - "Agent ve araçlar planı (kodlamadan önce)"
Cohesion: 0.07
Nodes (27): 0. Dil kararı, 1. Genel akış ve ortak veri yapısı, 2. Model yerine mock (paralel geliştirmeyi mümkün kılan parça), 3. validate, 4.1 Ne yapılır, 4.2 Prompt kuralları, 4.3 Çıktı biçimi, 4.4 Otomatik kontrol (model cevabına güvenmeden) (+19 more)

### Community 4 - "Agentic kısım: ne yaptık, nasıl çalışıyor, sırada ne var"
Cohesion: 0.08
Nodes (29): 10. Öneriler (henüz karar verilmedi), 11. Açık sorular ve ekipten beklenenler, 12. Sıradaki adımlar, 1. Buraya nasıl geldik, 2. Çalıştırma, 3. Akış, 4. Girdi ve çıktı, 5. Dosyalar (+21 more)

### Community 5 - "mocks.py"
Cohesion: 0.19
Nodes (11): parse_report(), _asked_fields(), MockRetriever, run(), test_full_assessment(), test_parse_report(), test_rejects_bad_input(), test_report() (+3 more)

### Community 8 - "build_graph"
Cohesion: 0.11
Nodes (8): after_retrieve(), after_validate(), build_graph(), route_task(), Image, Model, Retriever, State

### Community 9 - "answers.py"
Cohesion: 0.19
Nodes (18): check_answer(), _cited(), _clause_flags(), _get(), _leaves(), _other_sentences(), _reported(), _sentences() (+10 more)

### Community 12 - "build_ui"
Cohesion: 0.10
Nodes (26): answer(), cases(), empty(), _fields(), _label(), _not_applicable(), report(), status() (+18 more)

### Community 13 - "test_answers.py"
Cohesion: 0.18
Nodes (9): MockModel, ask(), Scripted, test_answer_rejected_twice_is_replaced_by_the_template(), test_bad_answers_are_flagged(), test_good_answers_pass(), test_mock_answers_about_what_was_asked(), test_rejected_answer_is_retried_with_the_reasons() (+1 more)

## Knowledge Gaps
- **11 isolated node(s):** `medical-vlm`, `Report metrics (ROUGE-L, BERTScore, RaTEScore)`, `Retrieval metrics (Precision@5, MRR)`, `System metrics (task completion rate, end-to-end latency)`, `BiomedCLIP baseline` (+6 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 99 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **4 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `check_report()` connect `Agentic kısım: ne yaptık, nasıl çalışıyor, sırada ne var` to `run_exam`, `ui.py`, `mocks.py`, `build_ui`, `test_answers.py`?**
  _High betweenness centrality (0.092) - this node is a cross-community bridge._
- **Are the 10 inferred relationships involving `build_graph()` (e.g. with `after_retrieve()` and `after_validate()`) actually correct?**
  _`build_graph()` has 10 INFERRED edges - model-reasoned connections that need verification._
- **What connects `medical-vlm`, `Report metrics (ROUGE-L, BERTScore, RaTEScore)`, `Retrieval metrics (Precision@5, MRR)` to the rest of the system?**
  _11 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `CSE 491 Project Proposal (Group 3)` be split into smaller, more focused modules?**
  _Cohesion score 0.0666049953746531 - nodes in this community are weakly interconnected._
- **Why does `build_graph()` connect `build_graph` to `run_exam`, `ui.py`, `Agentic kısım: ne yaptık, nasıl çalışıyor, sırada ne var`, `mocks.py`, `answers.py`, `build_ui`, `test_answers.py`?**
  _High betweenness centrality (0.063) - this node is a cross-community bridge._
- **Are the 13 inferred relationships involving `check_report()` (e.g. with `10. Öneriler (henüz karar verilmedi)` and `1. Buraya nasıl geldik`) actually correct?**
  _`check_report()` has 13 INFERRED edges - model-reasoned connections that need verification._
- **Should `ui.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13043478260869565 - nodes in this community are weakly interconnected._