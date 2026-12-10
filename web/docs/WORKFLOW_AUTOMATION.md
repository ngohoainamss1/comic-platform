# Tự động hóa Toàn bộ Quy trình Spec-Driven Development (Master Pipeline)

Để đơn giản hóa tối đa, bạn chỉ cần ra lệnh cho tôi:
> **"Chạy toàn bộ spec cho tính năng [Tên tính năng]"**

Ngay lập tức, hệ thống sẽ tự động thực thi tuần tự **6 giai đoạn chuẩn của Spec Kit**:
1. **Constitution Check**: Đối chiếu nguyên tắc chất lượng code, kiểm thử và bảo mật.
2. **Specification**: Xây dựng đặc tả chi tiết.
3. **Technical Plan**: Lập kế hoạch kiến trúc (Frontend, Backend, Database D1, R2).
4. **Task Breakdown**: Phân rã thành các task thực thi.
5. **Implementation**: Tự động viết và cập nhật code.
6. **Convergence**: Kiểm tra hội tụ và hoàn tất.

Bạn cũng có thể chạy kịch bản tự động hóa trực tiếp qua terminal:
```bash
python .specify/scripts/run_all_specs.py "Mô tả tính năng của bạn"
```
