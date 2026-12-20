#!/usr/bin/env python3
"""
VinaReader Local Web Dashboard (Advanced Edition)
- Giao diện Web trực quan chạy local với hiệu ứng kính trong suốt (Glassmorphism).
- Quản lý Crawler, 5 Telegram Bots, các setting chi tiết (Số truyện vào, bỏ qua chap, timeout, watermark...).
- Theo dõi thời gian thực bảng hàng đợi: Pending, Thành công (Success), Lỗi (Failed), Watchlist.
"""
from __future__ import annotations

import os
import sys
import json
import sqlite3
import subprocess
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
from dotenv import load_dotenv, set_key

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))
DB_PATH = os.path.join(PROJECT_ROOT, "comic.db")

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>VinaReader Control Center - Advanced Management</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
        .glass {
            background: rgba(15, 23, 42, 0.75);
            backdrop-filter: blur(16px);
            -webkit-backdrop-filter: blur(16px);
            border: 1px solid rgba(255, 255, 255, 0.08);
            box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
        }
        .glass-input {
            background: rgba(3, 7, 18, 0.65);
            backdrop-filter: blur(8px);
            border: 1px solid rgba(255, 255, 255, 0.12);
        }
        .glass-input:focus {
            border-color: rgba(168, 85, 247, 0.8);
            box-shadow: 0 0 15px rgba(168, 85, 247, 0.3);
        }
        body {
            background: radial-gradient(circle at 50% 10%, #1e1b4b 0%, #09090b 70%);
            background-attachment: fixed;
        }
        ::-webkit-scrollbar { width: 6px; height: 6px; }
        ::-webkit-scrollbar-track { background: rgba(3, 7, 18, 0.5); }
        ::-webkit-scrollbar-thumb { background: rgba(168, 85, 247, 0.3); border-radius: 3px; }
        ::-webkit-scrollbar-thumb:hover { background: rgba(168, 85, 247, 0.6); }
    </style>
</head>
<body class="text-slate-100 min-h-screen pb-12">
    <div class="max-w-7xl mx-auto px-4 py-8">
        <header class="glass rounded-2xl p-6 mb-8 flex flex-col md:flex-row justify-between items-center gap-4">
            <div>
                <h1 class="text-3xl font-extrabold bg-gradient-to-r from-purple-400 via-pink-400 to-indigo-400 bg-clip-text text-transparent flex items-center gap-3">
                    <span>🚀 VinaReader Control Center</span>
                    <span class="text-xs bg-purple-500/20 text-purple-300 px-3 py-1 rounded-full border border-purple-500/30 font-mono">v2.6.0-max</span>
                </h1>
                <p class="text-slate-400 text-sm mt-1">Ultra-Parallel Crawler & Live Queue Management Dashboard</p>
            </div>
            <div class="flex gap-3">
                <button onclick="triggerAction('start')" class="bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 px-5 py-2.5 rounded-xl font-semibold shadow-lg shadow-emerald-900/30 transition flex items-center gap-2 text-sm">
                    ▶️ Chạy Hết Công Suất
                </button>
                <button onclick="triggerAction('process-pending')" class="bg-gradient-to-r from-amber-600 to-orange-600 hover:from-amber-500 hover:to-orange-500 px-5 py-2.5 rounded-xl font-semibold shadow-lg shadow-amber-900/30 transition flex items-center gap-2 text-sm">
                    ⚡ Cào Jobs Pending
                </button>
                <button onclick="triggerAction('stop')" class="bg-gradient-to-r from-rose-600 to-pink-600 hover:from-rose-500 hover:to-pink-500 px-5 py-2.5 rounded-xl font-semibold shadow-lg shadow-rose-900/30 transition text-sm">
                    ⏹️ Dừng
                </button>
            </div>
        </header>

        <!-- Stats Grid (Expanded & Precise) -->
        <div class="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-8 gap-3 mb-8">
            <div class="glass rounded-2xl p-4 transition hover:border-purple-500/50">
                <div class="text-slate-400 text-[11px] font-medium uppercase tracking-wider">Truyện (Comics)</div>
                <div id="stat-comics" class="text-2xl font-black text-purple-400 mt-1">0</div>
            </div>
            <div class="glass rounded-2xl p-4 transition hover:border-blue-500/50">
                <div class="text-slate-400 text-[11px] font-medium uppercase tracking-wider">Chương (Chapters)</div>
                <div id="stat-chapters" class="text-2xl font-black text-blue-400 mt-1">0</div>
            </div>
            <div class="glass rounded-2xl p-4 transition hover:border-emerald-500/50">
                <div class="text-slate-400 text-[11px] font-medium uppercase tracking-wider">Trang ảnh (Pages)</div>
                <div id="stat-pages" class="text-2xl font-black text-emerald-400 mt-1">0</div>
            </div>
            <div class="glass rounded-2xl p-4 transition hover:border-cyan-500/50">
                <div class="text-slate-400 text-[11px] font-medium uppercase tracking-wider">Published</div>
                <div id="stat-published" class="text-2xl font-black text-cyan-400 mt-1">0</div>
            </div>
            <div class="glass rounded-2xl p-4 transition hover:border-amber-500/50">
                <div class="text-slate-400 text-[11px] font-medium uppercase tracking-wider">Pending Jobs</div>
                <div id="stat-jobs" class="text-2xl font-black text-amber-400 mt-1">0</div>
            </div>
            <div class="glass rounded-2xl p-4 transition hover:border-rose-500/50">
                <div class="text-slate-400 text-[11px] font-medium uppercase tracking-wider">Failed Jobs</div>
                <div id="stat-failed" class="text-2xl font-black text-rose-400 mt-1">0</div>
            </div>
            <div class="glass rounded-2xl p-4 transition hover:border-pink-500/50">
                <div class="text-slate-400 text-[11px] font-medium uppercase tracking-wider">Watchlist</div>
                <div id="stat-watchlist" class="text-2xl font-black text-pink-400 mt-1">0</div>
            </div>
            <div class="glass rounded-2xl p-4 transition hover:border-indigo-500/50">
                <div class="text-slate-400 text-[11px] font-medium uppercase tracking-wider">Active Bots</div>
                <div id="stat-bots" class="text-2xl font-black text-indigo-400 mt-1">0/9</div>
            </div>
        </div>

        <div class="grid grid-cols-1 lg:grid-cols-12 gap-8">
            <!-- Left Column: Settings Form (5 Cols) -->
            <div class="lg:col-span-5 glass rounded-2xl p-6 shadow-2xl space-y-6">
                <h2 class="text-lg font-bold flex items-center gap-2 text-purple-300">⚙️ Cấu Hình Crawler Nâng Cao</h2>
                <form id="settings-form" onsubmit="saveSettings(event)" class="space-y-4">
                    
                    <!-- Luồng & Tốc độ -->
                    <div>
                        <h3 class="text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">⚡ 1. Đa Luồng & Hiệu Năng (Workers)</h3>
                        <div class="grid grid-cols-3 gap-2">
                            <div>
                                <label class="block text-[11px] text-slate-400 mb-1">Chap Work</label>
                                <input type="number" id="CRAWLER_CHAPTER_WORKERS" class="glass-input w-full rounded-xl px-2.5 py-2 text-white text-xs focus:outline-none">
                            </div>
                            <div>
                                <label class="block text-[11px] text-slate-400 mb-1">Img Work</label>
                                <input type="number" id="CRAWLER_IMAGE_WORKERS" class="glass-input w-full rounded-xl px-2.5 py-2 text-white text-xs focus:outline-none">
                            </div>
                            <div>
                                <label class="block text-[11px] text-slate-400 mb-1">Scan Work</label>
                                <input type="number" id="CRAWLER_SCAN_WORKERS" class="glass-input w-full rounded-xl px-2.5 py-2 text-white text-xs focus:outline-none">
                            </div>
                        </div>
                    </div>

                    <!-- Giới hạn cào & Lọc -->
                    <div>
                        <h3 class="text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">🎯 2. Giới Hạn & Lọc Truyện (Limits & Filtering)</h3>
                        <div class="grid grid-cols-2 gap-2.5">
                            <div>
                                <label class="block text-[11px] text-slate-400 mb-1">Số Truyện Vào (Max Comics)</label>
                                <input type="number" id="CRAWLER_MAX_COMICS" class="glass-input w-full rounded-xl px-3 py-2 text-white text-xs focus:outline-none">
                            </div>
                            <div>
                                <label class="block text-[11px] text-slate-400 mb-1">Bỏ Qua Nếu Quá Chap</label>
                                <input type="number" id="CRAWLER_SKIP_CHAPTER_COUNT" class="glass-input w-full rounded-xl px-3 py-2 text-white text-xs focus:outline-none" placeholder="0 = Không bỏ">
                            </div>
                        </div>
                        <div class="grid grid-cols-3 gap-2 mt-2.5">
                            <div>
                                <label class="block text-[11px] text-slate-400 mb-1">Discovery Pgs</label>
                                <input type="number" id="CRAWLER_DISCOVERY_PAGES" class="glass-input w-full rounded-xl px-2.5 py-2 text-white text-xs focus:outline-none">
                            </div>
                            <div>
                                <label class="block text-[11px] text-slate-400 mb-1">Batch Limit</label>
                                <input type="number" id="CRAWLER_BATCH_LIMIT" class="glass-input w-full rounded-xl px-2.5 py-2 text-white text-xs focus:outline-none">
                            </div>
                            <div>
                                <label class="block text-[11px] text-slate-400 mb-1">Backup N Chaps</label>
                                <input type="number" id="BACKUP_EVERY_N_CHAPTERS" class="glass-input w-full rounded-xl px-2.5 py-2 text-white text-xs focus:outline-none">
                            </div>
                        </div>
                    </div>

                    <!-- Xử lý ảnh & AVIF -->
                    <div>
                        <h3 class="text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">🖼️ 3. Xử Lý Ảnh & Watermark (AVIF Pipeline)</h3>
                        <div class="grid grid-cols-3 gap-2">
                            <div>
                                <label class="block text-[11px] text-slate-400 mb-1">AVIF Quality</label>
                                <input type="number" id="AVIF_QUALITY" class="glass-input w-full rounded-xl px-2.5 py-2 text-white text-xs focus:outline-none">
                            </div>
                            <div>
                                <label class="block text-[11px] text-slate-400 mb-1">AVIF Effort</label>
                                <input type="number" id="AVIF_EFFORT" class="glass-input w-full rounded-xl px-2.5 py-2 text-white text-xs focus:outline-none">
                            </div>
                            <div>
                                <label class="block text-[11px] text-slate-400 mb-1">Max Width</label>
                                <input type="number" id="AVIF_MAX_WIDTH" class="glass-input w-full rounded-xl px-2.5 py-2 text-white text-xs focus:outline-none">
                            </div>
                        </div>
                        <div class="grid grid-cols-2 gap-2.5 mt-2.5">
                            <div>
                                <label class="block text-[11px] text-slate-400 mb-1">Slice Height</label>
                                <input type="number" id="SLICE_TARGET_HEIGHT" class="glass-input w-full rounded-xl px-3 py-2 text-white text-xs focus:outline-none">
                            </div>
                            <div>
                                <label class="block text-[11px] text-slate-400 mb-1">Request Delay (s)</label>
                                <input type="text" id="CRAWLER_REQUEST_DELAY" class="glass-input w-full rounded-xl px-3 py-2 text-white text-xs focus:outline-none">
                            </div>
                        </div>
                        <div class="flex gap-4 mt-3 text-xs">
                            <label class="flex items-center gap-2 cursor-pointer">
                                <input type="checkbox" id="STRIP_SOURCE_WATERMARKS" value="1" class="accent-purple-500 rounded">
                                <span>Xóa Watermark Nguồn</span>
                            </label>
                            <label class="flex items-center gap-2 cursor-pointer">
                                <input type="checkbox" id="CLEAN_INPAGE_WATERMARKS" value="1" class="accent-purple-500 rounded">
                                <span>Làm Sạch Trong Ảnh</span>
                            </label>
                        </div>
                    </div>

                    <!-- 9 Telegram Bot Tokens -->
                    <div class="border-t border-white/10 pt-4">
                        <h3 class="font-semibold text-purple-300 mb-2 text-xs uppercase tracking-wider flex items-center gap-2">🤖 9 Telegram Bot Tokens & Channel</h3>
                        <div class="space-y-1.5 max-h-48 overflow-y-auto pr-1">
                            <input type="text" id="TG_BOT_TOKEN_1" placeholder="Bot Token 1" class="glass-input w-full rounded-xl px-3 py-1.5 text-xs text-white focus:outline-none">
                            <input type="text" id="TG_BOT_TOKEN_2" placeholder="Bot Token 2" class="glass-input w-full rounded-xl px-3 py-1.5 text-xs text-white focus:outline-none">
                            <input type="text" id="TG_BOT_TOKEN_3" placeholder="Bot Token 3" class="glass-input w-full rounded-xl px-3 py-1.5 text-xs text-white focus:outline-none">
                            <input type="text" id="TG_BOT_TOKEN_4" placeholder="Bot Token 4" class="glass-input w-full rounded-xl px-3 py-1.5 text-xs text-white focus:outline-none">
                            <input type="text" id="TG_BOT_TOKEN_5" placeholder="Bot Token 5" class="glass-input w-full rounded-xl px-3 py-1.5 text-xs text-white focus:outline-none">
                            <input type="text" id="TG_BOT_TOKEN_6" placeholder="Bot Token 6" class="glass-input w-full rounded-xl px-3 py-1.5 text-xs text-white focus:outline-none">
                            <input type="text" id="TG_BOT_TOKEN_7" placeholder="Bot Token 7" class="glass-input w-full rounded-xl px-3 py-1.5 text-xs text-white focus:outline-none">
                            <input type="text" id="TG_BOT_TOKEN_8" placeholder="Bot Token 8" class="glass-input w-full rounded-xl px-3 py-1.5 text-xs text-white focus:outline-none">
                            <input type="text" id="TG_BOT_TOKEN_9" placeholder="Bot Token 9" class="glass-input w-full rounded-xl px-3 py-1.5 text-xs text-white focus:outline-none">
                            <input type="text" id="TG_STORAGE_CHANNEL_ID" placeholder="Telegram Storage Channel ID (-100...)" class="glass-input w-full rounded-xl px-3 py-1.5 text-xs text-white focus:outline-none">
                        </div>
                    </div>

                    <button type="submit" class="w-full bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 py-3 rounded-xl font-bold shadow-lg shadow-purple-900/40 transition text-sm tracking-wide">
                        💾 Lưu Toàn Bộ Cấu Hình
                    </button>
                </form>
            </div>

            <!-- Right Column: Live Queues & Logs (7 Cols) -->
            <div class="lg:col-span-7 space-y-8">
                <!-- Terminal Logs -->
                <div class="glass rounded-2xl p-6 shadow-2xl flex flex-col">
                    <h2 class="text-lg font-bold mb-3 flex items-center justify-between text-indigo-300">
                        <span>🖥️ Nhật Ký Hoạt Động (Live Logs)</span>
                        <span id="crawler-status" class="text-xs px-3 py-1 rounded-full bg-white/5 border border-white/10 text-slate-300">Đang chờ</span>
                    </h2>
                    <div id="terminal-logs" class="flex-1 bg-black/50 backdrop-blur-md border border-white/10 rounded-xl p-3 font-mono text-[11px] text-emerald-400 overflow-y-auto h-56 whitespace-pre-wrap shadow-inner">
                        Hệ thống sẵn sàng. Nhấn "Chạy Hết Công Suất" để bắt đầu...
                    </div>
                </div>

                <!-- Live Queue Management Tabs / Tables -->
                <div class="glass rounded-2xl p-6 shadow-2xl space-y-4">
                    <div class="flex border-b border-white/10 pb-3 gap-4">
                        <button onclick="switchTab('pending')" id="tab-btn-pending" class="text-sm font-bold text-purple-400 border-b-2 border-purple-400 pb-1 transition">⏳ Hàng Đợi Pending (<span id="count-pending">0</span>)</button>
                        <button onclick="switchTab('success')" id="tab-btn-success" class="text-sm font-medium text-slate-400 hover:text-white pb-1 transition">✅ Đã Cào Thành Công (<span id="count-success">0</span>)</button>
                        <button onclick="switchTab('failed')" id="tab-btn-failed" class="text-sm font-medium text-slate-400 hover:text-white pb-1 transition">❌ Lỗi / Failed (<span id="count-failed">0</span>)</button>
                    </div>

                    <!-- Pending Tab -->
                    <div id="tab-pending" class="tab-content overflow-x-auto h-64 overflow-y-auto">
                        <table class="w-full text-left text-xs">
                            <thead class="text-slate-400 uppercase bg-white/5">
                                <tr>
                                    <th class="p-2.5">ID</th>
                                    <th class="p-2.5">Slug Truyện</th>
                                    <th class="p-2.5">Chương</th>
                                    <th class="p-2.5">Retry</th>
                                    <th class="p-2.5">Thời gian tạo</th>
                                </tr>
                            </thead>
                            <tbody id="table-pending-body" class="divide-y divide-white/5 text-slate-300">
                                <tr><td colspan="5" class="p-4 text-center text-slate-500">Không có job pending nào.</td></tr>
                            </tbody>
                        </table>
                    </div>

                    <!-- Success Tab -->
                    <div id="tab-success" class="tab-content hidden overflow-x-auto h-64 overflow-y-auto">
                        <table class="w-full text-left text-xs">
                            <thead class="text-slate-400 uppercase bg-white/5">
                                <tr>
                                    <th class="p-2.5">ID</th>
                                    <th class="p-2.5">Tên Truyện</th>
                                    <th class="p-2.5">Chương mới nhất</th>
                                    <th class="p-2.5">Trạng thái</th>
                                    <th class="p-2.5">Cập nhật</th>
                                </tr>
                            </thead>
                            <tbody id="table-success-body" class="divide-y divide-white/5 text-slate-300">
                                <tr><td colspan="5" class="p-4 text-center text-slate-500">Chưa có truyện nào trong database.</td></tr>
                            </tbody>
                        </table>
                    </div>

                    <!-- Failed Tab -->
                    <div id="tab-failed" class="tab-content hidden overflow-x-auto h-64 overflow-y-auto">
                        <table class="w-full text-left text-xs">
                            <thead class="text-slate-400 uppercase bg-white/5">
                                <tr>
                                    <th class="p-2.5">ID</th>
                                    <th class="p-2.5">Slug</th>
                                    <th class="p-2.5">Chap</th>
                                    <th class="p-2.5">Lỗi chi tiết (Error Log)</th>
                                    <th class="p-2.5">Thao tác</th>
                                </tr>
                            </thead>
                            <tbody id="table-failed-body" class="divide-y divide-white/5 text-slate-300">
                                <tr><td colspan="5" class="p-4 text-center text-slate-500">Không có job nào bị lỗi.</td></tr>
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        function switchTab(tabName) {
            document.querySelectorAll('.tab-content').forEach(el => el.classList.add('hidden'));
            document.getElementById('tab-' + tabName).classList.remove('hidden');
            ['pending', 'success', 'failed'].forEach(t => {
                const btn = document.getElementById('tab-btn-' + t);
                if (t === tabName) {
                    btn.className = "text-sm font-bold text-purple-400 border-b-2 border-purple-400 pb-1 transition";
                } else {
                    btn.className = "text-sm font-medium text-slate-400 hover:text-white pb-1 transition";
                }
            });
        }

        async function fetchStats() {
            try {
                const res = await fetch('/api/stats');
                const data = await res.json();
                document.getElementById('stat-comics').innerText = data.comics;
                document.getElementById('stat-chapters').innerText = data.chapters;
                document.getElementById('stat-pages').innerText = data.pages;
                document.getElementById('stat-published').innerText = data.published_jobs || 0;
                document.getElementById('stat-jobs').innerText = data.jobs;
                document.getElementById('stat-failed').innerText = data.failed_jobs;
                document.getElementById('stat-watchlist').innerText = data.watchlist;
                document.getElementById('stat-bots').innerText = (data.active_bots || 0) + '/' + (data.active_bots || 9);
                document.getElementById('count-pending').innerText = data.jobs;
                document.getElementById('count-success').innerText = data.comics;
                document.getElementById('count-failed').innerText = data.failed_jobs;
                document.getElementById('crawler-status').innerText = data.running ? 'Đang chạy 🚀' : 'Đang dừng ⏹️';
                document.getElementById('crawler-status').className = data.running ? 'text-xs px-3 py-1 rounded-full bg-emerald-500/20 border border-emerald-500/40 text-emerald-300 font-semibold' : 'text-xs px-3 py-1 rounded-full bg-white/5 border border-white/10 text-slate-400';
            } catch (e) {}
        }

        async function fetchQueues() {
            try {
                const res = await fetch('/api/queues');
                const data = await res.json();
                
                // Pending table
                const pBody = document.getElementById('table-pending-body');
                if (data.pending && data.pending.length > 0) {
                    pBody.innerHTML = data.pending.map(j => `
                        <tr>
                            <td class="p-2.5 font-mono">${j.id}</td>
                            <td class="p-2.5 text-purple-300 font-medium">${j.comic_slug}</td>
                            <td class="p-2.5">Chap ${j.chapter_number}</td>
                            <td class="p-2.5">${j.retry_count}</td>
                            <td class="p-2.5 text-slate-400">${j.created_at}</td>
                        </tr>
                    `).join('');
                } else {
                    pBody.innerHTML = '<tr><td colspan="5" class="p-4 text-center text-slate-500">Không có job pending nào.</td></tr>';
                }

                // Success table
                const sBody = document.getElementById('table-success-body');
                if (data.success && data.success.length > 0) {
                    sBody.innerHTML = data.success.map(c => `
                        <tr>
                            <td class="p-2.5 font-mono">${c.id}</td>
                            <td class="p-2.5 text-purple-300 font-medium">${c.title}</td>
                            <td class="p-2.5">Chap ${c.latest_chapter || 0}</td>
                            <td class="p-2.5"><span class="px-2 py-0.5 rounded text-[10px] bg-emerald-500/20 text-emerald-300">${c.status}</span></td>
                            <td class="p-2.5 text-slate-400">${c.updated_at}</td>
                        </tr>
                    `).join('');
                } else {
                    sBody.innerHTML = '<tr><td colspan="5" class="p-4 text-center text-slate-500">Chưa có truyện nào trong database.</td></tr>';
                }

                // Failed table
                const fBody = document.getElementById('table-failed-body');
                if (data.failed && data.failed.length > 0) {
                    fBody.innerHTML = data.failed.map(f => `
                        <tr>
                            <td class="p-2.5 font-mono">${f.id}</td>
                            <td class="p-2.5 text-purple-300">${f.comic_slug}</td>
                            <td class="p-2.5">Chap ${f.chapter_number}</td>
                            <td class="p-2.5 text-rose-400 font-mono text-[10px] max-w-xs truncate" title="${f.error_log}">${f.error_log || 'Unknown error'}</td>
                            <td class="p-2.5">
                                <button onclick="retryJob(${f.id})" class="bg-purple-600 hover:bg-purple-500 px-2 py-1 rounded text-[10px] font-bold">Retry</button>
                            </td>
                        </tr>
                    `).join('');
                } else {
                    fBody.innerHTML = '<tr><td colspan="5" class="p-4 text-center text-slate-500">Không có job nào bị lỗi.</td></tr>';
                }
            } catch (e) {}
        }

        async function fetchLogs() {
            try {
                const res = await fetch('/api/logs');
                const data = await res.json();
                const term = document.getElementById('terminal-logs');
                term.innerText = data.logs || 'Chưa có log.';
                term.scrollTop = term.scrollHeight;
            } catch (e) {}
        }

        async function loadSettings() {
            const res = await fetch('/api/settings');
            const data = await res.json();
            for (const [k, v] of Object.entries(data)) {
                const el = document.getElementById(k);
                if (el) {
                    if (el.type === 'checkbox') {
                        el.checked = (v === '1' || v === true || v === 'True');
                    } else {
                        el.value = v;
                    }
                }
            }
        }

        async function saveSettings(e) {
            e.preventDefault();
            const payload = {};
            const fields = [
                'CRAWLER_CHAPTER_WORKERS', 'CRAWLER_IMAGE_WORKERS', 'CRAWLER_SCAN_WORKERS',
                'CRAWLER_MAX_COMICS', 'CRAWLER_SKIP_CHAPTER_COUNT', 'CRAWLER_DISCOVERY_PAGES', 'CRAWLER_BATCH_LIMIT', 'CRAWLER_WATCHLIST_LIMIT', 'BACKUP_EVERY_N_CHAPTERS',
                'AVIF_QUALITY', 'AVIF_EFFORT', 'AVIF_MAX_WIDTH', 'SLICE_TARGET_HEIGHT', 'CRAWLER_REQUEST_DELAY',
                'TG_BOT_TOKEN_1', 'TG_BOT_TOKEN_2', 'TG_BOT_TOKEN_3', 'TG_BOT_TOKEN_4', 'TG_BOT_TOKEN_5',
                'TG_BOT_TOKEN_6', 'TG_BOT_TOKEN_7', 'TG_BOT_TOKEN_8', 'TG_BOT_TOKEN_9', 'TG_STORAGE_CHANNEL_ID'
            ];
            fields.forEach(f => {
                const el = document.getElementById(f);
                if (el) payload[f] = el.value;
            });
            ['STRIP_SOURCE_WATERMARKS', 'CLEAN_INPAGE_WATERMARKS'].forEach(f => {
                const el = document.getElementById(f);
                if (el) payload[f] = el.checked ? '1' : '0';
            });

            const res = await fetch('/api/settings', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(payload)
            });
            const data = await res.json();
            alert(data.message || 'Đã lưu cấu hình chi tiết thành công!');
        }

        async function triggerAction(action) {
            const res = await fetch('/api/control', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({action})
            });
            const data = await res.json();
            alert(data.message);
            fetchStats();
        }

        async function retryJob(jobId) {
            await fetch('/api/jobs/retry', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({job_id: jobId})
            });
            fetchQueues();
            fetchStats();
        }

        setInterval(fetchStats, 2000);
        setInterval(fetchQueues, 3000);
        setInterval(fetchLogs, 1500);
        loadSettings();
        fetchStats();
        fetchQueues();
    </script>
