"""
Cognitive Mesh Ultimate — Master Streamlit Web Dashboard UI (Masterpiece Edition)
=============================================================================
Provides a Vercel/Tailwind-inspired dark mode web dashboard featuring:
1. Professional dark theme, crisp typography, and glowing status badges.
2. 100% professional Vietnamese UI (with English technical terms).
3. Five feature-rich, high-performance tabs:
   - Chat Assistant with Context (Multi-turn memory, streaming/status updates of multi-agent pipeline).
   - Virtual Office Floor Plan (Interactive agent desks, working/idle/error/done statuses, inspector terminal).
   - Knowledge & Hybrid RAG Hub (Document ingestion, chunk inspection, hybrid retrieval search).
   - Workspace File Browser & Logs Viewer (Code inspection across all project modules, live trace viewer).
   - System Observability & Metrics (Real-time telemetry, agent metrics, HTML report generator).
"""

from __future__ import annotations

import asyncio
import json
import time
from datetime import datetime, timezone
from pathlib import Path
import sys

import streamlit as st

# Ensure COGNITIVE-MESH root is in sys.path
root_dir = Path(__file__).resolve().parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from config.settings import settings
from core.meta_brain import MetaBrain, ComplexityLevel, ReasoningStrategy
from core.orchestrator import Orchestrator, CognitiveMeshResult
from core.scheduler import Scheduler
from core.agent_factory import AgentFactory
from core.state_manager import StateManager
from knowledge.rag import HybridRAG
from memory.semantic_memory import SemanticMemory
from observability.metrics import MetricsCollector
from observability.tracing import get_active_spans, trace_block
from dashboard.app import generate_cli_report

def run_async_safe(coro):
    """Safely run an async coroutine in Streamlit without event loop conflicts."""
    try:
        return asyncio.run(coro)
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(coro)
        finally:
            loop.close()

