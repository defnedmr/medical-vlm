# Graph Report - medical-vlm  (2026-12-24)

## Corpus Check
- 12 files · ~7,493 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .lock 1)

## Summary
- 150 nodes · 236 edges · 11 communities (8 shown, 3 thin omitted)
- Extraction: 85% EXTRACTED · 15% INFERRED · 0% AMBIGUOUS · INFERRED: 36 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `3fdc689a`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- CSE 491 Project Proposal (Group 3)
- Agentic workflow
- Similar-case retrieval
- Agent ve araçlar planı (kodlamadan önce)
- Agentic kısım: ne yaptık, nasıl çalışıyor, sırada ne var
- test_graph.py
- Storage (Parquet, SQLite, file-based)
- build_graph
- Rapor şeması kullanım planı
- medical-vlm

## God Nodes (most connected - your core abstractions)
1. `build_graph()` - 16 edges
2. `Agentic kısım: ne yaptık, nasıl çalışıyor, sırada ne var` - 13 edges
3. `Agent ve araçlar planı (kodlamadan önce)` - 11 edges
4. `CSE 491 Project Proposal (Group 3)` - 11 edges
5. `MockModel` - 10 edges
6. `run()` - 10 edges
7. `Rapor şeması kullanım planı` - 9 edges
8. `Image` - 9 edges
9. `4. answer: muayene sorusunu LingShu cevaplar` - 8 edges
10. `State` - 7 edges

## Surprising Connections (you probably didn't know these)
- `Held-out test set` --semantically_similar_to--> `Patient-level splits / training-only retrieval index`  [INFERRED] [semantically similar]
  docs/Project_Proposal_Group3.pdf → README.md
- `LingShu (7B / 32B)` --semantically_similar_to--> `LingShu`  [INFERRED] [semantically similar]
  README.md → docs/Project_Proposal_Group3.pdf
- `Data safety` --implements--> `Patient data protection (NFR-1)`  [INFERRED]
  CLAUDE.md → docs/Project_Proposal_Group3.pdf
- `6. Gerçek parçaları takmak` --references--> `State`  [INFERRED]
  docs/agent_workflow.md → src/agent/state.py
- `Multi-Agent Medical AI` --references--> `Decision support, not autonomous diagnosis`  [INFERRED]
  README.md → docs/Project_Proposal_Group3.pdf

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Agentic dev tooling (graphify, rtk, ponytail)** — readme_graphify, readme_rtk, readme_ponytail, claude_tooling [EXTRACTED 1.00]
- **Orchestrator routes report generation, validation, and retrieval** — readme_langgraph_orchestrator, readme_report_generation, readme_output_validation, readme_similar_case_retrieval, readme_gradio_interface [EXTRACTED 1.00]
- **Evaluation metrics suite** — docs_project_proposal_group3_report_metrics, docs_project_proposal_group3_retrieval_metrics, docs_project_proposal_group3_system_metrics, docs_project_proposal_group3_held_out_test_set [EXTRACTED 1.00]

## Communities (11 total, 3 thin omitted)

### Community 0 - "CSE 491 Project Proposal (Group 3)"
Cohesion: 0.16
Nodes (17): Project rules for Claude Code, Held-out test set, HuatuoGPT-Vision, LingShu, MediVLM, CSE 491 Project Proposal (Group 3), Renal nuclear imaging dataset (static and pinhole, ~2000 patients), Report metrics (ROUGE-L, BERTScore, RaTEScore) (+9 more)

### Community 1 - "Agentic workflow"
Cohesion: 0.15
Nodes (13): Agentic workflow, Functional requirements FR-1..FR-7, Non-functional requirements NFR-1..NFR-4, Observe, Align, and Enhance, Output validation, Retrieval metrics (Precision@5, MRR), Similar-case retrieval, System metrics (task completion rate, end-to-end latency) (+5 more)

### Community 2 - "Similar-case retrieval"
Cohesion: 0.21
Nodes (9): Tooling, BiomedCLIP baseline, FAISS, Find similar cases workflow, graphify, Local MLflow, ponytail plugin, rtk (Rust Token Killer) (+1 more)

### Community 3 - "Agent ve araçlar planı (kodlamadan önce)"
Cohesion: 0.11
Nodes (18): 0. Dil kararı, 1. Genel akış ve ortak veri yapısı, 2. Model yerine mock (paralel geliştirmeyi mümkün kılan parça), 3. validate, 4.1 Ne yapılır, 4.2 Prompt kuralları, 4.3 Çıktı biçimi, 4.4 Otomatik kontrol (model cevabına güvenmeden) (+10 more)

### Community 4 - "Agentic kısım: ne yaptık, nasıl çalışıyor, sırada ne var"
Cohesion: 0.14
Nodes (16): 10. Öneriler (henüz karar verilmedi), 11. Açık sorular ve ekipten beklenenler, 12. Sıradaki adımlar, 1. Buraya nasıl geldik, 2. Çalıştırma, 3. Akış, 4. Girdi ve çıktı, 5. Dosyalar (+8 more)

### Community 5 - "test_graph.py"
Cohesion: 0.15
Nodes (14): parse_report(), mock_check_report(), MockModel, MockRetriever, Answer, Image, run(), test_full_assessment() (+6 more)

### Community 8 - "build_graph"
Cohesion: 0.12
Nodes (7): after_retrieve(), after_validate(), build_graph(), route_task(), Model, Retriever, State

### Community 9 - "Rapor şeması kullanım planı"
Cohesion: 0.18
Nodes (9): 1. Temel fikir, 2. Eğitim verisi, 3. Alanları kim doldurur, 4. "Bilmiyorum" kuralı, 5. Görüntü birimi, 6. Çıkarım (agent), 7. Değerlendirme, 8. Yapılacaklar (+1 more)

## Knowledge Gaps
- **11 isolated node(s):** `medical-vlm`, `Report metrics (ROUGE-L, BERTScore, RaTEScore)`, `LLaMA-Factory`, `Work plan WP1-WP7`, `Retrieval metrics (Precision@5, MRR)` (+6 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 63 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Agent ve araçlar planı (kodlamadan önce)` connect `Agent ve araçlar planı (kodlamadan önce)` to `Rapor şeması kullanım planı`?**
  _High betweenness centrality (0.136) - this node is a cross-community bridge._
- **Are the 7 inferred relationships involving `build_graph()` (e.g. with `after_retrieve()` and `after_validate()`) actually correct?**
  _`build_graph()` has 7 INFERRED edges - model-reasoned connections that need verification._
- **What connects `medical-vlm`, `Report metrics (ROUGE-L, BERTScore, RaTEScore)`, `LLaMA-Factory` to the rest of the system?**
  _11 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Agent ve araçlar planı (kodlamadan önce)` be split into smaller, more focused modules?**
  _Cohesion score 0.1111111111111111 - nodes in this community are weakly interconnected._
- **Why does `Agentic kısım: ne yaptık, nasıl çalışıyor, sırada ne var` connect `Agentic kısım: ne yaptık, nasıl çalışıyor, sırada ne var` to `Rapor şeması kullanım planı`?**
  _High betweenness centrality (0.094) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `MockModel` (e.g. with `Answer` and `Image`) actually correct?**
  _`MockModel` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `Agentic kısım: ne yaptık, nasıl çalışıyor, sırada ne var` be split into smaller, more focused modules?**
  _Cohesion score 0.14166666666666666 - nodes in this community are weakly interconnected._