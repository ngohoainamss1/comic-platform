import json
import os
import re

def slugify(text):
    text = text.lower()
    text = re.sub(r'[àáảãạăằắẳẵặâầấẩẫậ]', 'a', text)
    text = re.sub(r'[èéẻẽẹêềếểễệ]', 'e', text)
    text = re.sub(r'[ìíỉĩị]', 'i', text)
    text = re.sub(r'[òóỏõọôồốổỗộơờớởỡợ]', 'o', text)
    text = re.sub(r'[ùúủũụưừứửữự]', 'u', text)
    text = re.sub(r'[ỳýỷỹỵ]', 'y', text)
    text = re.sub(r'[đ]', 'd', text)
    text = re.sub(r'[^a-z0-9\s-]', '', text)
    return re.sub(r'[\s-]+', '-', text).strip('-')

def load_manifest(path="database/sample_manifest.json"):
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def generate_sql(manifest):
    if not manifest or not manifest.get("license_verified"):
        return []
    
    statements = ["-- Secure Manifest Importer Migration"]
    for s in manifest.get("series", []):
        title = s.get("title").replace("'", "''")
        author = s.get("author", "").replace("'", "''")
        summary = s.get("summary", "").replace("'", "''")
        status = "ongoing" if s.get("status") == "Đang ra" else "completed"
        slug = slugify(s.get("title"))
        source_id = manifest.get("source_id")
        ext_id = s.get("source_series_id")
        
        series_sql = f"""
        INSERT OR IGNORE INTO series (source_id, external_id, slug, title, author_name, summary, status)
        VALUES ('{source_id}', '{ext_id}', '{slug}', '{title}', '{author}', '{summary}', '{status}');
        """
        statements.append(series_sql.strip())
        
        for ch in s.get("chapters", []):
            seq = ch.get("chapter_number", 1)
            ch_title = ch.get("title", "").replace("'", "''")
            ch_id = ch.get("source_chapter_id")
            pages = ch.get("pages", 1)
            
            ch_sql = f"""
            INSERT OR IGNORE INTO chapters (series_id, source_chapter_id, sequence_no, title, page_count, status)
            SELECT id, '{ch_id}', {seq}, '{ch_title}', {pages}, 'published'
            FROM series WHERE slug = '{slug}';
            """
            statements.append(ch_sql.strip())
            
    return statements

if __name__ == "__main__":
    manifest = load_manifest()
    if manifest:
        sqls = generate_sql(manifest)
        out_path = "database/migrations/0004_imported_feed.sql"
        with open(out_path, "w", encoding="utf-8") as f:
            f.write("\n\n".join(sqls) + "\n")
        print(f"Successfully generated migration file at {out_path}.")
