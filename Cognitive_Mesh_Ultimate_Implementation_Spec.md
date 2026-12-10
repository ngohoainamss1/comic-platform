# COGNITIVE MESH ULTIMATE

## Tài liệu tổng hợp kiến trúc và kế hoạch triển khai Multi-Agent AI

**Phiên bản:** 1.0\
**Ngày:** 05/11/2026\
**Nền tảng mục tiêu:** Windows 11 · Antigravity CLI · EasyCLIProxyAPI ·
Gemini Flash Lite\
**Mục tiêu:** Xây dựng một hệ thống AI đa tác nhân tổng quát, có khả
năng lập kế hoạch, nghiên cứu, suy luận nhiều nhánh, phản biện, kiểm
chứng, sử dụng công cụ và tích lũy kinh nghiệm.

------------------------------------------------------------------------

# 1. Tóm tắt quyết định

Tên dự án: **Cognitive Mesh Ultimate -- Adaptive Hybrid**.

Thiết kế được chốt:

-   5 agent lõi: Planner, Explorer, Researcher, Critic, Verifier.
-   Agent động được tạo theo nhiệm vụ, không duy trì số lượng cố định.
-   Meta-Agent điều phối; Final Judge tổng hợp kết quả.
-   Python là lớp điều phối độc lập; Antigravity CLI là giao diện/điểm
    tích hợp.
-   EasyCLIProxyAPI là cổng truy cập model.
-   Gemini Flash Lite là model mặc định cho các agent ở giai đoạn đầu.
-   LangGraph quản lý workflow có trạng thái; AsyncIO quản lý tác vụ
    đồng thời.
-   Memory triển khai theo hướng Hybrid: SQLite trước, Qdrant sau, Neo4j
    ở giai đoạn mở rộng.
-   Ưu tiên kiểm chứng bằng nguồn, công cụ và test thực tế thay vì chỉ
    dựa vào đồng thuận của nhiều model.
-   Hệ thống thích ứng độ sâu suy luận theo độ khó; không chạy mọi kỹ
    thuật trong mọi nhiệm vụ.

**Nguyên tắc quan trọng:** nhiều lần gọi cùng một model không tự động
tạo ra trí tuệ độc lập hay bảo đảm kết quả đúng. Lợi ích đến từ phân
vai, đa dạng chiến lược, thông tin đầu vào phù hợp, công cụ kiểm chứng
và đánh giá chất lượng.

# 2. Mục tiêu và phạm vi

## 2.1 Mục tiêu

1.  Tiếp nhận yêu cầu tổng quát bằng ngôn ngữ tự nhiên.
2.  Phân loại nhiệm vụ và ước lượng độ khó.
3.  Lập kế hoạch, chia nhỏ công việc thành DAG.
4.  Gọi nhiều agent song song hoặc tuần tự.
5.  Tạo nhiều phương án và so sánh.
6.  Phản biện, tìm giả định sai và phản ví dụ.
7.  Truy xuất tài liệu, dữ liệu và nguồn web khi cần.
8.  Kiểm chứng câu trả lời, code và kết quả công cụ.
9.  Lưu kinh nghiệm đã được xác minh để tái sử dụng.
10. Theo dõi token, latency, lỗi, quota và chất lượng.

## 2.2 Không phải mục tiêu

-   Không khẳng định hệ thống có trí tuệ tổng quát như con người.
-   Không mặc định có thể tăng quota bằng cách tạo nhiều agent hoặc
    OAuth.
-   Không chạy hàng trăm request đồng thời một cách không kiểm soát.
-   Không tự động ghi đè, xóa hoặc sửa file gốc của người dùng.
-   Không coi kết quả được nhiều agent đồng ý là sự thật nếu thiếu bằng
    chứng.
-   Không fine-tune Gemini; giai đoạn đầu chỉ cải thiện orchestration,
    prompt, memory và công cụ.

# 3. Kiến trúc tổng thể

``` text
Người dùng
   |
Antigravity CLI / (Dashboard ở giai đoạn sau)
   |
Python Cognitive Engine
   |
   +-- Meta Brain / Complexity Router
   +-- Planner / DAG Builder
   +-- Agent Factory / Agent Registry
   +-- Adaptive Scheduler
   +-- Reasoning Engine
   +-- Collaboration Engine
   +-- Knowledge & Memory Engine
   +-- Tool Registry / MCP
   +-- Verification Engine
   +-- Final Judge
   |
Provider Adapter
   |
EasyCLIProxyAPI
   |
Gemini Flash Lite (model mặc định)
```

