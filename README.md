# Chương 02 · Truyền thông và định danh

**Khoa Công nghệ Thông tin 2**<br>
Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh<br>
**Học phần** INT1405 Hệ thống Phân tán<br>
**Sinh viên** Nguyễn Ngọc Duy · **Mã SV** N23DCCN015<br>
**Email trường** n23dccn015@student.ptithcm.edu.vn

## Lab 02 · Tra cứu dịch vụ Mini-DHT và gửi tin qua RPC

Chọn nhánh RPC của đề. Cài đặt client stub và server stub trao đổi thông điệp qua TCP. Dùng bảng finger của Chord để tra cứu tên dịch vụ, cập nhật địa chỉ khi IP thay đổi và gửi tin qua bản ghi dự phòng khi nút quản lý dừng. Ghi lại đường tra cứu và phản hồi RPC.

[Mã nguồn](Lab02/code/) · [Nhật ký chạy](Lab02/console_trace.txt) · [Bài tập và lời giải](B%C3%A0i%20T%E1%BA%ADp.docx)

<details>
<summary>Đề bài gốc và tiêu chí chấm · Nhóm 1, dòng 6 trong bảng giao bài</summary>

**Communication & Naming Lab (RPC / DNS)**<br>
Python / C / Linux CLI (dig, BIND)

Configure a basic RPC client-server stub or test DNS hierarchical zone and record resolution.

RPC stub or DNS zone config, query trace output, short verification summary.

- RPC Stub / DNS Zone Configuration (40%): Correctly configured RPC marshaling stub or DNS resource records (A, NS, CNAME).
- Resolution & Query Trace Verification (40%): Demonstrated iterative/recursive resolution or end-to-end RPC call trace.
- Short Lab Summary (20%): Concise explanation of naming/communication behavior observed.

</details>

Nội dung thực hành theo tài liệu Lecture 02, trang 38 của tệp PDF.

## Cài đặt và chạy

1. Cài Python 3.9 trở lên và kiểm tra bằng `python --version`. Chương trình dùng thư viện chuẩn của Python.
2. Mở PowerShell tại thư mục `lect02-htpt` và chạy `.\Lab02\run.bat`. Bạn cũng có thể nhấp đúp vào [run.bat](Lab02/run.bat) trong File Explorer.
3. Đọc kết quả trong cửa sổ lệnh. Khi kịch bản hoàn tất, nhấn phím bất kỳ để đóng cửa sổ.

Để chạy trực tiếp từ `lect02-htpt`, dùng lệnh sau.

```powershell
python -X utf8 -u .\Lab02\code\main.py
```

## Kết quả chạy

Sáu nút tạo vòng Chord 8 bit. Tên `chat-node-A` ánh xạ đến khóa 159. Client tra theo đường 8 → 150 → 211 và gọi `MESSAGE(text)`. Server trả `OK` trước và sau khi dịch vụ chuyển từ `127.0.0.1` sang `127.0.0.2`. Nếu hệ điều hành chỉ hỗ trợ một địa chỉ loopback, chương trình đổi cổng TCP.

Bản ghi nằm ở 211, 8 và 32. Khi 211 dừng, client lấy bản ghi từ nút 8 rồi gửi tin thành công. Đã kiểm tra định tuyến của cả 256 khóa từ 6 nút khởi đầu. Mô hình dùng danh sách nút cố định, mỗi bảng finger có 8 mục theo số bit của không gian định danh.

## Ảnh chụp màn hình

![Tra cứu dịch vụ và gửi tin sau khi đổi IP](screenshots/demo.png)
