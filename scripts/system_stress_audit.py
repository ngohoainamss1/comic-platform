import os
import time
import httpx
import libsql_client
from dotenv import load_dotenv

load_dotenv(r"C:\Users\Loki\Desktop\sub-agent\project\comic-platform\.env")

TURSO_URL = os.getenv("TURSO_DATABASE_URL", "").replace("libsql://", "https://")
TURSO_TOKEN = os.getenv("TURSO_AUTH_TOKEN", "")
API_BASE = "https://comic-worker.namdzsv08.workers.dev"
WEB_URL = "https://comic-platform-3k0.pages.dev"

print("=" * 60)
print("🔍 CHẠY AUDIT VÀ KIỂM TRA HỆ THỐNG SAU KHI TỐI ƯU")
print("=" * 60)

results = {"db": {}, "api": {}, "web": {}}

# 1. Database Integrity Audit
try:
    db = libsql_client.create_client_sync(url=TURSO_URL, auth_token=TURSO_TOKEN)
    t0 = time.time()
    comics_res = db.execute("SELECT COUNT(*) FROM comics")
    chapters_res = db.execute("SELECT COUNT(*) FROM chapters")
    translators_res = db.execute("SELECT COUNT(*) FROM translators")
    authors_res = db.execute("SELECT COUNT(*) FROM authors")
    genres_res = db.execute("SELECT COUNT(*) FROM genres")
    db_time = (time.time() - t0) * 1000

    results["db"] = {
        "status": "OK",
        "latency_ms": round(db_time, 2),
        "comics": comics_res.rows[0][0],
        "chapters": chapters_res.rows[0][0],
        "translators": translators_res.rows[0][0],
        "authors": authors_res.rows[0][0],
        "genres": genres_res.rows[0][0],
    }
    db.close()
    print(f" [DB OK] Turso SQLite phản hồi trong {db_time:.2f}ms | Comics: {results['db']['comics']} | Chapters: {results['db']['chapters']} | Translators: {results['db']['translators']}")
except Exception as e:
    results["db"] = {"status": "ERROR", "message": str(e)}
    print(f" [DB ERROR] {e}")

# 2. Worker Endpoints & Root SEO Audit
endpoints = [
    "/api/comics?limit=5",
    "/api/genres",
    "/api/spotlights",
    "/api/leaderboard/manga?period=daily",
    "/api/leaderboard/translator?period=daily",
    "/sitemap.xml",
    "/robots.txt"
]

client = httpx.Client(timeout=15.0, follow_redirects=True)
for ep in endpoints:
    url = API_BASE + ep
    try:
        t0 = time.time()
        res = client.get(url)
        lat = (time.time() - t0) * 1000
        ok = res.status_code == 200
        results["api"][ep] = {"status_code": res.status_code, "latency_ms": round(lat, 2), "ok": ok}
        print(f" [API {res.status_code}] {ep} - {lat:.2f}ms")
    except Exception as err:
        results["api"][ep] = {"status_code": 0, "error": str(err), "ok": False}
        print(f" [API ERROR] {ep} - {err}")

# 3. Frontend Deployment Audit
try:
    t0 = time.time()
    web_res = client.get(WEB_URL)
    web_lat = (time.time() - t0) * 1000
    results["web"] = {
        "url": WEB_URL,
        "status_code": web_res.status_code,
        "latency_ms": round(web_lat, 2),
        "ok": web_res.status_code == 200,
        "content_length": len(web_res.content)
    }
    print(f" [WEB {web_res.status_code}] {WEB_URL} - {web_lat:.2f}ms (Size: {len(web_res.content)} bytes)")
except Exception as err:
    results["web"] = {"status_code": 0, "error": str(err), "ok": False}
    print(f" [WEB ERROR] {WEB_URL} - {err}")

client.close()
print("=" * 60)
print("AUDIT HOÀN TẤT THÀNH CÔNG.")
print("=" * 60)