Các thành phần phải tách rời. Có thể thay model, proxy hoặc framework mà
không phải viết lại toàn bộ hệ thống.

## 3.1 Topology phối hợp

Dùng **Hybrid Topology**:

-   Supervisor trung tâm điều phối.
-   Agent chuyên môn xử lý các nhánh song song.
-   DAG biểu diễn phụ thuộc nhiệm vụ.
-   Message bus/state store truyền kết quả có cấu trúc.
-   Agent chỉ nhận context liên quan, không nhận toàn bộ lịch sử mặc
    định.
-   Judge tổng hợp từ kết quả, bằng chứng và trạng thái kiểm chứng.

# 4. Năm agent lõi

  -----------------------------------------------------------------------
  Agent                   Trách nhiệm             Kỹ thuật chính
  ----------------------- ----------------------- -----------------------
  Planner                 Hiểu yêu cầu, lập kế    Plan-and-Solve, HTN,
                          hoạch, chia DAG         Least-to-Most

  Explorer                Tạo và tìm kiếm nhiều   Self-Consistency, ToT,
                          phương án               GoT, LATS

  Researcher              Tìm nguồn, đọc tài      Web/RAG, Hybrid
                          liệu, truy xuất tri     Retrieval, Reranking
                          thức                    

  Critic                  Phản biện, tìm lỗi, giả Debate, Devil's
                          định và phản ví dụ      Advocate, Red Team

  Verifier                Kiểm tra độc lập bằng   CoVe, Claim
                          bằng chứng/công cụ/test Verification, Automated
                                                  Testing
  -----------------------------------------------------------------------

Các vai trò bổ trợ:

-   **Meta-Agent:** chọn chiến lược, phân công, theo dõi và dừng.
-   **Dynamic Agent Factory:** tạo agent chuyên môn theo nhu cầu.
-   **Final Judge:** tổng hợp và đánh giá kết quả.
-   **Memory Manager:** truy xuất, xác minh và lưu kinh nghiệm.
-   **Tool Manager:** kiểm soát công cụ, schema và quyền hạn.

Judge không được mặc định tự xác nhận kết quả của chính nó. Với nhiệm vụ
quan trọng, Verifier phải độc lập với nhánh tạo đáp án.

# 5. Reasoning Engine -- danh mục kỹ thuật

Không phải kỹ thuật nào cũng cần chạy cùng lúc. Engine chọn chiến lược
dựa trên loại nhiệm vụ, độ khó, mức bất định và chi phí.

## 5.1 Suy luận và lập kế hoạch

-   Chain-of-Thought orchestration (quản lý các bước suy luận, không yêu
    cầu tiết lộ suy luận nội bộ).
-   Self-Consistency.
-   Self-Discover.
-   Plan-and-Solve.
-   Least-to-Most.
-   Analogical Reasoning.
-   Abductive, Deductive và Inductive Reasoning.
-   Counterfactual Reasoning.
-   Program-of-Thought.
-   Constraint-Based Reasoning.
-   Case-Based Reasoning.
-   ReAct.
-   CodeAct.
-   Tool-Augmented Reasoning.

## 5.2 Tìm kiếm nhiều nhánh

-   Tree of Thoughts (ToT).
-   Graph of Thoughts (GoT).
-   Language Agent Tree Search (LATS).
-   Monte Carlo Tree Search (MCTS).
-   Beam Search.
-   Best-First Search.
-   Breadth-First Search.
-   Depth-First Search.
-   Iterative Deepening.
-   Branch and Bound.
-   Backtracking.
-   Hierarchical Search.
-   Verifier-Guided Search.

## 5.3 Phản biện và cải thiện

-   Reflection.
-   Reflexion.
-   Self-Refine.
-   CRITIC/tool-based critique.
-   Constitutional Evaluation.
-   Error-Driven Revision.
-   Recursive Improvement có điều kiện.
-   Confidence Calibration.
-   Metacognitive Routing.

## 5.4 Tranh luận và đồng thuận

