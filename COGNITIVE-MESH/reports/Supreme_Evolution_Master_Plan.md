# 🧠 BẢN KẾ HOẠCH TỔNG THỂ: SIÊU ĐỘI NGŨ AGENT TIẾN HÓA HỆ THỐNG (SUPREME EVOLUTION SWARM)

> **Mục tiêu chiến lược:** Xây dựng một hệ sinh thái AI tự trị tối thượng, nơi 58+ Agent chuyên gia phối hợp đa tầng, tự động phát hiện nút thắt cổ chai, tự sinh ra các Agent chuyên biệt mới khi phát sinh bài toán chưa có tiền lệ, và tự tiến hóa mã nguồn vĩnh viễn với độ an toàn tuyệt đối.  
> **Nguyên tắc cốt lõi:** *Quality First over Speed* — Đặt chất lượng suy luận, độ sâu kiến trúc và tính đúng đắn lên hàng đầu, không đặt nặng tốc độ.

---

## 🏛️ I. Cơ Cấu Tổ Chức: Siêu Đội Ngũ Agent Tiến Hóa (The Evolution Swarm)

Hệ thống phân chia 58 Agent hiện tại thành **6 Tiểu Ban Chuyên Môn (Specialized Sub-Swarms)** hoạt động theo mô hình Bàn tròn Đa Tầng:

### 1. Ban Tổng Chỉ Huy & Kiến Trúc (Command & Architecture Swarm)
- **`chief_coordinator` (Tổng Tư Lệnh):** Chịu trách nhiệm hoạch định mục tiêu vĩ mô, phê duyệt các đề xuất tiến hóa lớn và phân công nhiệm vụ cho các tiểu ban.
- **`systems_architect` & `cloud_architect`:** Đánh giá tính toàn vẹn của kiến trúc phân tán, đảm bảo hệ thống không bị phá vỡ cấu trúc clean architecture.

### 2. Ban Kiểm Định & Phản Biện (Audit & Red Team Swarm)
- **`code_auditor_agent`:** Quét tĩnh mã nguồn, phát hiện code smells, anti-patterns, lỗ hổng bảo mật và nợ kỹ thuật (*technical debt*).
- **`critic` & `ethics_ai_auditor`:** Đóng vai trò phản biện đối kháng (*Devil's Advocate*), chất vấn các quyết định nâng cấp code.

### 3. Ban Nghiên Cứu & Tri Thức (Research & Knowledge Swarm)
- **`researcher` & `search_engine_specialist`:** Truy vấn các mẫu thiết kế tối ưu trên GitHub, tài liệu kỹ thuật và tri thức RAG để làm nền tảng cho việc nâng cấp.

### 4. Ban Tái Cấu Trúc & Lập Trình (Refactoring & Development Swarm)
- **`refactoring_agent` & `developer`:** Thực hiện phẫu thuật mã nguồn (*Diff-Based Patching*), tối ưu hóa độ phức tạp thuật toán (Big-O).
- **`test_synthesizer_agent` & `qa_automation_engineer`:** Tự động viết toàn bộ unit test (`pytest`) phủ kín 100% cho các tính năng vừa tiến hóa.

### 5. Ban An Toàn & Phục Hồi (Safety & Rollback Swarm)
- **`rollback_sentinel_agent` & `verifier`:** Giám sát thời gian thực kết quả chạy test. Nếu có bất kỳ lỗi hồi quy (*regression*) nào, tự động quay lui (*Rollback*) trong vòng chưa đến 1 giây.

### 6. Ban Tự Sinh Agent (Dynamic Agent Spawning Sub-Swarm)
- **`core_updater` & `evolution_dialogue_agent`:** Phối hợp cùng bàn tròn để quyết định xem khi nào cần **tự sinh ra một Agent chuyên gia hoàn toàn mới** (`agents.yaml` + factory registry) để giải quyết một lĩnh vực chưa từng có trong danh mục.

---

## 🧬 II. Phương Án & Cơ Chế Tự Tiến Hóa (Evolution Methodology)

### 1. Vòng Lặp Tiến Hóa Khép Kín 6 Pha (The 6-Phase Evolutionary Lifecycle)
Thay vì các bản vá ngẫu nhiên, quá trình tiến hóa tuân thủ chu trình khép kín:
1. **Pha 1: Autonomous Telemetry & Profiling (Quan sát & Đo lường):** Thu thập dữ liệu thực tế từ log (`cognitive_mesh.log`), trace spans (`traces.jsonl`) để phát hiện điểm nghẽn hiệu năng.
2. **Pha 2: Swarm Roundtable & Debate (Họp Bàn Tròn Đa Agent):** `chief_coordinator` triệu tập các Agent liên quan mở phiên thảo luận, tranh luận về giải pháp tối ưu.
3. **Pha 3: Autonomous Agent Spawning (Tự Sinh Agent - Nếu cần):** Nếu bài toán tiến hóa đòi hỏi một chuyên môn mới chưa có trong 58 Agent (ví dụ: *WebAssembly Optimizer*), hệ thống tự động thiết kế và sinh ra agent mới.
4. **Pha 4: Surgical Mutation & Patching (Đột Biến & Vá Lỗi Tinh Vi):** Áp dụng cơ chế *Diff-Based Patching* và sinh test tự động tương ứng.
5. **Pha 5: Sandbox TDD Validation (Kiểm Chứng TDD Khắt Khe):** Chạy toàn bộ test suite. Nếu thành công ➔ Chuyển Pha 6. Nếu thất bại ➔ *Rollback* tức thì.
6. **Pha 6: Permanent Consolidation (Củng Cố Vĩnh Viễn):** Ghi nhận thành tựu vào `EVOLUTION_LEDGER.md`, cập nhật `PROGRESS.md` và lưu vào bộ nhớ dài hạn.

---

## 🤖 III. Giao Thức Tự Sinh Agent (Autonomous Agent Spawning Protocol)

Khi một chu kỳ tiến hóa gặp một miền kiến thức hoặc tác vụ vượt quá năng lực của 58 Agent hiện tại, **Quy trình Tự Sinh Agent** được kích hoạt:
1. **Phát hiện thiếu hụt (Capability Gap Detection):** `MetaBrain` hoặc `chief_coordinator` xác định task không khớp với năng lực của bất kỳ agent nào.
2. **Thiết kế Chân dung Agent (Persona Generation):** `evolution_dialogue_agent` thiết kế ID, Name, Role, System Prompt chuyên sâu và danh sách công cụ được phép sử dụng.
3. **Đăng ký Động (Dynamic Factory Registration):** Tự động ghi nhận vào `config/agents.yaml` và nạp vào bộ nhớ của `AgentFactory` ngay lập tức mà không cần khởi động lại hệ thống.
4. **Kích hoạt & Bàn giao (Activation & Handoffs):** Agent mới lập tức nhận việc thông qua cơ chế *Agent Handoffs*.

---

## 📅 IV. Lộ Trình Triển Khai (Execution Roadmap)

- **Giai đoạn 1:** Hoàn thiện hạ tầng Bàn tròn Đa Agent (`swarm_evolution_roundtable.py`).
- **Giai đoạn 2:** Tích hợp giao thức tự sinh Agent vào `core/agent_factory.py`.
- **Giai đoạn 3:** Chạy vòng lặp tiến hóa toàn diện 24/7 dưới sự giám sát của `rollback_sentinel_agent`.
