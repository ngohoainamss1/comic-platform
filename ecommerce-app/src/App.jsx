import React, { useState } from 'react';
import { ShoppingBag, Search, Menu, X, Heart, Star, Trash2, Plus, Minus, ArrowRight, ShieldCheck, Truck, RefreshCw } from 'lucide-react';

const PRODUCTS = [
  { id: 1, name: "Áo Thun Oversize Minimalist", price: 350000, category: "Áo", image: "https://images.unsplash.com/photo-1521572267360-ee0c2909d518?w=600&auto=format&fit=crop&q=80", rating: 4.8, reviews: 120 },
  { id: 2, name: "Áo Sơ Mi Oxford Nam Nữ", price: 450000, category: "Áo", image: "https://images.unsplash.com/photo-1602810318383-e386cc2a3ccf?w=600&auto=format&fit=crop&q=80", rating: 4.9, reviews: 95 },
  { id: 3, name: "Quần Jean Straight Fit Cổ Điển", price: 680000, category: "Quần", image: "https://images.unsplash.com/photo-1542272604-787c96355d53?w=600&auto=format&fit=crop&q=80", rating: 4.7, reviews: 210 },
  { id: 4, name: "Áo Khoác Bomber Jacket", price: 890000, category: "Áo khoác", image: "https://images.unsplash.com/photo-1551028719-00167b16eac5?w=600&auto=format&fit=crop&q=80", rating: 4.9, reviews: 150 },
  { id: 5, name: "Quần Jogger Thể Thao Nam Nữ", price: 420000, category: "Quần", image: "https://images.unsplash.com/photo-1552902865-b72c031ac5ea?w=600&auto=format&fit=crop&q=80", rating: 4.6, reviews: 88 },
  { id: 6, name: "Váy Midi 2 Dây Dạo Phố", price: 550000, category: "Váy", image: "https://images.unsplash.com/photo-1539109136881-3be0616acf4b?w=600&auto=format&fit=crop&q=80", rating: 4.8, reviews: 140 },
  { id: 7, name: "Áo Hoodie Local Brand", price: 650000, category: "Áo khoác", image: "https://images.unsplash.com/photo-1556905055-8f358a7a47b2?w=600&auto=format&fit=crop&q=80", rating: 4.9, reviews: 310 },
  { id: 8, name: "Quần Short Kaki Casual", price: 320000, category: "Quần", image: "https://images.unsplash.com/photo-1591195853828-11db59a44f6b?w=600&auto=format&fit=crop&q=80", rating: 4.5, reviews: 64 },
];