-   Multi-Agent Debate.
-   Socratic Debate.
-   Devil's Advocate.
-   Red Team / Blue Team.
-   Delphi Method.
-   Majority Voting.
-   Weighted Voting.
-   Argument Mapping.
-   Consensus Protocol.
-   Dissent Preservation.

## 5.5 Ensemble và tổng hợp

-   Mixture of Agents (MoA).
-   Multi-Layer MoA.
-   Rank Aggregation.
-   Reranking.
-   Pairwise Comparison.
-   Evidence-Weighted Synthesis.
-   Specialist Aggregation.
-   Diversity-Aware Ensemble.

# 6. Orchestration -- điều phối agent

Các topology có thể hỗ trợ:

-   Supervisor--Worker.
-   Hierarchical Agents.
-   Sequential Pipeline.
-   Parallel Pipeline.
-   Fan-out/Fan-in.
-   Group Chat.
-   Handoff.
-   Swarm.
-   Blackboard Architecture.
-   Star Topology.
-   Mesh Topology.
-   DAG Workflow.
-   Magentic-style orchestration.
-   Event-Driven Agents.
-   Dynamic Team Formation.
-   Market-Based Task Allocation (chỉ dùng khi có metric và cơ chế chống
    tự đề cử vô ích).

Khuyến nghị triển khai đầu tiên: Supervisor + DAG + Fan-out/Fan-in.
Group debate và mesh communication chỉ bật cho nhiệm vụ cần thiết, tránh
tạo vòng trao đổi không có điểm dừng.

# 7. Dynamic Agent Factory

Agent động được tạo từ template đã kiểm soát, không tự ý sinh code thực
thi hoặc tự cấp quyền.

Mỗi agent có:

-   `agent_id`
-   `role`
-   `goal`
-   `system_instructions`
-   `input_schema`
-   `output_schema`
-   `allowed_tools`
-   `model_profile`
-   `timeout`
-   `max_retries`
-   `max_steps`
-   `success_criteria`

Các chức năng:

1.  Agent Generation từ template.
2.  Agent Profiling.
3.  Dynamic Role Assignment.
4.  Skill Discovery.
5.  Skill Composition.
6.  Capability Matching.
7.  Delegation và Handoff.
8.  Lifecycle Management.
9.  Agent Retirement.
10. Permission Enforcement.

# 8. Knowledge Engine -- RAG và tri thức

Các kỹ thuật có thể tích hợp:

-   Naive RAG.
-   Hybrid RAG (keyword + vector).
-   GraphRAG.
-   Agentic RAG.
-   Self-RAG.
-   Corrective RAG.
-   Adaptive RAG.
-   HyDE.
-   RAG-Fusion.
-   Parent-Child Retrieval.
-   Multi-Vector Retrieval.
-   Contextual Compression.
-   Multi-Hop RAG.
-   Temporal RAG.
-   Hierarchical RAG.
-   RAPTOR-style tree retrieval.
-   Query Expansion.
-   Reranking.
-   Citation-Based Retrieval.

Knowledge Graph:

-   Entity Extraction.
-   Relation Extraction.
-   Entity Resolution.
-   Graph Traversal.
-   Community Detection.
-   Graph Summarization.
-   Knowledge Linking.
-   Temporal Knowledge Graph.
-   Conflict Detection.
-   Provenance Tracking.

Nguồn dữ liệu: tài liệu người dùng, PDF/DOCX/XLSX/PPTX, code repository,
tài liệu API, website, database và API được cấp quyền.

Mỗi fact cần lưu nguồn, thời điểm, phạm vi áp dụng và trạng thái xác
minh. Không trộn dữ liệu chưa xác minh vào kho tri thức đáng tin cậy.

# 9. Hybrid Memory

## 9.1 Các loại memory

  Loại         Nội dung                        Lưu trữ đề xuất
  ------------ ------------------------------- -------------------------------
  Working      Trạng thái task hiện tại        SQLite / LangGraph checkpoint
  Episodic     Kinh nghiệm từ task cũ          SQLite
  Semantic     Facts và kiến thức              Qdrant khi cần
  Procedural   Quy trình thực hiện             SQLite + Markdown
  Skill        Kỹ năng tái sử dụng             File + SQLite
  Preference   Sở thích/cấu hình đã xác nhận   SQLite
  Graph        Quan hệ giữa entities           Neo4j ở giai đoạn sau
  Temporal     Thông tin có mốc thời gian      SQLite/Graph

