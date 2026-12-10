import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal, init_db, Manga, Chapter, Category, Waifu

def seed_data():
    print("🌱 Initializing Database...")
    init_db()
    db = SessionLocal()

    if db.query(Manga).count() > 0:
        print("⚠️ Database already seeded. Skipping...")
        db.close()
        return

    print("📚 Creating Categories...")
    cat_names = ["Romance", "Action", "Fantasy", "Ecchi", "Manhua", "Isekai", "Comedy", "School Life"]
    categories = {}
    for name in cat_names:
        cat = Category(name=name, slug=name.lower().replace(" ", "-"))
        db.add(cat)
        categories[name] = cat
    db.commit()

    print("📖 Creating Manga & Chapters...")
    manga_samples = [
        {
            "title": "Cô Gái Nhà Bên Thích Trêu Chọc Tôi",
            "slug": "co-gai-nha-ben-thich-treu-choc-toi",
            "cover": "https://images.unsplash.com/photo-1578632767115-351597cf2477?w=500&auto=format&fit=crop&q=60",
            "views": "125.4K",
            "view_count_int": 125400,
            "rating": 4.9,
            "latest_chapter": "Chapter 45",
            "updated_at": "10 phút trước",
            "author": "Sakura VN",
            "description": "Câu chuyện tình cảm hài hước và ngọt ngào giữa cậu học sinh trung học và cô hàng xóm tinh nghịch luôn tìm cách trêu chọc cậu mỗi ngày.",
            "cats": ["Romance", "Slice of Life", "Ecchi"],
            "chapters": [
                {"title": "Chapter 45", "num": 45, "imgs": "https://images.unsplash.com/photo-1578632767115-351597cf2477?w=800,https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?w=800"},
                {"title": "Chapter 44", "num": 44, "imgs": "https://images.unsplash.com/photo-1534447677768-be436bb09401?w=800"}
            ]
        },
        {
            "title": "Nữ Tổng Giám Đốc Lạnh Lùng",
            "slug": "nu-tong-giam-doc-lanh-lung",
            "cover": "https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?w=500&auto=format&fit=crop&q=60",
            "views": "310.2K",
            "view_count_int": 310200,
            "rating": 4.8,
            "latest_chapter": "Chapter 112",
            "updated_at": "30 phút trước",
            "author": "Kim Dung Mới",
            "description": "Đứng trên đỉnh cao sự nghiệp thương trường nhưng cô ấy lại có một bí mật ngọt ngào chỉ thể hiện khi ở bên cạnh chàng thư ký riêng.",
            "cats": ["Manhua", "Action", "Romance"],
            "chapters": [
                {"title": "Chapter 112", "num": 112, "imgs": "https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?w=800,https://images.unsplash.com/photo-1578632767115-351597cf2477?w=800"}
            ]
        },
        {
            "title": "Học Viện Phù Hủy Tối Thượng",
            "slug": "hoc-vien-phu-huy-toi-thuong",
            "cover": "https://images.unsplash.com/photo-1534447677768-be436bb09401?w=500&auto=format&fit=crop&q=60",
            "views": "89.1K",
            "view_count_int": 89100,
            "rating": 4.7,
            "latest_chapter": "Chapter 28",
            "updated_at": "1 giờ trước",
            "author": "Merlin VN",
            "description": "Thế giới phép thuật kỳ bí nơi sức mạnh nguyên tố quyết định tất cả, và hành trình chinh phục ngọn tháp tối cao của các phù thủy tập sự.",
            "cats": ["Fantasy", "Magic", "School Life"],
            "chapters": [
                {"title": "Chapter 28", "num": 28, "imgs": "https://images.unsplash.com/photo-1534447677768-be436bb09401?w=800"}
            ]
        },
        {
            "title": "Thần Kiếm Sĩ Tái Sinh",
            "slug": "than-kiem-si-tai-sinh",
            "cover": "https://images.unsplash.com/photo-1607604276583-eef5d076aa5f?w=500&auto=format&fit=crop&q=60",
            "views": "520.8K",
            "view_count_int": 520800,
            "rating": 5.0,
            "latest_chapter": "Chapter 205",
            "updated_at": "2 giờ trước",
            "author": "SwordMaster",
            "description": "Kiếm sĩ mạnh nhất lịch sử tái sinh vào thân xác của một thiếu gia phế vật gia tộc lớn, bắt đầu con đường trả thù và thống trị.",
            "cats": ["Action", "Adventure", "Reincarnation"],
            "chapters": [
                {"title": "Chapter 205", "num": 205, "imgs": "https://images.unsplash.com/photo-1607604276583-eef5d076aa5f?w=800"}
            ]
        },
        {
            "title": "Bí Mật Phòng Trà Sữa",
            "slug": "bi-mat-phong-tra-sua",
            "cover": "https://images.unsplash.com/photo-1541701494587-cb58502866ab?w=500&auto=format&fit=crop&q=60",
            "views": "94.3K",
            "view_count_int": 94300,
            "rating": 4.9,
            "latest_chapter": "Chapter 15",
            "updated_at": "3 giờ trước",
            "author": "Boba Lover",
            "description": "Quán trà sữa nhỏ cuối phố có những vị khách vô cùng đặc biệt và những câu chuyện tình lãng mạn diễn ra mỗi tối.",
            "cats": ["Romance", "Comedy"],
            "chapters": [
                {"title": "Chapter 15", "num": 15, "imgs": "https://images.unsplash.com/photo-1541701494587-cb58502866ab?w=800"}
            ]
        },
        {
            "title": "Chuyển Sinh Thành Ác Ma Vương",
            "slug": "chuyen-sinh-thanh-ac-ma-vuong",
            "cover": "https://images.unsplash.com/photo-1563089145-599997674d42?w=500&auto=format&fit=crop&q=60",
            "views": "215.6K",
            "view_count_int": 215600,
            "rating": 4.6,
            "latest_chapter": "Chapter 67",
            "updated_at": "4 giờ trước",
            "author": "Demon Lord",
            "description": "Bắt đầu cuộc sống mới ở dị giới với tư cách là Chúa Tể Bóng Tối sở hữu sức mạnh vô song.",
            "cats": ["Isekai", "Fantasy", "Action"],
            "chapters": [
                {"title": "Chapter 67", "num": 67, "imgs": "https://images.unsplash.com/photo-1563089145-599997674d42?w=800"}
            ]
        }
    ]

    for data in manga_samples:
        manga = Manga(
            title=data["title"],
            slug=data["slug"],
            cover=data["cover"],
            views=data["views"],
            view_count_int=data["view_count_int"],
            rating=data["rating"],
            latest_chapter=data["latest_chapter"],
            updated_at=data["updated_at"],
            author=data["author"],
            description=data["description"]
        )
        for cat_name in data["cats"]:
            if cat_name in categories:
                manga.categories.append(categories[cat_name])

        for ch_data in data["chapters"]:
            chapter = Chapter(
                title=ch_data["title"],
                chapter_number=ch_data["num"],
                images=ch_data["imgs"]
            )
            manga.chapters.append(chapter)

        db.add(manga)
    db.commit()

    print("✨ Creating Waifus...")
    waifu_samples = [
        {"name": "Rem - Maid Siêu Cấp", "rarity": "SSR", "img": "https://images.unsplash.com/photo-1578632767115-351597cf2477?w=500"},
        {"name": "Asuna - Hỏa Kiếm Sĩ", "rarity": "SSR", "img": "https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?w=500"},
        {"name": "Zero Two - Darling", "rarity": "SSR", "img": "https://images.unsplash.com/photo-1534447677768-be436bb09401?w=500"},
        {"name": "Hatsune Miku - Diva", "rarity": "SR", "img": "https://images.unsplash.com/photo-1607604276583-eef5d076aa5f?w=500"},
        {"name": "Nezuko - Quỷ Nhỏ", "rarity": "SR", "img": "https://images.unsplash.com/photo-1541701494587-cb58502866ab?w=500"},
    ]
    for w in waifu_samples:
        waifu = Waifu(name=w["name"], rarity=w["rarity"], image_url=w["img"])
        db.add(waifu)
    db.commit()

    db.close()
    print("✅ Database seeding completed successfully!")

if __name__ == "__main__":
    seed_data()
