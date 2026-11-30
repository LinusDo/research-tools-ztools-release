# Thay bản phát hành ztools của skill `research-tools` (devtest)

> Gói này chỉ gồm phần **không đẩy được qua MCP** (`skill_update` không nhận tệp 7 MB; thay cả skill cần `skill_export`/`skill_upload`/`skill_import`). Mọi thay đổi khác của đợt build đã hoặc sẽ được đẩy thẳng qua MCP.

## Bối cảnh

Đợt build ngày 30/11 đưa workflow `investment-research` tới mẫu báo cáo F2. Phần làm được qua MCP ACBS Investment đã xong:

- Đã đẩy lên skill `research-tools` bằng `skill_update`, mỗi tệp đều khớp sha:
  - các lô code IT từ lo01 đến lo16, cùng `SKILL.md`, `run_report.py` và `ruleset_off.py`;
  - lớp vá ztools dạng văn bản: `vendor/ztools_overlay/` (41 tệp, `MANIFEST.json` sha `91e4a297…`) và `scripts/lib/ztools.py` mới.
- Đã cập nhật prompt của 5 agent và tạo agent `investment-research--f2-render`.
- Workflow `investment-research-next` đã chạy thật cho VCB, MSN, MWG với ngày dữ liệu 27/11 (cả 10/10 node pass) và đã lưu bằng `workflow_save`. Workflow `investment-research` chưa đổi.
- Digest của skill đổi sau mỗi lô bên em đẩy qua MCP (chiều 30/11 vẫn đang đẩy các lô mới, không đụng `vendor/`). Anh lấy bản xuất và digest ngay trước khi nhập; gặp `changed since read` thì làm lại từ bước lấy bản xuất. Các lô đó không cần anh làm gì.

Còn một việc phía em không đẩy được: thay bản phát hành ztools cần `skill_export`, `skill_upload` và `skill_import`, nhưng MCP phía em không có các lệnh này. Mỗi phần zip 7 MB cũng không đi qua được `skill_update`.

## Việc nhờ làm

**`01-ztools-ban-phat-hanh/` (khi anh rảnh)**: bản phát hành ztools đầy đủ thay cho lớp vá tạm, nhập trong một lượt `skill_import`:

- thay `vendor/ztools.zip.00…04` và `vendor/ztools.zip.sha256`;
- **xoá cả `vendor/ztools_overlay/`** trong cùng lần nhập.

Mã chạy trùng từng byte với bản đang chạy, nên kết quả không đổi. Bản xuất dùng để nhập phải lấy ngay trước khi nhập, để không làm mất các thay đổi `skill_update` phía em đẩy sau ngày dựng gói. Chi tiết ở `01-ztools-ban-phat-hanh/README.md`. Script `lam_zip_nhap.py` dựng sẵn zip nhập và các phần upload từ bản xuất, và tự dừng nếu lớp vá trên nền tảng đã khác bản dựng gói.

## sha256

| Tệp | sha256 |
|---|---|
| `01-ztools-ban-phat-hanh/vendor/ztools.zip.00` | `ac2f0c838e55fb0dda510b7b3428b768183e06c19849b99ca5dbb6444cb697bf` |
| `01-ztools-ban-phat-hanh/vendor/ztools.zip.01` | `6336034ffdf89e1e4936668af217d936b0aeaf70c3eb1b5a0f4087040ae4f585` |
| `01-ztools-ban-phat-hanh/vendor/ztools.zip.02` | `927dc65160d95e318c8ee18f8870a3a077639c9e77ab77e7cd1920f5f2903759` |
| `01-ztools-ban-phat-hanh/vendor/ztools.zip.03` | `1abce7faf64e2e689bd6fcd26aacb9133aa92a4d901d03cf94b8b8a8d6545efc` |
| `01-ztools-ban-phat-hanh/vendor/ztools.zip.04` | `c53fe5460afdc11083fae0bd3360258d7ca4ea6be3140cb661409adf2a8cb71c` |
| `01-ztools-ban-phat-hanh/vendor/ztools.zip.sha256` | `8a31206ae0a386c60f360076b6787835fb9bae886929e6957ec836ceb8773f70` |
| zip ghép từ 5 phần (số ghi trong `ztools.zip.sha256`) | `def5b13fe219c014bd21d83154c895eadab96d8c7c83c0e6c30791e4af044e4a` |

Sha của mọi tệp trong gói có ở `SHA256SUMS.txt`. Kiểm bằng lệnh `shasum -a 256 -c SHA256SUMS.txt` chạy trong thư mục này.

## Kiểm sau khi đẩy và hoàn tác

- **Sau khi nhập.**
  - Kiểm:
    - `skill_get` cho thấy 6 tệp `vendor/ztools.zip*` đúng sha ở bảng trên và không còn `vendor/ztools_overlay/`;
    - `scripts/selftest.py` thoát 0;
    - một lượt `role_pack` hoặc một lượt `investment-research-next` của một mã chạy như trước.
  - Hoàn tác: nhập lại bản xuất lấy trước khi nhập, có bản phát hành gốc 80ef5c27 và lớp vá. Nếu đã có thay đổi khác sau lần nhập, chạy `lam_zip_nhap.py hoan-tac` để đặt lại 5 phần gốc và lớp vá, mọi tệp khác giữ như hiện tại.