## 9.2 Quy trình ghi memory

``` text
Task Result
   -> Extract Lessons
   -> Validate Claims
   -> Deduplicate
   -> Attach Provenance
   -> Store
   -> Retrieve for Relevant Future Tasks
```

Ví dụ bản ghi:

``` json
{
  "task": "Tên nhiệm vụ",
  "strategy": "Chiến lược đã dùng",
  "successful_steps": [],
  "failed_steps": [],
  "verified_facts": [],
  "lessons": [],
  "reusable_skills": [],
  "sources": [],
  "confidence": 0.0,
  "created_at": "ISO-8601"
}
```

Không lưu toàn bộ hội thoại một cách vô điều kiện. Ưu tiên quyết định,
kết quả, nguồn, lỗi, bài học và skill có thể tái sử dụng. Memory có cơ
chế sửa/xóa và kiểm soát dữ liệu cá nhân.

# 10. Tool Intelligence

Hệ thống cần Tool Registry với schema và quyền rõ ràng.

Kỹ thuật:

-   Tool Routing.
-   Tool Selection.
-   Tool Chaining.
-   Parallel Tool Calling.
-   Tool Reflection.
-   Retry và Fallback.
-   MCP Client.
-   A2A khi cần kết nối agent bên ngoài.
-   Browser Automation.
-   Code Execution trong sandbox.
-   API Composition.
-   Database Query.
-   File Processing.

Quy tắc bảo vệ:

-   Chỉ cho phép tool nằm trong allowlist.
-   File chỉ được sửa trong workspace được chỉ định.
-   Không ghi đè file nguồn; tạo bản sao hoặc output mới.
-   Lệnh xóa, gửi dữ liệu ra ngoài, thay đổi hệ thống hoặc hành động khó
    đảo ngược cần phê duyệt.
-   Ghi audit log cho hành động của agent.
-   Không chạy code do model tạo trực tiếp trên máy chủ không sandbox.

# 11. Verification Engine

## 11.1 Fact verification

-   Chain-of-Verification (CoVe).
-   Claim Decomposition.
-   Claim Verification.
-   Source Cross-Checking.
-   Citation Validation.
-   Temporal Validation.
-   Contradiction Detection.
-   Evidence-Weighted Scoring.
-   Provenance Tracking.

## 11.2 Logic verification

-   Logical Consistency.
-   Assumption Checking.
-   Counterexample Generation.
-   Constraint Validation.
-   Boundary-Case Analysis.
-   Causal Consistency.

## 11.3 Software verification

-   Unit Testing.
-   Integration Testing.
-   End-to-End Testing.
-   Property-Based Testing.
-   Mutation Testing.
-   Regression Testing.
-   Static Analysis.
-   Type Checking.
-   Differential Testing.
-   Fuzz Testing.
-   Test-Driven Development.

## 11.4 Quy tắc đánh giá

Không dùng majority vote làm bằng chứng đúng. Ưu tiên theo thứ tự:

1.  Kết quả thực thi/test độc lập.
2.  Nguồn dữ liệu có thẩm quyền và có thể kiểm tra.
3.  Bằng chứng độc lập, có xuất xứ.
4.  Lập luận nhất quán với giả định được nêu.
5.  Đồng thuận của nhiều agent chỉ là tín hiệu phụ.

Nếu không thể kiểm chứng, kết quả phải nêu rõ giới hạn và mức bất định.

# 12. Meta-Cognition và Adaptive Controller

Controller quyết định có cần nhiều agent, debate, RAG hay tìm kiếm sâu
không.

Các tín hiệu:

-   Task type.
-   Estimated complexity.
-   Uncertainty.
-   Evidence coverage.
-   Agent disagreement.
-   Tool failure.
-   Time budget.
-   Request/token quota.
-   Expected value of another reasoning step.

Chiến lược:

  Chế độ       Nhánh   Debate Dùng khi
  ---------- ------- -------- --------------------
  Quick         1--2        0 Câu hỏi đơn giản
  Normal        3--5        1 Nhiệm vụ thường
  Deep          6--8        2 Phân tích phức tạp
  Ultimate     8--16     3--5 Nhiệm vụ rất khó

Đây là giới hạn thiết kế tham khảo, không phải cấu hình bắt buộc. Hệ
thống phải dừng sớm khi đã đạt tiêu chí chất lượng.