</body>
</html>
"""

_crawler_process = None
_log_buffer = "Hệ thống sẵn sàng.\n"

class DashboardHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == '/' or parsed.path == '':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(HTML_TEMPLATE.encode('utf-8'))
        elif parsed.path == '/api/stats':
            try:
                conn = sqlite3.connect(DB_PATH)
                cur = conn.cursor()
                c = cur.execute('SELECT count(*) FROM comics').fetchone()[0]
                ch = cur.execute('SELECT count(*) FROM chapters').fetchone()[0]
                p = cur.execute('SELECT count(*) FROM chapter_pages').fetchone()[0]
                j = cur.execute('SELECT count(*) FROM sync_jobs WHERE status = "pending"').fetchone()[0]
                pub = cur.execute('SELECT count(*) FROM sync_jobs WHERE status = "published"').fetchone()[0]
                f = cur.execute('SELECT count(*) FROM sync_jobs WHERE status = "failed"').fetchone()[0]
                w = cur.execute('SELECT count(*) FROM comic_watchlists').fetchone()[0]
                conn.close()
            except Exception:
                c, ch, p, j, pub, f, w = 0, 0, 0, 0, 0, 0, 0
            
            # Đếm số bot tokens đang hoạt động trong .env
            load_dotenv(os.path.join(PROJECT_ROOT, ".env"), override=True)
            raw_t = os.getenv("TG_BOT_TOKEN", "").strip()
            all_tokens = [t for t in raw_t.split(",") if t.strip()] if raw_t else []
            active_bots = len(all_tokens) if all_tokens else sum(1 for i in range(1, 20) if os.getenv(f"TG_BOT_TOKEN_{i}", "").strip())

            global _crawler_process
            running = _crawler_process is not None and _crawler_process.poll() is None
            payload = {
                'comics': c, 
                'chapters': ch, 
                'pages': p, 
                'jobs': j, 
                'published_jobs': pub,
                'failed_jobs': f, 
                'watchlist': w, 
                'active_bots': active_bots,
                'running': running
            }
            self.send_json(payload)
        elif parsed.path == '/api/queues':
            try:
                conn = sqlite3.connect(DB_PATH)
                conn.row_factory = sqlite3.Row
                cur = conn.cursor()
                
                pending = [dict(row) for row in cur.execute('SELECT id, comic_slug, chapter_number, retry_count, created_at FROM sync_jobs WHERE status = "pending" ORDER BY id DESC LIMIT 50').fetchall()]
                success = [dict(row) for row in cur.execute('SELECT id, title, slug, status, COALESCE(latest_chapter, 0) AS latest_chapter, updated_at FROM comics ORDER BY updated_at DESC LIMIT 50').fetchall()]
                failed = [dict(row) for row in cur.execute('SELECT id, comic_slug, chapter_number, error_log FROM sync_jobs WHERE status = "failed" ORDER BY id DESC LIMIT 50').fetchall()]
                
                conn.close()
                self.send_json({'pending': pending, 'success': success, 'failed': failed})
            except Exception as e:
                self.send_json({'pending': [], 'success': [], 'failed': [], 'error': str(e)})
        elif parsed.path == '/api/logs':
            global _log_buffer
            self.send_json({'logs': _log_buffer})
        elif parsed.path == '/api/settings':
            load_dotenv(os.path.join(PROJECT_ROOT, ".env"), override=True)
            settings = {
                "CRAWLER_CHAPTER_WORKERS": os.getenv("CRAWLER_CHAPTER_WORKERS", "8"),
                "CRAWLER_IMAGE_WORKERS": os.getenv("CRAWLER_IMAGE_WORKERS", "48"),
                "CRAWLER_SCAN_WORKERS": os.getenv("CRAWLER_SCAN_WORKERS", "32"),
                "CRAWLER_MAX_COMICS": os.getenv("CRAWLER_MAX_COMICS", "5000"),
                "CRAWLER_SKIP_CHAPTER_COUNT": os.getenv("CRAWLER_SKIP_CHAPTER_COUNT", "0"),
                "CRAWLER_DISCOVERY_PAGES": os.getenv("CRAWLER_DISCOVERY_PAGES", "50"),
                "CRAWLER_BATCH_LIMIT": os.getenv("CRAWLER_BATCH_LIMIT", "5000"),
                "CRAWLER_WATCHLIST_LIMIT": os.getenv("CRAWLER_WATCHLIST_LIMIT", "200"),
                "AVIF_QUALITY": os.getenv("AVIF_QUALITY", "70"),
                "AVIF_EFFORT": os.getenv("AVIF_EFFORT", "0"),
                "AVIF_MAX_WIDTH": os.getenv("AVIF_MAX_WIDTH", "1440"),
                "SLICE_TARGET_HEIGHT": os.getenv("SLICE_TARGET_HEIGHT", "3600"),
                "CRAWLER_REQUEST_DELAY": os.getenv("CRAWLER_REQUEST_DELAY", "0.001"),
                "STRIP_SOURCE_WATERMARKS": os.getenv("STRIP_SOURCE_WATERMARKS", "1"),
                "CLEAN_INPAGE_WATERMARKS": os.getenv("CLEAN_INPAGE_WATERMARKS", "0"),
                "BACKUP_EVERY_N_CHAPTERS": os.getenv("BACKUP_EVERY_N_CHAPTERS", "200"),
                "TG_BOT_TOKEN_1": os.getenv("TG_BOT_TOKEN_1", ""),
                "TG_BOT_TOKEN_2": os.getenv("TG_BOT_TOKEN_2", ""),
                "TG_BOT_TOKEN_3": os.getenv("TG_BOT_TOKEN_3", ""),
                "TG_BOT_TOKEN_4": os.getenv("TG_BOT_TOKEN_4", ""),
                "TG_BOT_TOKEN_5": os.getenv("TG_BOT_TOKEN_5", ""),
                "TG_BOT_TOKEN_6": os.getenv("TG_BOT_TOKEN_6", ""),
                "TG_BOT_TOKEN_7": os.getenv("TG_BOT_TOKEN_7", ""),
                "TG_BOT_TOKEN_8": os.getenv("TG_BOT_TOKEN_8", ""),
                "TG_BOT_TOKEN_9": os.getenv("TG_BOT_TOKEN_9", ""),
                "TG_STORAGE_CHANNEL_ID": os.getenv("TG_STORAGE_CHANNEL_ID", "") or os.getenv("TG_CHANNEL_ID", ""),
            }
            self.send_json(settings)
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        parsed = urlparse(self.path)
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8')
        try:
            data = json.loads(body) if body else {}
        except Exception:
            data = {}

        if parsed.path == '/api/settings':
            env_path = os.path.join(PROJECT_ROOT, ".env")
            tokens = []
            for k, v in data.items():
                if v is not None:
                    val = str(v).strip()
                    os.environ[k] = val
                    set_key(env_path, k, val)
                    if k.startswith("TG_BOT_TOKEN_") and val:
                        tokens.append(val)
            if tokens:
                all_toks = ",".join(tokens)
                os.environ["TG_BOT_TOKEN"] = all_toks
                os.environ["TG_BOT_TOKENS"] = all_toks
                set_key(env_path, "TG_BOT_TOKEN", all_toks)
                set_key(env_path, "TG_BOT_TOKENS", all_toks)
            if "TG_STORAGE_CHANNEL_ID" in data:
                ch = str(data["TG_STORAGE_CHANNEL_ID"]).strip()
                os.environ["TG_CHANNEL_ID"] = ch
                set_key(env_path, "TG_CHANNEL_ID", ch)
            self.send_json({'success': True, 'message': 'Đã lưu cấu hình nâng cao thành công!'})
        elif parsed.path == '/api/jobs/retry':
            job_id = data.get('job_id')
            if job_id:
                try:
                    conn = sqlite3.connect(DB_PATH)
                    conn.execute('UPDATE sync_jobs SET status = "pending", retry_count = retry_count + 1 WHERE id = ?', (job_id,))
                    conn.commit()
                    conn.close()
                    self.send_json({'success': True, 'message': f'Đã đưa job #{job_id} về trạng thái pending!'})
                except Exception as e:
                    self.send_json({'success': False, 'message': str(e)})
            else:
                self.send_json({'success': False, 'message': 'Thiếu job_id'})
        elif parsed.path == '/api/control':
            action = data.get('action')
            global _crawler_process, _log_buffer
            if action == 'start':
                if _crawler_process is None or _crawler_process.poll() is not None:
                    _log_buffer += "[🚀] Đang khởi động Crawler hết công suất (cào xong mới đồng bộ Web)...\n"
                    max_comics = os.getenv("CRAWLER_MAX_COMICS", "5000")
                    cmd = [sys.executable, "scripts/crawler/unified_crawl.py", "--max-comics", max_comics]
                    
                    def read_output():
                        global _log_buffer
                        for line in _crawler_process.stdout:
                            _log_buffer += line
                            if len(_log_buffer) > 40000:
                                _log_buffer = _log_buffer[-25000:]
                    import threading
                    env = os.environ.copy()
                    env["PYTHONIOENCODING"] = "utf-8"
                    env.setdefault("CRAWLER_DEFER_WEB_UPDATE", "1")
                    env.setdefault("CRAWLER_DEFER_WEB_UPDATE", "1")
                    _crawler_process = subprocess.Popen(
                        cmd, 
                        stdout=subprocess.PIPE, 
                        stderr=subprocess.STDOUT, 
                        text=True, 
                        encoding="utf-8", 
                        errors="replace",
                        env=env,
                        cwd=PROJECT_ROOT
                    )
                    threading.Thread(target=read_output, daemon=True).start()
                    self.send_json({'success': True, 'message': 'Đã khởi chạy crawler!'})
                else:
                    self.send_json({'success': False, 'message': 'Crawler đang chạy rồi!'})
            elif action == 'process-pending':
                if _crawler_process is None or _crawler_process.poll() is not None:
                    _log_buffer += "[⚡] Đang chạy chuyên cào các job đang pending...\n"
                    cmd = [sys.executable, "scripts/crawler/sync_manager.py", "--mode", "process-jobs"]
                    
                    def read_output():
                        global _log_buffer
                        for line in _crawler_process.stdout:
                            _log_buffer += line
                            if len(_log_buffer) > 40000:
                                _log_buffer = _log_buffer[-25000:]
                    import threading
                    env = os.environ.copy()
                    env["PYTHONIOENCODING"] = "utf-8"
                    env.setdefault("CRAWLER_DEFER_WEB_UPDATE", "1")
                    _crawler_process = subprocess.Popen(
                        cmd, 
                        stdout=subprocess.PIPE, 
                        stderr=subprocess.STDOUT, 
                        text=True, 
                        encoding="utf-8", 
                        errors="replace",
                        env=env,
                        cwd=PROJECT_ROOT
                    )
                    threading.Thread(target=read_output, daemon=True).start()
                    self.send_json({'success': True, 'message': 'Đã khởi chạy cào jobs pending!'})
                else:
                    self.send_json({'success': False, 'message': 'Crawler đang chạy rồi!'})
            elif action == 'stop':
                if _crawler_process is not None and _crawler_process.poll() is None:
                    _crawler_process.terminate()
                    _log_buffer += "[⏹️] Đã dừng crawler.\n"
                    self.send_json({'success': True, 'message': 'Đã dừng crawler.'})
                else:
                    self.send_json({'success': False, 'message': 'Không có crawler nào đang chạy.'})
        else:
            self.send_response(404)
            self.end_headers()

    def send_json(self, data):
        payload = json.dumps(data).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(payload)

def run_server():
    server = HTTPServer(('127.0.0.1', 8765), DashboardHandler)
    print("========================================================")
    print(" 🚀 VINAREADER ADVANCED LOCAL CONTROL CENTER ĐANG CHẠY:")
    print(" 👉 Mở trình duyệt truy cập: http://127.0.0.1:8765")
    print("========================================================")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nĐang tắt Web Dashboard...")

if __name__ == '__main__':
    run_server()
