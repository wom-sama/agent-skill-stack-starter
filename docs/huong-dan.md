# Dùng Skill Compass bằng tiếng Việt

[Trang chính](../README.md) · [Giới hạn an toàn](../SECURITY.md) · [Giấy phép MIT](../LICENSE)

Giả sử đồng đội gửi câu “Truy vấn SQLite chạy chậm”. Bạn muốn biết nên tìm
ai xử lý và cần bằng chứng gì để kết luận truy vấn đã được cải thiện. Chạy thử
trong thư mục gốc vừa tải, với [Python](https://www.python.org/downloads/) từ 3.11.

```sh
python -I -B -X utf8 skills/skill-compass/scripts/compass.py "Truy vấn SQLite chạy chậm"
```

Kết quả `query` gợi ý kiểm tra kế hoạch truy vấn và so sánh các dòng trả về
trên cùng bộ dữ liệu. Chưa chỉ thư mục thì trạng thái là `unverified`. Dùng
`--list` để xem các cụm từ mẫu và cách kiểm chứng cho bảy nhóm công việc.

## Ghép với tên skill bạn đang dùng

Ví dụ bạn có thư mục `nhom-sql/SKILL.md` bên trong một thư mục skill tin cậy.
Thay `skills` sau `--root` bằng đường dẫn thật trên máy.

```sh
python -I -B -X utf8 skills/skill-compass/scripts/compass.py "Tối ưu truy vấn chậm" --root skills --bind query=nhom-sql
```

- `candidate` cho biết có tệp đúng vị trí. Hãy kiểm tra ứng dụng đã nhận đúng
  skill chưa, nội dung có phù hợp và thao tác có nằm trong quyền được cấp không.
- `missing` chỉ nói về đúng đường dẫn vừa kiểm. Kết quả này là bình thường
  khi bạn chạy ví dụ trên bản tải mới.
- `direct` gợi ý xử lý gọn một số việc đơn giản như sửa chính tả.
- `clarify` nhắc bạn xem lại phạm vi, nhất là khi có phủ định hoặc nhiều đầu ra.
  Không dùng kết quả chọn skill để tự cấp quyền.

## Cài thử, xác minh và gỡ

Đọc [mã trình cài](../install.py) trước khi chạy. Nếu thư mục `.scratch` đã có
dữ liệu, dùng một thư mục trống khác. Dòng đầu dưới đây tạo thư mục cho lần đầu.

```sh
mkdir .scratch
python -I -B -X utf8 install.py --root .scratch
python -I -B -X utf8 install.py --root .scratch --apply
python -I -B -X utf8 install.py --root .scratch --verify
python -I -B -X utf8 .scratch/skill-compass/scripts/compass.py "Kiểm tra bố cục PDF"
python -I -B -X utf8 install.py --root .scratch --remove
python -I -B -X utf8 install.py --root .scratch --remove --apply
```

Lệnh xem trước không ghi tệp. Lần cài lặp trả về `unchanged`. Nếu đã sửa nội
dung, thêm tệp hay thư mục, trình cài sẽ dừng. Hãy giữ bản sửa của bạn và đối
chiếu thủ công. Hãy dùng chính phiên bản đã cài để gỡ.

Khi đã thử xong, chọn **một** thư mục phù hợp trong [bảng ứng dụng](../README.md#optional-installation).
Mở phiên mới và xem thông tin skill mà ứng dụng thực sự nhận. Có thể hỏi
“Với truy vấn chậm này, tôi nên dùng skill nào và kiểm tra kết quả ra sao?”
Ứng dụng nào hỗ trợ gọi đích danh thì có thể chọn `skill-compass`.
Bản mẫu không sửa cấu hình mặc định, không tự cài công cụ khác và không
tự chạy dịch vụ tính phí.

## Tự kiểm tra

```sh
python -I -B -X utf8 -m unittest discover -s tests -v
```

Trên Linux, nếu cần, thay `python` bằng `python3`. Trên Windows có thể dùng
`py -3.11`. Bộ thử dùng dữ liệu giả, không yêu cầu đăng nhập. Khi dùng với
công việc thật, chỉ đưa tóm tắt đã bỏ thông tin riêng. Dùng đầu vào chuẩn
`-` khi không muốn nội dung hiện trong lịch sử dòng lệnh.