Disagreement Trigger:

1.  Phát hiện kết quả khác nhau.
2.  Phân loại bất đồng: dữ liệu, giả định, logic, thời điểm hay cách
    diễn giải.
3.  Yêu cầu bằng chứng hoặc nguồn.
4.  Tạo nhánh chuyên sâu đúng điểm bất đồng.
5.  Verifier kiểm tra.
6.  Judge tổng hợp hoặc trả về trạng thái chưa đủ căn cứ.

# 13. Reliability, Performance và Observability

Các kỹ thuật:

-   AsyncIO và bounded concurrency.
-   Priority Queue.
-   Dynamic Scheduler.
-   Retry với exponential backoff và jitter.
-   Circuit Breaker.
-   Checkpoint/Resume.
-   Rollback cho thao tác có thể đảo ngược.
-   Idempotency.
-   Deduplication.
-   Persistent State.
-   Event Log.
-   Message Bus/Pub-Sub.
-   OpenTelemetry.
-   Distributed Tracing.
-   Token/Latency/Cost Tracking.
-   Context Compression.
-   Semantic Cache.
-   Prompt Cache nếu provider hỗ trợ.
-   Request Batching nếu API hỗ trợ.
-   Rate Limiting.
-   Audit Log.

Không mặc định tăng số OAuth hoặc số agent sẽ tăng quota. Phải kiểm tra
chính sách, giới hạn request, token throughput, quota và điều khoản của
proxy/provider.

# 14. Continuous Improvement

-   DSPy-style optimization.
-   Prompt Evolution.
-   Skill Evolution.
-   Experience Replay.
-   Failure Analysis.
-   Strategy Selection.
-   A/B Testing.
-   Regression Evaluation.
-   Benchmark Tracking.
-   Meta-Learning ở cấp chiến lược.

Không tự động sửa prompt production sau một task. Mọi thay đổi cần chạy
benchmark, so sánh với baseline và có thể rollback.

# 15. Repository/framework tham khảo

Danh sách dùng để nghiên cứu ý tưởng và chọn module. Cần kiểm tra trạng
thái bảo trì, license, phiên bản, API và tương thích trước khi đưa vào
dự án.

  --------------------------------------------------------------------------------------------------------
  Dự án                   Ý tưởng cần tham khảo   URL
  ----------------------- ----------------------- --------------------------------------------------------
  Prismal                 Reasoning patterns,     https://github.com/prismal-ai/prismal
                          multi-agent             

  MALLM                   Multi-agent debate      https://github.com/Multi-Agent-LLMs/mallm

  LangGraph               Stateful graph          https://github.com/langchain-ai/langgraph
                          orchestration           

  Microsoft Agent         Workflow, group chat,   https://github.com/microsoft/agent-framework
  Framework               handoff                 

  DSPy                    Prompt/module           https://github.com/stanfordnlp/dspy
                          optimization            

  MetaGPT                 Role-based software     https://github.com/FoundationAgents/MetaGPT
                          agents                  

  CrewAI                  Role-based agent teams  https://github.com/crewAIInc/crewAI

  Agno                    Agent teams, tools,     https://github.com/agno-agi/agno
                          memory                  

  CAMEL                   Agent societies,        https://github.com/camel-ai/camel
                          role-play               

  Google ADK              Agent workflows         https://github.com/google/adk-python

  Letta                   Persistent memory       https://github.com/letta-ai/letta

  Mem0                    Memory                  https://github.com/mem0ai/mem0
                          extraction/retrieval    

  LlamaIndex              RAG and data agents     https://github.com/run-llama/llama_index

  RAGFlow                 Document RAG            https://github.com/infiniflow/ragflow

  Microsoft GraphRAG      Graph-based retrieval   https://github.com/microsoft/graphrag

  smolagents              Code-based agents       https://github.com/huggingface/smolagents

  Browser Use             Browser automation      https://github.com/browser-use/browser-use

  Firecrawl               Web extraction          https://github.com/firecrawl/firecrawl

  SWE-agent               Software engineering    https://github.com/SWE-agent/SWE-agent
                          agent                   

  AG2                     Agent conversation      https://github.com/ag2ai/ag2
                          framework               

  Qdrant                  Vector database         https://github.com/qdrant/qdrant

  Neo4j                   Graph database          https://github.com/neo4j/neo4j

  Langfuse                LLM observability       https://github.com/langfuse/langfuse

  DeepEval                LLM evaluation          https://github.com/confident-ai/deepeval

  Ragas                   RAG evaluation          https://github.com/explodinggradients/ragas

  OpenTelemetry           Tracing/metrics         https://github.com/open-telemetry/opentelemetry-python
  --------------------------------------------------------------------------------------------------------

