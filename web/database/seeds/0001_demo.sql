INSERT INTO tags (slug, name, description) VALUES
  ('fantasy', 'Fantasy', 'Thế giới giả tưởng và hành trình khám phá.'),
  ('slice-of-life', 'Đời thường', 'Những câu chuyện gần gũi hằng ngày.'),
  ('mystery', 'Bí ẩn', 'Manh mối, bí mật và điều chưa được giải đáp.')
ON CONFLICT (slug) DO NOTHING;

INSERT INTO series (id, slug, title, author_name, summary, status, cover_key, cover_version, published_at) VALUES
  (1, 'thanh-pho-duoi-vet-sao', 'Thành phố dưới vệt sao', 'Minh An', 'Một người giao thư trẻ đi tìm nguồn gốc của các bức thư rơi từ bầu trời đêm.', 'ongoing', 'covers/thanh-pho-duoi-vet-sao.webp', 'v1', '2026-11-01T00:00:00Z'),
  (2, 'ga-cuoi-mua-ha', 'Ga cuối mùa hạ', 'Nhi Lam', 'Một ga tàu nhỏ, những hành khách lạ và mùa hạ không muốn khép lại.', 'completed', 'covers/ga-cuoi-mua-ha.webp', 'v1', '2026-10-28T00:00:00Z'),
  (3, 'thu-vien-khong-co-cua', 'Thư viện không có cửa', 'Hạo Khang', 'Mỗi cuốn sách ở đây đều mở ra một nơi chưa từng tồn tại trên bản đồ.', 'ongoing', 'covers/thu-vien-khong-co-cua.webp', 'v1', '2026-10-24T00:00:00Z')
ON CONFLICT (slug) DO NOTHING;

INSERT INTO series_tags (series_id, tag_id)
SELECT 1, id FROM tags WHERE slug = 'fantasy'
ON CONFLICT DO NOTHING;
INSERT INTO series_tags (series_id, tag_id)
SELECT 2, id FROM tags WHERE slug = 'slice-of-life'
ON CONFLICT DO NOTHING;
INSERT INTO series_tags (series_id, tag_id)
SELECT 3, id FROM tags WHERE slug = 'mystery'
ON CONFLICT DO NOTHING;

INSERT INTO chapters (series_id, sequence_no, title, manifest_key, asset_checksum, page_count, published_at) VALUES
  (1, 1, 'Bức thư đầu tiên', 'manifests/thanh-pho-duoi-vet-sao/001.json', 'demo-001', 3, '2026-11-01T00:00:00Z'),
  (1, 2, 'Vệt sáng trên mái nhà', 'manifests/thanh-pho-duoi-vet-sao/002.json', 'demo-002', 3, '2026-11-02T00:00:00Z'),
  (2, 1, 'Lịch tàu cũ', 'manifests/ga-cuoi-mua-ha/001.json', 'demo-003', 3, '2026-10-28T00:00:00Z')
ON CONFLICT (series_id, sequence_no, language_code) DO NOTHING;
