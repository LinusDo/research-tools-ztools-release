# Thay bản phát hành ztools của skill `research-tools` (devtest)

> **Cập nhật tối 30/11: bản phát hành ztools `def5b13f…` (80ef5c27 + lớp vá 91e4a297) đã được nhập lên nền tảng.** Không cần nhập lại gói trong repo này. Phần tên cổ đông được bên em đẩy qua MCP thành lớp vá nhỏ dựng trên `def5b13f…` (`vendor/ztools_overlay/`, MANIFEST `c2c160b0…`). Gói `16c5bf1b…` dưới đây chỉ dùng khi muốn gộp lớp vá đó vào bản phát hành ở lần sau.

> Gói này chỉ gồm phần **không đẩy được qua MCP** (`skill_update` không nhận tệp 7 MB; thay cả skill cần `skill_export`/`skill_upload`/`skill_import`). Mọi thay đổi khác của đợt build đã hoặc sẽ được đẩy thẳng qua MCP.

## Bối cảnh

Đợt build ngày 30/11 đưa workflow `investment-research` tới mẫu báo cáo F2. Phần làm được qua MCP ACBS Investment đã xong:

- Đã đẩy lên skill `research-tools` bằng `skill_update`, mỗi tệp đều khớp sha:
  - các lô code IT từ lo01 đến lo16, cùng `SKILL.md`, `run_report.py` và `ruleset_off.py`;
  - lớp vá ztools dạng văn bản `vendor/ztools_overlay/` và `scripts/lib/ztools.py` mới. Lớp vá mới nhất (46 tệp, `MANIFEST.json` sha `5fe54b5d…`) thêm tên cổ đông, cả cổ đông cá nhân, và được đẩy ở lô 20.
- Đã cập nhật prompt của 5 agent và tạo agent `investment-research--f2-render`.
- Workflow `investment-research-next` đã chạy thật cho VCB, MSN, MWG với ngày dữ liệu 27/11 (cả 10/10 node pass) và đã lưu bằng `workflow_save`. Workflow `investment-research` chưa đổi.
- Digest của skill đổi sau mỗi lô bên em đẩy qua MCP (chiều 30/11 vẫn đang đẩy các lô mới, không đụng `vendor/`). Anh lấy bản xuất và digest ngay trước khi nhập; gặp `changed since read` thì làm lại từ bước lấy bản xuất. Các lô đó không cần anh làm gì.

Còn một việc phía em không đẩy được: thay bản phát hành ztools cần `skill_export`, `skill_upload` và `skill_import`, nhưng MCP phía em không có các lệnh này. Mỗi phần zip 7 MB cũng không đi qua được `skill_update`.

## Việc nhờ làm

**`01-ztools-ban-phat-hanh/` (khi anh rảnh)**: bản phát hành ztools đầy đủ thay cho lớp vá tạm, nhập trong một lượt `skill_import`:

- thay `vendor/ztools.zip.00…04` và `vendor/ztools.zip.sha256`;
- **xoá cả `vendor/ztools_overlay/`** trong cùng lần nhập.

**Chỉ nhập sau khi bên em báo lớp vá trên nền tảng là `MANIFEST.json` sha `5fe54b5d3d4c5ece23e677d4d2dd89ad3ffcced374895746dde044836beb6b57` (lô 20).** Gói này dựng cho đúng lớp vá đó. Bước 1 của `01-ztools-ban-phat-hanh/README.md` kiểm lại điều này trên nền tảng.

Mã chạy trùng từng byte với bản chạy sau lô 20, nên kết quả không đổi. Bản xuất dùng để nhập phải lấy ngay trước khi nhập, để không làm mất các thay đổi `skill_update` phía em đẩy sau ngày dựng gói. Chi tiết ở `01-ztools-ban-phat-hanh/README.md`. Script `lam_zip_nhap.py` dựng sẵn zip nhập và các phần upload từ bản xuất, và tự dừng nếu lớp vá trên nền tảng đã khác bản dựng gói.

## sha256

| Tệp | sha256 |
|---|---|
| `01-ztools-ban-phat-hanh/vendor/ztools.zip.00` | `1a085e329785a70dbaf00cb7c01916861b5f66bec5d6db290c23bf4fd6d612bf` |
| `01-ztools-ban-phat-hanh/vendor/ztools.zip.01` | `9822b44acb3641b8cbd4b11a9a4c1feb7728333ecfd96f25e1b1d3aa1d12d83c` |
| `01-ztools-ban-phat-hanh/vendor/ztools.zip.02` | `92a73eab0a85ef821148ff6a2548d6081a4fc9de994d48598bc99c37e32d04e2` |
| `01-ztools-ban-phat-hanh/vendor/ztools.zip.03` | `a386e2b9d15608ef6d63634b0eb519ba4442b4d48894d4ca7978ebc02b610704` |
| `01-ztools-ban-phat-hanh/vendor/ztools.zip.04` | `0af211291e3a5963c505fec39a9610bbd30a67a061dd10abb8c089cffb8ef25c` |
| `01-ztools-ban-phat-hanh/vendor/ztools.zip.sha256` | `8bca5e830c55a962f42d421b04d895a5e7c7ffabede092a7a849eae7d8576315` |
| zip ghép từ 5 phần (số ghi trong `ztools.zip.sha256`) | `16c5bf1b38ba191702d2a6c9bea654e3367de33c6fc745dece24d86c77e3d66c` |

Sha của mọi tệp trong gói có ở `SHA256SUMS.txt`. Kiểm bằng lệnh `shasum -a 256 -c SHA256SUMS.txt` chạy trong thư mục này.

## Kiểm sau khi đẩy và hoàn tác

- **Sau khi nhập.**
  - Kiểm:
    - `skill_get` cho thấy 6 tệp `vendor/ztools.zip*` đúng sha ở bảng trên và không còn `vendor/ztools_overlay/`;
    - `scripts/selftest.py` thoát 0;
    - một lượt `role_pack` hoặc một lượt `investment-research-next` của một mã chạy như sau lô 20.
  - Hoàn tác: nhập lại bản xuất lấy trước khi nhập, có bản phát hành gốc 80ef5c27 và lớp vá `5fe54b5d…`. Nếu đã có thay đổi khác sau lần nhập, chạy `lam_zip_nhap.py hoan-tac` để đặt lại 5 phần gốc và lớp vá, mọi tệp khác giữ như hiện tại.
