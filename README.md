# Chương 02 · Truyền thông và định danh

**Khoa Công nghệ Thông tin 2**<br>
Học viện Công nghệ Bưu chính Viễn thông - Thành phố Hồ Chí Minh<br>
**Học phần** INT1405 Hệ thống Phân tán<br>
**Sinh viên** Nguyễn Ngọc Duy · **Mã SV** N23DCCN015<br>
**Email trường** n23dccn015@student.ptithcm.edu.vn

## Lab 02 · Tra cứu dịch vụ Mini-DHT và gửi tin qua RPC

Chọn nhánh RPC của đề. Cài đặt client stub và server stub trao đổi thông điệp qua TCP. Dùng bảng finger của Chord để tra cứu tên dịch vụ, cập nhật địa chỉ khi IP thay đổi và gửi tin qua bản ghi dự phòng khi nút quản lý dừng. Ghi lại đường tra cứu và phản hồi RPC.

[Mã nguồn](Lab02/code/) · [Nhật ký chạy](Lab02/console_trace.txt) · [Bài tập và lời giải](B%C3%A0i%20T%E1%BA%ADp.pdf)

## Cài đặt và chạy

1. Cài Python 3.9 trở lên và kiểm tra bằng `python --version`. Chương trình dùng thư viện chuẩn của Python.
2. Mở PowerShell tại thư mục `lect02-htpt` và chạy `.\Lab02\run.bat`. Bạn cũng có thể nhấp đúp vào [run.bat](Lab02/run.bat) trong File Explorer.
3. Khi kịch bản kết thúc, nhấn phím bất kỳ để đóng cửa sổ.

### Giải thích lệnh chạy

`run.bat` gọi `code\main.py` để khởi động sáu nút DHT và một dịch vụ nhận tin qua TCP. Client dùng tên `chat-node-A` để tìm địa chỉ trước mỗi lần gọi RPC `MESSAGE(text)`.

### Chạy trực tiếp bằng Python

```powershell
python -X utf8 -u .\Lab02\code\main.py
```

Cờ `-X utf8` bật chế độ UTF-8 và `-u` hiển thị log ngay khi chương trình ghi ra.

## Tình huống demo

1. **Tra cứu lần đầu.** Xem bảng finger của nút 8, sau đó tìm dòng `Key=159` và đường đi 8 → 150 → 211. Kiểm tra phản hồi `"status": "OK"` của dịch vụ.
2. **Đổi địa chỉ dịch vụ.** So sánh hai dòng `Cu` và `Moi`. Client tra lại cùng tên và gửi tin đến địa chỉ mới. Nếu máy chỉ hỗ trợ một địa chỉ loopback, chương trình đổi cổng TCP.
3. **Nút quản lý dừng.** Sau dòng `Da dung nut 211`, kiểm tra `duong tim=fallback` và `Ban ghi duoc doc tu nut: 8`. Lời gọi RPC thứ ba vẫn thành công.

## Kết quả chạy

Bản ghi dịch vụ được lưu ở 211, 8 và 32. Lần chạy mẫu chuyển từ `127.0.0.1` sang `127.0.0.2` và nhận đủ ba phản hồi `OK`. Mô hình dùng sáu nút cố định với không gian định danh 8 bit. Việc kiểm tra riêng cả 256 khóa từ từng nút khởi đầu xác nhận kết quả định tuyến.

## Ảnh chụp màn hình

![Tra cứu dịch vụ và gửi tin sau khi đổi IP](screenshots/demo.png)