Không cài tất cả các dự án trên. Chúng là nguồn tham khảo; stack triển
khai cần gọn và có một framework điều phối chính.

# 16. Stack triển khai được chốt

  Thành phần            Lựa chọn            Giai đoạn
  --------------------- ------------------- -------------------
  OS                    Windows 11          Ngay
  Interface             Antigravity CLI     Ngay
  Core                  Python              Ngay
  Orchestration         LangGraph           Ngay
  Concurrency           AsyncIO             Ngay
  Model gateway         EasyCLIProxyAPI     Ngay
  Model                 Gemini Flash Lite   Ngay
  State/checkpoint      SQLite              Ngay
  Memory vector         Qdrant              Sau MVP
  Knowledge graph       Neo4j               Giai đoạn mở rộng
  Observability         Langfuse            Sau MVP
  Tracing               OpenTelemetry       Sau MVP
  Evaluation            DeepEval/Ragas      Sau MVP
  Prompt optimization   DSPy                Sau baseline
  Interface bổ sung     Web Dashboard       Sau CLI MVP

**Tương thích EasyCLIProxyAPI:** chưa được xác minh trực tiếp trên máy
người dùng. Trước khi viết adapter cần lấy Base URL, loại API endpoint,
model ID chính xác, phương thức xác thực, response format và khả năng
concurrent request. Không đưa API key/OAuth token vào file bàn giao hoặc
log.

# 17. Cấu hình vận hành ban đầu

  Thông số                   Giá trị khởi đầu
  ----------------------- -------------------
  Core agents                               5
  Concurrent requests                       5
  Max active agents                        12
  Explorer branches                         8
  Debate rounds                             2
  Maximum debate rounds                     5
  Retry                                     3
  Request timeout                    120 giây
  Context sharing                    Chọn lọc
  Memory                         SQLite trước
  Logging                                 Bật
  Checkpoint                              Bật
  Tool permissions                  Allowlist
  File workspace            Chỉ thư mục dự án

Các giá trị này là cấu hình khởi đầu để benchmark, không phải giới hạn
do Gemini hoặc EasyCLIProxyAPI công bố. Nếu proxy có quota thấp hơn,
scheduler phải tự giảm concurrency.

# 18. Cấu trúc thư mục dự án

``` text
COGNITIVE-MESH/
├── antigravity/
│   ├── AGENTS.md
│   └── agents/
├── core/
│   ├── orchestrator.py
│   ├── meta_brain.py
│   ├── planner.py
│   ├── agent_factory.py
│   ├── scheduler.py
│   └── state_manager.py
├── agents/
│   ├── planner.py
│   ├── explorer.py
│   ├── researcher.py
│   ├── critic.py
│   ├── verifier.py
│   └── judge.py
├── reasoning/
│   ├── self_consistency.py
│   ├── tot.py
│   ├── got.py
│   ├── lats.py
│   ├── debate.py
│   ├── moa.py
│   ├── reflection.py
│   └── backtracking.py
├── knowledge/
│   ├── rag.py
│   ├── graph_rag.py
│   ├── retrieval.py
│   ├── reranker.py
│   └── ingestion.py
├── memory/
│   ├── working_memory.py
│   ├── episodic_memory.py
│   ├── semantic_memory.py
│   ├── procedural_memory.py
│   ├── skill_memory.py
│   └── consolidation.py
├── tools/
│   ├── registry.py
│   ├── browser.py
│   ├── code_executor.py
│   ├── file_manager.py
│   └── mcp_client.py
├── verification/
│   ├── fact_checker.py
│   ├── logic_checker.py
│   ├── test_runner.py
│   ├── evidence.py
│   └── evaluator.py
├── providers/
│   ├── easyclip_proxy.py
│   ├── gemini_adapter.py
│   └── model_router.py
├── optimization/
│   ├── prompt_optimizer.py
│   ├── strategy_selector.py
│   └── benchmark.py
├── observability/
│   ├── tracing.py
│   ├── metrics.py
│   └── logging.py
├── security/
│   ├── permissions.py
│   ├── sandbox.py
│   └── approval.py
├── config/
│   ├── models.yaml
│   ├── agents.yaml
│   ├── reasoning.yaml
│   └── security.yaml
├── tests/
├── reports/
├── output/
├── database/
├── .env.example
├── requirements.txt
└── main.py
```