export default function App() {
  const [selectedCategory, setSelectedCategory] = useState("Tất cả");
  const [searchQuery, setSearchQuery] = useState("");
  const [cart, setCart] = useState([]);
  const [isCartOpen, setIsCartOpen] = useState(false);
  const [wishlist, setWishlist] = useState([]);
  const [checkoutSuccess, setCheckoutSuccess] = useState(false);

  const categories = ["Tất cả", "Áo", "Quần", "Áo khoác", "Váy"];

  const filteredProducts = PRODUCTS.filter(p => {
    const matchesCategory = selectedCategory === "Tất cả" || p.category === selectedCategory;
    const matchesSearch = p.name.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesCategory && matchesSearch;
  });

  const addToCart = (product) => {
    setCart(prev => {
      const existing = prev.find(item => item.id === product.id);
      if (existing) {
        return prev.map(item => item.id === product.id ? { ...item, quantity: item.quantity + 1 } : item);
      }
      return [...prev, { ...product, quantity: 1 }];
    });
    setIsCartOpen(true);
  };

  const updateQuantity = (id, delta) => {
    setCart(prev => prev.map(item => {
      if (item.id === id) {
        const newQty = item.quantity + delta;
        return newQty > 0 ? { ...item, quantity: newQty } : null;
      }
      return item;
    }).filter(Boolean));
  };

  const removeFromCart = (id) => {
    setCart(prev => prev.filter(item => item.id !== id));
  };

  const toggleWishlist = (id) => {
    setWishlist(prev => prev.includes(id) ? prev.filter(item => item !== id) : [...prev, id]);
  };

  const totalPrice = cart.reduce((sum, item) => sum + item.price * item.quantity, 0);

  const handleCheckout = () => {
    setCheckoutSuccess(true);
    setCart([]);
    setTimeout(() => setCheckoutSuccess(false), 5000);
  };

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      {/* Top Bar */}
      <div className="bg-black text-white text-xs py-2 text-center">
        🔥 Miễn phí vận chuyển cho đơn hàng từ 500.000₫ | Đổi trả trong 30 ngày
      </div>

      {/* Navbar */}
      <nav className="bg-white sticky top-0 z-40 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-20 flex items-center justify-between">
          <div className="flex items-center gap-8">
            <span className="text-2xl font-black tracking-wider text-black">LOKI <span className="text-blue-600">STORE</span></span>
            <div className="hidden md:flex items-center gap-6 font-medium text-sm text-gray-600">
              {categories.map(cat => (
                <button
                  key={cat}
                  onClick={() => setSelectedCategory(cat)}
                  className={`hover:text-black transition ${selectedCategory === cat ? 'text-black font-bold border-b-2 border-black pb-1' : ''}`}
                >
                  {cat}
                </button>
              ))}
            </div>
          </div>

          <div className="flex items-center gap-4">
            <div className="relative hidden sm:block">
              <Search className="absolute left-3 top-2.5 text-gray-400 w-4 h-4" />
              <input
                type="text"
                placeholder="Tìm kiếm sản phẩm..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-9 pr-4 py-2 bg-gray-100 rounded-full text-sm focus:outline-none focus:ring-2 focus:ring-black w-60"
              />
            </div>

            <button onClick={() => setIsCartOpen(true)} className="relative p-2 hover:bg-gray-100 rounded-full transition">
              <ShoppingBag className="w-6 h-6" />
              {cart.length > 0 && (
                <span className="absolute top-0 right-0 bg-blue-600 text-white text-xs w-5 h-5 rounded-full flex items-center justify-center font-bold">
                  {cart.reduce((sum, item) => sum + item.quantity, 0)}
                </span>
              )}
            </button>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <div className="bg-gray-900 text-white py-20 px-4 sm:px-6 lg:px-8 relative overflow-hidden">
        <div className="max-w-7xl mx-auto relative z-10 flex flex-col items-start gap-4">
          <span className="bg-blue-600 text-xs font-bold px-3 py-1 rounded-full uppercase tracking-widest">Bộ Sưu Tập Mới 2026</span>
          <h1 className="text-4xl sm:text-6xl font-black tracking-tight max-w-2xl">PHONG CÁCH TỐI GIẢN & ĐẲNG CẤP</h1>
          <p className="text-gray-400 max-w-lg text-lg">Khám phá các thiết kế thời trang cao cấp được tối ưu hóa cho sự thoải mái và tự tin mỗi ngày.</p>
          <button onClick={() => window.scrollTo({ top: 600, behavior: 'smooth' })} className="mt-4 bg-white text-black font-bold px-8 py-3 rounded-full hover:bg-gray-100 transition flex items-center gap-2">
            Khám phá ngay <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Features Banner */}
      <div className="bg-white border-b py-6">
        <div className="max-w-7xl mx-auto px-4 grid grid-cols-1 md:grid-cols-3 gap-6 text-center">
          <div className="flex items-center justify-center gap-3">
            <Truck className="w-8 h-8 text-blue-600" />
            <div className="text-left"><h4 className="font-bold text-sm">Giao Hàng Nhanh</h4><p className="text-xs text-gray-500">Miễn phí đơn từ 500k</p></div>
          </div>
          <div className="flex items-center justify-center gap-3">
            <RefreshCw className="w-8 h-8 text-blue-600" />
            <div className="text-left"><h4 className="font-bold text-sm">Đổi Trả Dễ Dàng</h4><p className="text-xs text-gray-500">Trong vòng 30 ngày</p></div>
          </div>
          <div className="flex items-center justify-center gap-3">
            <ShieldCheck className="w-8 h-8 text-blue-600" />
            <div className="text-left"><h4 className="font-bold text-sm">Thanh Toán An Toàn</h4><p className="text-xs text-gray-500">Bảo mật 100%</p></div>
          </div>
        </div>
      </div>

      {/* Main Products Grid */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 flex-1 w-full">
        <div className="flex justify-between items-center mb-8">
          <h2 className="text-2xl font-black tracking-tight">{selectedCategory} ({filteredProducts.length})</h2>
          <div className="flex gap-2">
            {categories.map(cat => (
              <button
                key={cat}
                onClick={() => setSelectedCategory(cat)}
                className={`px-4 py-2 rounded-full text-xs font-bold transition sm:hidden ${selectedCategory === cat ? 'bg-black text-white' : 'bg-gray-200 text-gray-700'}`}
              >
                {cat}
              </button>
            ))}
          </div>
        </div>

        {filteredProducts.length === 0 ? (
          <div className="text-center py-20 text-gray-500">Không tìm thấy sản phẩm phù hợp.</div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-8">
            {filteredProducts.map(product => (
              <div key={product.id} className="bg-white rounded-2xl overflow-hidden shadow-sm hover:shadow-xl transition group flex flex-col">
                <div className="relative aspect-[3/4] overflow-hidden bg-gray-100">
                  <img src={product.image} alt={product.name} className="w-full h-full object-cover group-hover:scale-105 transition duration-500" />
                  <button onClick={() => toggleWishlist(product.id)} className="absolute top-3 right-3 p-2 bg-white/80 backdrop-blur rounded-full hover:bg-white transition">
                    <Heart className={`w-5 h-5 ${wishlist.includes(product.id) ? 'fill-red-500 text-red-500' : 'text-gray-700'}`} />
                  </button>
                  <span className="absolute bottom-3 left-3 bg-black/60 backdrop-blur text-white text-[10px] font-bold px-2.5 py-1 rounded-full uppercase">
                    {product.category}
                  </span>
                </div>
                <div className="p-5 flex flex-col flex-1">
                  <div className="flex items-center gap-1 text-xs text-amber-500 font-bold mb-1">
                    <Star className="w-3.5 h-3.5 fill-amber-500" /> {product.rating} <span className="text-gray-400 font-normal">({product.reviews})</span>
                  </div>
                  <h3 className="font-bold text-sm mb-2 line-clamp-1">{product.name}</h3>
                  <div className="mt-auto flex items-center justify-between pt-2">
                    <span className="font-black text-lg text-blue-600">{product.price.toLocaleString('vi-VN')}₫</span>
                    <button onClick={() => addToCart(product)} className="bg-black text-white px-4 py-2 rounded-xl text-xs font-bold hover:bg-blue-600 transition">
                      Thêm vào giỏ
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </main>

      {/* Cart Drawer */}
      {isCartOpen && (
        <div className="fixed inset-0 z-50 overflow-hidden">
          <div onClick={() => setIsCartOpen(false)} className="absolute inset-0 bg-black/50 backdrop-blur-sm transition-opacity" />
          <div className="absolute inset-y-0 right-0 max-w-full flex pl-10">
            <div className="w-screen max-w-md bg-white shadow-2xl flex flex-col">
              <div className="p-6 border-b flex items-center justify-between">
                <h2 className="text-lg font-black flex items-center gap-2"><ShoppingBag className="w-5 h-5" /> Giỏ Hàng Của Bạn ({cart.reduce((s, i) => s + i.quantity, 0)})</h2>
                <button onClick={() => setIsCartOpen(false)} className="p-2 hover:bg-gray-100 rounded-full"><X className="w-5 h-5" /></button>
              </div>

              <div className="flex-1 overflow-y-auto p-6 space-y-4">
                {checkoutSuccess && (
                  <div className="bg-green-50 border border-green-200 text-green-700 p-4 rounded-xl text-sm font-bold text-center">
                    🎉 Đặt hàng thành công! Cảm ơn bạn đã ủng hộ Loki Store.
                  </div>
                )}
                {cart.length === 0 ? (
                  <div className="text-center py-20 text-gray-400">Giỏ hàng của bạn đang trống.</div>
                ) : (
                  cart.map(item => (
                    <div key={item.id} className="flex gap-4 items-center bg-gray-50 p-3 rounded-2xl">
                      <img src={item.image} alt={item.name} className="w-16 h-16 object-cover rounded-xl" />
                      <div className="flex-1">
                        <h4 className="font-bold text-sm line-clamp-1">{item.name}</h4>
                        <p className="text-blue-600 font-bold text-xs mt-1">{item.price.toLocaleString('vi-VN')}₫</p>
                        <div className="flex items-center gap-3 mt-2">
                          <button onClick={() => updateQuantity(item.id, -1)} className="p-1 bg-white rounded-md shadow-sm hover:bg-gray-100"><Minus className="w-3 h-3" /></button>
                          <span className="text-xs font-bold">{item.quantity}</span>
                          <button onClick={() => updateQuantity(item.id, 1)} className="p-1 bg-white rounded-md shadow-sm hover:bg-gray-100"><Plus className="w-3 h-3" /></button>
                        </div>
                      </div>
                      <button onClick={() => removeFromCart(item.id)} className="p-2 text-gray-400 hover:text-red-500"><Trash2 className="w-4 h-4" /></button>
                    </div>
                  ))
                )}
              </div>

              {cart.length > 0 && (
                <div className="p-6 border-t bg-gray-50 space-y-4">
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-500">Tạm tính:</span>
                    <span className="font-black text-lg">{totalPrice.toLocaleString('vi-VN')}₫</span>
                  </div>
                  <button onClick={handleCheckout} className="w-full bg-blue-600 text-white font-bold py-4 rounded-2xl hover:bg-blue-700 transition shadow-lg shadow-blue-600/30">
                    Thanh Toán Ngay
                  </button>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Footer */}
      <footer className="bg-black text-white py-12 px-4 mt-auto">
        <div className="max-w-7xl mx-auto grid grid-cols-1 md:grid-cols-4 gap-8 text-sm">
          <div>
            <h3 className="text-lg font-black mb-4">LOKI STORE</h3>
            <p className="text-gray-400 text-xs">Thương hiệu thời trang tối giản, mang lại sự tự tin và thoải mái cho mọi phong cách sống.</p>
          </div>
          <div>
            <h4 className="font-bold mb-3">Hỗ Trợ Khách Hàng</h4>
            <ul className="space-y-2 text-xs text-gray-400">
              <li>Chính sách đổi trả</li>
              <li>Hướng dẫn chọn size</li>
              <li>Chính sách bảo mật</li>
            </ul>
          </div>
          <div>
            <h4 className="font-bold mb-3">Về Chúng Tôi</h4>
            <ul className="space-y-2 text-xs text-gray-400">
              <li>Câu chuyện thương hiệu</li>
              <li>Hệ thống cửa hàng</li>
              <li>Tuyển dụng</li>
            </ul>
          </div>
          <div>
            <h4 className="font-bold mb-3">Đăng Ký Nhận Tin</h4>
            <p className="text-xs text-gray-400 mb-3">Nhận thông tin về bộ sưu tập mới và ưu đãi độc quyền.</p>
            <div className="flex">
              <input type="email" placeholder="Email của bạn..." className="bg-gray-800 px-4 py-2 rounded-l-xl text-xs w-full outline-none text-white" />
              <button className="bg-blue-600 px-4 py-2 rounded-r-xl text-xs font-bold hover:bg-blue-700">Đăng ký</button>
            </div>
          </div>
        </div>
        <div className="max-w-7xl mx-auto border-t border-gray-800 mt-8 pt-8 text-center text-xs text-gray-500">
          © 2026 Loki Store. All rights reserved. Powered by Cognitive Mesh Ultimate.
        </div>
      </footer>
    </div>
  );
}
