# scripts/clean_db_banners.py
import sqlite3
import json

def clean_database():
    conn = sqlite3.connect('comic.db')
    c = conn.cursor()
    rows = c.execute('SELECT id, pages_json FROM chapters').fetchall()
    updated_count = 0
    
    for cid, pjson in rows:
        try:
            pages = json.loads(pjson)
            if not pages or len(pages) <= 2:
                continue
            
            changed = False
            # Check first page (header banner)
            if pages[0][3] < 450: # height < 450
                pages.pop(0)
                changed = True
                
            # Check last page (footer banner)
            if pages and pages[-1][3] < 450:
                pages.pop()
                changed = True
                
            if changed:
                new_pjson = json.dumps(pages, separators=(',', ':'), ensure_ascii=False)
                c.execute('UPDATE chapters SET pages_json = ? WHERE id = ?', (new_pjson, cid))
                updated_count += 1
        except Exception as e:
            continue
            
    conn.commit()
    conn.close()
    print(f"Successfully cleaned banner pages from {updated_count} chapters.")

if __name__ == '__main__':
    clean_database()