# 19. Quy trình xử lý một nhiệm vụ

``` text
1. Receive Request
2. Parse Intent and Constraints
3. Retrieve Relevant Memory
4. Estimate Complexity and Uncertainty
5. Select Reasoning Strategy
6. Build Plan / DAG
7. Create or Assign Agents
8. Run Independent Exploration
9. Research Missing Information
10. Compare and Debate
11. Search/Backtrack if Necessary
12. Execute Tools in Controlled Environment
13. Verify Claims and Outputs
14. Judge and Synthesize
15. Store Verified Lessons
16. Return Result with Limitations and Sources
```

Điều kiện dừng:

-   Đạt tiêu chí chất lượng.
-   Có đủ bằng chứng.
-   Không còn bất đồng quan trọng chưa xử lý.
-   Đã đạt giới hạn thời gian/request.
-   Không thể xác minh thêm: trả lời kèm giới hạn thay vì giả vờ chắc
    chắn.

# 20. Lộ trình triển khai

## Phase 1 -- Foundation / MVP

-   Kiểm tra EasyCLIProxyAPI.
-   Xác minh model ID và endpoint.
-   Viết provider adapter.
-   Gửi request đơn và request song song.
-   Xây Model Router.
-   Xây 5 agent lõi.
-   Async scheduler, timeout, retry, logging.
-   Test output schema và lỗi proxy.

**Tiêu chí hoàn thành:** 5 agent có thể chạy qua proxy, nhận kết quả có
cấu trúc, xử lý lỗi và không làm lộ credential.

## Phase 2 -- Reasoning

-   Self-Consistency.
-   ToT giới hạn nhánh.
-   Debate.
-   MoA.
-   Reflection.
-   Judge.
-   Early stopping.

**Tiêu chí hoàn thành:** benchmark cho thấy chất lượng tăng so với một
lần gọi model đơn lẻ trên cùng tập nhiệm vụ.

## Phase 3 -- Memory và Knowledge

-   SQLite checkpoint.
-   Episodic/procedural memory.
-   Qdrant nếu semantic retrieval thực sự cần.
-   RAG và reranking.
-   Citation/provenance.

## Phase 4 -- Adaptive Intelligence

-   Complexity router.
-   Dynamic Agent Factory.
-   Dynamic concurrency.
-   Disagreement trigger.
-   LATS/backtracking.
-   Strategy selector.

## Phase 5 -- Verification và Tools

-   Tool registry.
-   MCP.
-   Sandbox.
-   Fact/logic verification.
-   Automated tests.
-   Permission manager và approval.

## Phase 6 -- Optimization và Dashboard

-   Langfuse/OpenTelemetry.
-   DeepEval/Ragas.
-   DSPy sau khi có baseline.
-   Benchmark regression.
-   Web dashboard.
-   Export/import cấu hình và báo cáo.

# 21. Benchmark bắt buộc

Không đánh giá hệ thống bằng cảm giác "câu trả lời có vẻ thông minh
hơn".

Tạo tập benchmark đại diện cho:

-   Câu hỏi kiến thức.
-   Nghiên cứu có nguồn.
-   Lập kế hoạch nhiều bước.
-   Phân tích code.
-   Debugging.
-   So sánh nhiều phương án.
-   Nhiệm vụ có dữ liệu mâu thuẫn.
-   Nhiệm vụ cần công cụ.
-   Nhiệm vụ thiếu thông tin.

So sánh ít nhất bốn cấu hình:

1.  Một lần gọi Gemini.
2.  5 agent độc lập + Judge.
3.  5 agent + Debate + Verifier.
4.  Adaptive Cognitive Mesh.

Metric:

-   Task success rate.
-   Factual accuracy.
-   Citation correctness.
-   Test pass rate.
-   Completeness.
-   Human preference.
-   Latency p50/p95.
-   Request count.
-   Input/output tokens.
-   Retry/failure rate.
-   Chi phí hoặc quota sử dụng nếu có.