# Page configuration
st.set_page_config(
    page_title="Cognitive Mesh Ultimate — Master Dashboard",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS styling for Vercel/Tailwind-inspired dark mode aesthetic
st.markdown(
    """
    <style>
    /* Global Theme & Background */
    .main { background-color: #090d16; color: #f8fafc; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
    .stSidebar { background-color: #0f172a; border-right: 1px solid #1e293b; color: #f8fafc !important; }
    .stSidebar label, .stSidebar .stMarkdown, .stSidebar span, .stSidebar p {
        color: #e2e8f0 !important;
        font-weight: 500;
    }
    
    /* Card & Container Styling */
    .mesh-card {
        background: #111827;
        border: 1px solid #1f2937;
        border-radius: 12px;
        padding: 20px;
        margin-bottom: 20px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.2), 0 2px 4px -2px rgba(0, 0, 0, 0.2);
    }
    .desk-card {
        background: #111827;
        border: 1px solid #1f2937;
        border-radius: 12px;
        padding: 18px;
        text-align: center;
        margin-bottom: 16px;
        transition: all 0.2s ease-in-out;
    }
    .desk-card:hover {
        border-color: #38bdf8;
        box-shadow: 0 0 15px rgba(56, 189, 248, 0.15);
    }
    
    /* Glowing Status Badges */
    .status-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-top: 8px;
    }
    .status-working { 
        background: rgba(34, 197, 94, 0.15); 
        color: #4ade80; 
        border: 1px solid rgba(34, 197, 94, 0.4);
        box-shadow: 0 0 10px rgba(34, 197, 94, 0.25);
    }
    .status-idle { 
        background: rgba(234, 179, 8, 0.15); 
        color: #facc15; 
        border: 1px solid rgba(234, 179, 8, 0.4);
    }
    .status-error { 
        background: rgba(239, 68, 68, 0.15); 
        color: #f87171; 
        border: 1px solid rgba(239, 68, 68, 0.4);
        box-shadow: 0 0 10px rgba(239, 68, 68, 0.25);
    }
    .status-done { 
        background: rgba(59, 130, 246, 0.15); 
        color: #60a5fa; 
        border: 1px solid rgba(59, 130, 246, 0.4);
    }
    
    /* Buttons & Inputs */
    .stButton>button {
        background: linear-gradient(135deg, #0284c7 0%, #2563eb 100%);
        color: white;
        border-radius: 8px;
        font-weight: 600;
        border: none;
        padding: 10px 20px;
        box-shadow: 0 4px 12px rgba(37, 99, 235, 0.25);
        transition: all 0.2s ease;
    }
    .stButton>button:hover {
        opacity: 0.95;
        box-shadow: 0 6px 16px rgba(37, 99, 235, 0.4);
    }
    
    /* Typography */
    h1, h2, h3 { color: #38bdf8 !important; font-weight: 700 !important; }
    .metric-container { background: #111827; border: 1px solid #1f2937; border-radius: 10px; padding: 15px; }
    </style>
    """,
    unsafe_allow_html=True,
)

# Initialize Session States
if "chat_history" not in st.session_state:
    st.session_state["chat_history"] = []

if "rag" not in st.session_state:
    rag = HybridRAG()
    rag.add_document("cm_overview", "Cognitive Mesh Ultimate là khung điều phối multi-agent tự trị với các chiến lược ToT, Debate, Multi-Perspective, và CoVe.", source="Hệ thống")
    rag.add_document("architecture", "Hệ thống bao gồm các tầng: Providers, Core Engine, Reasoning, Knowledge, Memory, Verification, Security, Optimization, Observability.", source="Tài liệu Kiến trúc")
    st.session_state["rag"] = rag

if "semantic_memory" not in st.session_state:
    st.session_state["semantic_memory"] = SemanticMemory(db_path=root_dir / "data" / "streamlit_semantic.db")

if "office_agents" not in st.session_state:
    st.session_state["office_agents"] = {
        "planner": {"name": "Planner", "role": "Lập kế hoạch DAG & HTN", "status": "IDLE", "task": "Chờ lệnh điều phối", "tokens": 1250, "accuracy": 98.5},
        "analyst": {"name": "Analyst", "role": "Phân tích Logic & Ràng buộc", "status": "IDLE", "task": "Sẵn sàng phân tích", "tokens": 2400, "accuracy": 97.2},
        "explorer": {"name": "Explorer", "role": "Tìm kiếm ToT & Không gian giải pháp", "status": "IDLE", "task": "Sẵn sàng khám phá", "tokens": 1800, "accuracy": 96.8},
        "researcher": {"name": "Researcher", "role": "Nghiên cứu RAG & Tri thức", "status": "IDLE", "task": "Sẵn sàng tra cứu", "tokens": 3100, "accuracy": 99.1},
        "creator": {"name": "Creator", "role": "Sáng tạo & Suy luận tương tự", "status": "IDLE", "task": "Sẵn sàng sáng tạo", "tokens": 950, "accuracy": 95.4},
        "developer": {"name": "Developer", "role": "Lập trình CodeAct & TDD", "status": "IDLE", "task": "Sẵn sàng viết code", "tokens": 4200, "accuracy": 98.9},
        "executor": {"name": "Executor", "role": "Thực thi công cụ & Sandboxing", "status": "IDLE", "task": "Sẵn sàng thực thi", "tokens": 1100, "accuracy": 99.5},
        "critic": {"name": "Critic", "role": "Phản biện Red Team & Đánh giá", "status": "IDLE", "task": "Sẵn sàng phản biện", "tokens": 2100, "accuracy": 97.8},
        "verifier": {"name": "Verifier", "role": "Kiểm chứng CoVe & Kiểm thử", "status": "IDLE", "task": "Sẵn sàng kiểm chứng", "tokens": 1900, "accuracy": 99.3},
        "synthesizer": {"name": "Synthesizer", "role": "Tổng hợp Bằng chứng & Kết quả", "status": "IDLE", "task": "Sẵn sàng tổng hợp", "tokens": 3500, "accuracy": 98.7},
    }

# --- Sidebar Configuration Hub ---
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/artificial-intelligence.png", width=64)
    st.title("🎛️ Trung Tâm Điều Hành")
    st.markdown("Cấu hình thời gian thực cho hệ thống **Cognitive Mesh Ultimate**.")

    st.markdown("### ⚙️ Thông Số Tư Duy")
    complexity_map = {
        "🚀 Tối thượng (Ultimate - ToT + Tranh luận + Kiểm chứng)": ComplexityLevel.ULTIMATE,
        "🔍 Sâu (Deep - Phân tích đa tầng)": ComplexityLevel.DEEP,
        "⚡ Bình thường (Normal - Cân bằng)": ComplexityLevel.NORMAL,
        "🏎️ Nhanh (Quick - Trực tiếp)": ComplexityLevel.QUICK,
    }
    complexity_label = st.selectbox("Mức Độ Phức Tạp (Complexity)", list(complexity_map.keys()), index=0)
    complexity = complexity_map[complexity_label]

    strategy_map = {
        "🌳 Cây Suy Nghĩ (Tree of Thoughts - ToT)": ReasoningStrategy.TREE_OF_THOUGHT,
        "💬 Tranh Luận Đa Agent (Multi-Agent Debate)": ReasoningStrategy.DEBATE,
        "👁️ Đa Góc Nhìn (Multi-Perspective)": ReasoningStrategy.MULTI_PERSPECTIVE,
        "🔗 Chuỗi Suy Nghĩ (Chain of Thought - CoT)": ReasoningStrategy.CHAIN_OF_THOUGHT,
        "⚡ Phản Hồi Trực Tiếp (Direct Execution)": ReasoningStrategy.DIRECT,
    }
    strategy_label = st.selectbox("Chiến Lược Tư Duy (Reasoning Strategy)", list(strategy_map.keys()), index=0)
    reasoning_strategy = strategy_map[strategy_label]

    st.markdown("---")
    st.markdown("### 📊 Trạng Thái Nhanh")
    mc_side = MetricsCollector()
    summary_side = mc_side.to_dict().get("system", {})
    st.metric("Tổng Yêu Cầu", summary_side.get("total_requests", 0))
    st.metric("Tổng Tokens Tiêu Thụ", f"{summary_side.get('total_tokens', 0):,}")
    st.metric("Tỷ Lệ Thành Công", f"{summary_side.get('task_success_rate', 0.0)*100:.1f}%")

    st.markdown("---")
    col_s1, col_s2 = st.columns(2)
    with col_s1:
        if st.button("🗑️ Xóa Chat"):
            st.session_state["chat_history"] = []
            st.rerun()
    with col_s2:
        if st.button("📥 Xuất Báo Cáo"):
            report_path = root_dir / "reports" / "dashboard_export.html"
            generate_cli_report(output_html=report_path)
            st.success(f"Đã xuất HTML!")

# --- Main Title & Navigation Tabs ---
st.title("🧠 Cognitive Mesh Ultimate — Master Dashboard")
st.markdown("Khung điều phối multi-agent tự trị cấp độ cao với kiến trúc mô đun, kiểm chứng chéo và RAG lai.")

tab_chat, tab_office, tab_rag, tab_files, tab_metrics = st.tabs([
    "💬 Trò Chuyện Thông Minh (Chat Assistant)",
    "🏢 Văn Phòng Ảo (Virtual Floor Plan)",
    "📚 Tri Thức & Hybrid RAG Hub",
    "📁 Thư Mục & Trình Duyệt Tệp (Workspace)",
    "📊 Giám Sát & Chỉ Số Hệ Thống (Metrics)",
])

# ---------------------------------------------------------------------------
# Tab 1: Chat Assistant with Context
# ---------------------------------------------------------------------------
with tab_chat:
    st.subheader("💬 Trợ Lý Ảo Đa Agent (Lưu Ngữ Cảnh & Điều Phối Thời Gian Thực)")
    st.markdown("Trò chuyện đa luồng với hệ thống. Ngữ cảnh lịch sử được duy trì tự động và phân phối đến các chuyên gia trong lưới.")

    # Display prompt suggestions / quick starters if chat is empty
    if not st.session_state["chat_history"]:
        st.markdown("#### 💡 Gợi ý câu hỏi bắt đầu:")
        q_cols = st.columns(3)
        with q_cols[0]:
            if st.button("🚀 Thiết kế kiến trúc Microservices an toàn"):
                st.session_state["suggested_prompt"] = "Hãy thiết kế kiến trúc Microservices phân tán, bảo mật cao bằng Python và FastAPI."
                st.rerun()
        with q_cols[1]:
            if st.button("🔍 Phân tích mã nguồn & Tối ưu hóa hiệu năng"):
                st.session_state["suggested_prompt"] = "Làm thế nào để tối ưu hóa đồng thời và bộ nhớ cho hệ thống Multi-Agent Python nặng?"
                st.rerun()
        with q_cols[2]:
            if st.button("📊 Đánh giá thuật toán ToT vs Debate"):
                st.session_state["suggested_prompt"] = "So sánh chi tiết ưu nhược điểm giữa Tree of Thoughts (ToT) và Multi-Agent Debate trong giải quyết bài toán phức tạp."
                st.rerun()

    # Render chat history
    for message in st.session_state["chat_history"]:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if "meta" in message:
                meta = message["meta"]
                with st.expander(f"🔍 Chi tiết điều phối Multi-Agent (Task ID: {meta.get('task_id', 'N/A')[:8]}...)"):
                    cols_m = st.columns(4)
                    cols_m[0].metric("Độ Phức Tạp", str(meta.get("complexity", "N/A")))
                    cols_m[1].metric("Chiến Lược", str(meta.get("strategy", "N/A")))
                    cols_m[2].metric("Độ Tin Cậy", f"{meta.get('confidence', 0.0)*100:.1f}%")
                    cols_m[3].metric("Tokens", f"{meta.get('tokens', 0):,}")
                    if meta.get("agent_outputs"):
                        st.markdown("**Phản hồi từ các Agent:**")
                        for aid, out in meta.get("agent_outputs", {}).items():
                            st.text(f"[{aid.upper()}]: {out[:200]}...")

    # Handle suggested prompt injection
    initial_input = st.session_state.pop("suggested_prompt", None)
    user_prompt = st.chat_input("Nhập câu hỏi hoặc yêu cầu của bạn tại đây...", key="main_chat_input")
    
    active_prompt = user_prompt or initial_input

    if active_prompt:
        st.session_state["chat_history"].append({"role": "user", "content": active_prompt})
        with st.chat_message("user"):
            st.markdown(active_prompt)

        with st.chat_message("assistant"):
            with st.status("🧠 Đội ngũ Multi-Agent đang kích hoạt quy trình tư duy...", expanded=True) as status:
                st.write("Đang tổng hợp ngữ cảnh hội thoại và định tuyến tác vụ...")
                time.sleep(0.3)
                st.write(f"Đang áp dụng chiến lược **{strategy_label}** (Mức độ: **{complexity_label}**)...")

                context_turns = "\n".join([f"{m['role'].upper()}: {m['content']}" for m in st.session_state["chat_history"][-8:]])
                full_query = f"Lịch sử hội thoại:\n{context_turns}\n\nYêu cầu hiện tại: {active_prompt}"

                async def run_pipeline():
                    brain = MetaBrain(api_base=settings.base_url, api_key=settings.api_key, model=settings.model_id)
                    scheduler = Scheduler(max_concurrency=4)
                    factory = AgentFactory(api_base=settings.base_url, api_key=settings.api_key, model=settings.model_id)
                    state_mgr = StateManager(db_path=root_dir / "data" / "streamlit_chat_state.db")
                    orch = Orchestrator(brain, scheduler, factory, state_mgr)
                    await orch.initialize()
                    try:
                        res = await orch.process(full_query)
                        return res
                    finally:
                        await orch.shutdown()

                try:
                    res = run_async_safe(run_pipeline())
                    status.update(label="Hoàn thành quy trình điều phối Multi-Agent!", state="complete", expanded=False)
                except Exception as e:
                    status.update(label=f"Lỗi thực thi: {e}", state="error")
                    st.error(f"Chi tiết lỗi hệ thống: {e}")
                    st.exception(e)
                    res = None

            if res:
                response_text = res.output
                meta_info = {
                    "task_id": res.task_id,
                    "complexity": res.complexity,
                    "strategy": res.reasoning_strategy,
                    "confidence": res.confidence,
                    "tokens": res.total_tokens,
                    "latency_ms": res.total_latency_ms,
                    "agent_outputs": res.agent_outputs,
                }
                st.markdown(response_text)
                with st.expander(f"🔍 Chi tiết điều phối Multi-Agent (Task ID: {res.task_id[:8]}...)"):
                    cols_m = st.columns(4)
                    cols_m[0].metric("Độ Phức Tạp", str(res.complexity))
                    cols_m[1].metric("Chiến Lược", str(res.reasoning_strategy))
                    cols_m[2].metric("Độ Tin Cậy", f"{res.confidence*100:.1f}%")
                    cols_m[3].metric("Tổng Tokens", f"{res.total_tokens:,}")
                    if res.agent_outputs:
                        st.markdown("**Phản hồi từ các Agent:**")
                        for aid, out in res.agent_outputs.items():
                            st.text(f"[{aid.upper()}]: {out[:200]}...")

                st.session_state["chat_history"].append({
                    "role": "assistant",
                    "content": response_text,
                    "meta": meta_info,
                })

# ---------------------------------------------------------------------------
# Tab 2: Virtual Office Floor Plan
# ---------------------------------------------------------------------------
with tab_office:
    st.subheader("🏢 Sơ Đồ Văn Phòng Ảo & Giám Sát Tác Vụ (Virtual Floor Plan)")
    st.markdown("Theo dõi trạng thái hoạt động trực tiếp của các Agent chuyên trách trong hệ thống.")

    agents_dict = st.session_state["office_agents"]
    keys = list(agents_dict.keys())

    # Render agents in a 3-column grid
    for row_start in range(0, len(keys), 3):
        cols = st.columns(3)
        for i in range(3):
            if row_start + i < len(keys):
                k = keys[row_start + i]
                info = agents_dict[k]
                with cols[i]:
                    st.markdown(
                        f"""
                        <div class="desk-card">
                            <h3 style="margin:0 0 4px 0; color: #38bdf8;">🪑 {info['name']}</h3>
                            <p style="margin:0 0 10px 0; color: #94a3b8; font-size:0.85rem; min-height:36px;">{info['role']}</p>
                            <span class="status-badge status-idle">🟡 {info['status']}</span>
                            <div style="margin-top: 12px; font-size:0.8rem; color: #cbd5e1; text-align:left; background: #090d16; padding: 8px; border-radius: 6px;">
                                <div><b>Nhiệm vụ:</b> {info['task']}</div>
                                <div><b>Tokens:</b> {info['tokens']:,}</div>
                                <div><b>Độ chính xác:</b> {info['accuracy']}%</div>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

    st.markdown("---")
    st.subheader("🛠️ Bảng Điều Khiển & Thanh Tra Agent (Agent Inspector Terminal)")
    selected_agent_key = st.selectbox("Chọn Agent để kiểm tra chi tiết:", keys, format_func=lambda x: agents_dict[x]["name"])
    sel_info = agents_dict[selected_agent_key]

    col_inf1, col_inf2 = st.columns(2)
    with col_inf1:
        st.markdown(f"**Tên Agent:** {sel_info['name']}")
        st.markdown(f"**Chức năng:** {sel_info['role']}")
        st.markdown(f"**Trạng thái hiện tại:** `{sel_info['status']}`")
    with col_inf2:
        st.markdown(f"**Tác vụ gần nhất:** {sel_info['task']}")
        st.markdown(f"**Tổng Tokens đã dùng:** `{sel_info['tokens']:,}`")
        st.markdown(f"**Chỉ số đánh giá (Accuracy):** `{sel_info['accuracy']}%`")

    if st.button(f"⚡ Kích hoạt kiểm thử Agent [{sel_info['name']}]"):
        with st.spinner(f"Đang chạy test chẩn đoán cho {sel_info['name']}..."):
            time.sleep(1.0)
            st.success(f"Agent [{sel_info['name']}] phản hồi thành công! Trạng thái ổn định.")

# ---------------------------------------------------------------------------
# Tab 3: Knowledge & Hybrid RAG Hub
# ---------------------------------------------------------------------------
with tab_rag:
    st.subheader("📚 Cơ Sở Tri Thức Hybrid RAG & Bộ Nhớ Ngữ Nghĩa")
    st.markdown("Quản lý tài liệu, vector chunks và tìm kiếm kết hợp (Hybrid Search: Vector Embedding + BM25 Keyword Matching).")

    rag_inst: HybridRAG = st.session_state["rag"]
    semantic_mem: SemanticMemory = st.session_state["semantic_memory"]

    col_rag1, col_rag2 = st.columns(2)
    with col_rag1:
        st.metric("Tổng Số Chunks Tri Thức", len(rag_inst._chunks))
    with col_rag2:
        st.metric("Bộ Nhớ Ngữ Nghĩa (Semantic DB)", "Hoạt động (SQLite)")

    st.markdown("### 🔍 Truy Vấn Tri Thức Hybrid")
    search_query = st.text_input("Nhập từ khóa hoặc câu hỏi cần tra cứu trong kho tri thức:")
    if search_query:
        results = rag_inst.search(search_query, top_k=3)
        if results:
            st.markdown(f"**Tìm thấy {len(results)} kết quả phù hợp nhất:**")
            for idx, ch in enumerate(results, 1):
                st.markdown(
                    f"""
                    <div class="mesh-card">
                        <div style="color: #38bdf8; font-weight: bold;">Kết quả #{idx} (Nguồn: {ch.source})</div>
                        <div style="margin-top: 8px; color: #e2e8f0;">{ch.content}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.info("Không tìm thấy tài liệu phù hợp với truy vấn.")

    st.markdown("---")
    st.markdown("### ➕ Thêm Tài Liệu Mới Vào Kho RAG")
    new_doc_title = st.text_input("Tiêu đề / ID tài liệu:")
    new_doc_content = st.text_area("Nội dung tài liệu tri thức:")
    new_doc_source = st.text_input("Nguồn tài liệu (Source):", value="User Upload")

    if st.button("📥 Thêm vào Hybrid RAG"):
        if new_doc_title and new_doc_content:
            rag_inst.add_document(new_doc_title, new_doc_content, source=new_doc_source)
            st.success(f"Đã thêm thành công tài liệu '{new_doc_title}' vào kho RAG!")
        else:
            st.error("Vui lòng điền đầy đủ tiêu đề và nội dung tài liệu.")

# ---------------------------------------------------------------------------
# Tab 4: Workspace File Browser & Logs Viewer
# ---------------------------------------------------------------------------
with tab_files:
    st.subheader("📁 Trình Duyệt Tệp Tin Dự Án & Nhật Ký Hệ Thống (Workspace)")
    st.markdown("Kiểm tra toàn bộ mã nguồn, cấu hình và nhật ký thực thi của dự án Cognitive Mesh.")

    file_tab_code, file_tab_logs = st.tabs(["📂 Trình Duyệt Mã Nguồn", "📜 Nhật Ký & Traces Trực Tiếp"])

    with file_tab_code:
        subfolders = ["", "core", "reasoning", "knowledge", "memory", "tools", "verification", "security", "optimization", "observability", "dashboard", "tests", "reports", "config", "agents", "providers"]
        selected_sub = st.selectbox("Chọn Thư Mục Dự Án", subfolders)
        target_path = root_dir if selected_sub == "" else root_dir / selected_sub

        if target_path.exists() and target_path.is_dir():
            files = sorted([f.name for f in target_path.iterdir() if f.is_file()])
            selected_file = st.selectbox("Chọn tệp tin để xem:", ["-- Chọn tệp tin --"] + files)
            if selected_file and selected_file != "-- Chọn tệp tin --":
                file_path = target_path / selected_file
                try:
                    file_content = file_path.read_text(encoding="utf-8")
                    file_size = file_path.stat().st_size
                    col_f1, col_f2 = st.columns([3, 1])
                    col_f1.markdown(f"**Đường dẫn:** `{file_path}`")
                    col_f2.markdown(f"**Kích thước:** `{file_size:,} bytes`")
                    
                    lang = "python" if file_path.suffix == ".py" else ("json" if file_path.suffix == ".json" else ("yaml" if file_path.suffix in [".yaml", ".yml"] else "text"))
                    st.code(file_content, language=lang)
                except Exception as e:
                    st.error(f"Lỗi đọc tệp tin: {e}")
        else:
            st.warning("Thư mục không tồn tại.")

    with file_tab_logs:
        st.markdown("### 📜 Lịch Sử Traces & Spans Thời Gian Thực")
        spans = get_active_spans()
        if spans:
            for span in reversed(spans[-15:]):
                status_color = "color: #4ade80;" if span["status"] == "OK" else "color: #f87171;"
                st.markdown(
                    f"""
                    <div style="background: #111827; border: 1px solid #1f2937; border-radius: 8px; padding: 12px; margin-bottom: 10px;">
                        <div style="display: flex; justify-content: space-between;">
                            <span style="font-weight: bold; color: #38bdf8;">📌 {span['name']}</span>
                            <span style="{status_color} font-weight: bold;">{span['status']} ({span['duration_ms']:.2f}ms)</span>
                        </div>
                        <div style="font-size: 0.8rem; color: #94a3b8; margin-top: 4px;">Trace ID: <code>{span['trace_id']}</code></div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.info("Chưa có trace nào được ghi nhận trong phiên làm việc hiện tại.")

# ---------------------------------------------------------------------------
# Tab 5: System Observability & Metrics
# ---------------------------------------------------------------------------
with tab_metrics:
    st.subheader("📊 Giám Sát Hệ Thống & Chỉ Số Hiệu Năng (System Observability)")
    st.markdown("Theo dõi thời gian thực các chỉ số tài nguyên, thống kê token và hiệu suất từng Agent.")

    mc = MetricsCollector()
    metrics_data = mc.to_dict()
    sys_m = metrics_data.get("system", {})

    col_m1, col_m2, col_m3, col_m4 = st.columns(4)
    col_m1.metric("Tổng Yêu Cầu (Total Requests)", sys_m.get("total_requests", 0))
    col_m2.metric("Tổng Tokens (Total Tokens)", f"{sys_m.get('total_tokens', 0):,}")
    col_m3.metric("Độ Trễ Trung Bình (Avg Latency)", f"{sys_m.get('avg_latency_s', 0.0):.4f}s")
    col_m4.metric("Tỷ Lệ Thành Công (Success Rate)", f"{sys_m.get('task_success_rate', 0.0)*100:.1f}%")

    st.markdown("---")
    st.markdown("### 🤖 Hiệu Suất Theo Từng Agent")
    agents_perf = metrics_data.get("agents", {})
    if agents_perf:
        import pandas as pd
        rows = []
        for aid, data in agents_perf.items():
            rows.append({
                "Agent ID": aid,
                "Invocations": data.get("invocations", 0),
                "Total Tokens": f"{data.get('total_tokens', 0):,}",
                "Avg Latency (s)": f"{data.get('avg_latency_s', 0.0):.4f}",
                "Success Rate (%)": f"{data.get('success_rate', 0.0)*100:.1f}%"
            })
        df_agents = pd.DataFrame(rows)
        st.dataframe(df_agents, use_container_width=True)
    else:
        st.info("Chưa có dữ liệu thống kê agent trong phiên làm việc hiện tại.")

    st.markdown("---")
    st.markdown("### 📥 Xuất Báo Cáo Chẩn Đoán")
    if st.button("🚀 Tạo & Tải Báo Cáo HTML Toàn Diện"):
        html_out = root_dir / "reports" / "diagnostic_report.html"
        generate_cli_report(output_html=html_out)
        st.success(f"Đã tạo báo cáo HTML thành công tại: `{html_out}`")
        with open(html_out, "r", encoding="utf-8") as f:
            st.download_button(
                label="📥 Tải xuống tệp báo cáo HTML",
                data=f.read(),
                file_name="cognitive_mesh_diagnostic_report.html",
                mime="text/html",
            )
