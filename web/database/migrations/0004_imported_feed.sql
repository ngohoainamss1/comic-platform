-- Secure Manifest Importer Migration

INSERT OR IGNORE INTO series (source_id, external_id, slug, title, author_name, summary, status)
        VALUES ('authorized-partner-feed-v1', 'ext-101', 'hanh-tinh-co-doc', 'Hành tinh cô độc', 'Gia Huy', 'Cuộc phiêu lưu tìm kiếm sự sống trên hành tinh xa xôi.', 'ongoing');

INSERT OR IGNORE INTO chapters (series_id, source_chapter_id, sequence_no, title, page_count, status)
            SELECT id, 'ch-1', 1, 'Khởi hành', 8, 'published'
            FROM series WHERE slug = 'hanh-tinh-co-doc';

INSERT OR IGNORE INTO chapters (series_id, source_chapter_id, sequence_no, title, page_count, status)
            SELECT id, 'ch-2', 2, 'Bão bụi', 8, 'published'
            FROM series WHERE slug = 'hanh-tinh-co-doc';