Chỉ tăng độ phức tạp khi cấu hình mới cải thiện chất lượng đủ rõ so với
baseline.

# 22. Rủi ro và biện pháp

  Rủi ro                              Biện pháp
  ----------------------------------- -------------------------------------------------
  Các agent cùng sai                  Đa dạng prompt/chiến lược, verifier độc lập
  Debate kéo dài                      Giới hạn vòng, early stopping
  Context phình to                    Context routing, summary, retrieval
  Proxy rate limit                    Bounded concurrency, backoff
  OAuth hết hạn                       Credential manager, kiểm tra trạng thái
  Model ID không hợp lệ               Startup health check
  JSON sai schema                     Structured output validation, retry có giới hạn
  Memory chứa thông tin sai           Provenance, validation, correction
  Tool gây tác động ngoài ý muốn      Allowlist, sandbox, approval
  Framework thay đổi API              Adapter và pin dependency
  Prompt update làm giảm chất lượng   Regression benchmark, rollback

# 23. Checklist trước khi bắt đầu code

Cần xác minh trên máy thật:

-   [ ] EasyCLIProxyAPI đang chạy ở Base URL nào?
-   [ ] API tương thích OpenAI hay Gemini native?
-   [ ] Endpoint chat/completion chính xác?
-   [ ] Model ID chính xác của Gemini Flash Lite?
-   [ ] API key hay cơ chế auth nào được yêu cầu?
-   [ ] Một request đơn có hoạt động?
-   [ ] Nhiều request song song có hoạt động?
-   [ ] Có rate limit/concurrency limit nào?
-   [ ] Response có usage/token metadata không?
-   [ ] Structured JSON output có hỗ trợ không?
-   [ ] Antigravity CLI có thể gọi Python Engine qua cách tích hợp nào?
-   [ ] Workspace và quyền file đã được giới hạn chưa?

Không giả định tên model "Gemini 3.5 Flash Lite" là model ID API hợp lệ.
Phải lấy đúng model ID đang hiển thị trong proxy và kiểm tra bằng
request thực tế. Tương tự, không giả định Antigravity CLI hỗ trợ mọi cơ
chế custom model hoặc custom sub-agent.

# 24. Việc cần làm đầu tiên

**Bắt đầu bằng Phase 1, không triển khai toàn bộ hệ thống cùng lúc.**

Thứ tự:

1.  Kiểm tra EasyCLIProxyAPI và model ID.
2.  Viết một script Python gọi model.
3.  Test 5 request đồng thời.
4.  Viết provider adapter có timeout/retry.
5.  Tạo 5 agent với output schema.
6.  Xây supervisor và scheduler.
7.  Chạy benchmark baseline.
8.  Sau khi ổn định mới tích hợp ToT, Debate, MoA và Verifier.

Thông tin cần có để cấu hình adapter chính xác:

-   Base URL của EasyCLIProxyAPI (có thể che domain riêng nếu cần).
-   Loại endpoint hoặc ảnh trang cấu hình API.
-   Model ID chính xác đang dùng.
-   Cơ chế xác thực; tuyệt đối không gửi API key, OAuth token hay
    cookie.

------------------------------------------------------------------------

# 25. Kết luận

Cognitive Mesh Ultimate là một kiến trúc multi-agent tổng quát, trong đó
Gemini Flash Lite là năng lực model mặc định, còn phần nâng cao nằm ở
orchestration, reasoning, knowledge, memory, tool use và verification.

**Cấu hình cuối cùng:**

-   5 agent lõi + agent động.
-   Adaptive Maximum reasoning.
-   Python + LangGraph + AsyncIO.
-   Antigravity CLI làm giao diện ban đầu.
-   EasyCLIProxyAPI làm model gateway.
-   Gemini Flash Lite làm model mặc định.
-   Hybrid Memory triển khai theo giai đoạn.
-   Debate, ToT, MoA, Reflection, LATS và Backtracking.
-   Independent Verification.
-   Benchmark trước khi mở rộng.

Mục tiêu không phải tạo nhiều agent nhất có thể. Mục tiêu là tạo một hệ
thống biết phân công đúng, suy nghĩ đa dạng, kiểm tra được kết quả, học
từ kinh nghiệm và dừng đúng lúc.
