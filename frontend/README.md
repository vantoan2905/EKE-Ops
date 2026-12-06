# EKE Ops — frontend demo

Ứng dụng frontend độc lập dùng React, TypeScript, Vite, Tailwind CSS và component theo shadcn/ui. Giao diện chat tham khảo [shadcn chatbot template](https://github.com/shadcn-ui/chatbot-template) (MIT); màn hình đăng nhập tham khảo [shadcn login blocks](https://ui.shadcn.com/blocks/login).

## Chạy cục bộ

Cần Node.js 20.19+ hoặc 22.12+ và npm.

```bash
cd frontend
npm install
npm run dev
```

Mở địa chỉ Vite in ra (mặc định http://127.0.0.1:5173). Không cần backend, cấu hình API hoặc khóa truy cập.

```bash
npm run test
npm run build
npm run preview
```

## Chế độ demo

Đăng ký demo bằng email, sau đó đặt tên và chọn vai trò; đăng nhập lại bằng cùng email trên trình duyệt đó. Email chỉ dùng để tìm tài khoản demo cục bộ, không được xác thực. Ô mật khẩu chỉ để thử giao diện, không được lưu hay kiểm tra. Không sử dụng dữ liệu thật. Hội thoại và tên được lưu trong `localStorage`; đăng xuất kết thúc phiên nhưng giữ lịch sử trên thiết bị. Xóa dữ liệu trang trong trình duyệt để xóa lịch sử. Câu trả lời được dựng sẵn tại `src/lib/demo.ts`, không kết nối LLM hoặc tài liệu thật. Đây không phải xác thực hay lưu trữ phù hợp cho production. Phông chữ tải từ Google Fonts khi có mạng; ứng dụng dùng phông hệ thống khi ngoại tuyến.

## Công việc và phê duyệt demo

Chọn **Quản lý công việc** trên thanh điều hướng để tạo, đổi trạng thái hoặc xóa công việc; thử duyệt/từ chối các yêu cầu mẫu và xem thông báo phát sinh. Dữ liệu được lưu trong `localStorage`, dùng chung trên trình duyệt và không đồng bộ với backend. Đây không phải hệ thống phân quyền, thông báo hay phê duyệt thực tế.
