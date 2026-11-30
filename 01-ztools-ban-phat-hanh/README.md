# 01 · Bản phát hành ztools mới thay cho lớp vá tạm

## Là gì

`ztools-aws-py312-linux-arm64-20261130-80ef5c27-5fe54b5d.zip` gồm bản phát hành ztools 17/11 (commit `80ef5c27`, zip sha256 `64bfaa64…`) cộng lớp vá mới nhất của skill `research-tools` (`vendor/ztools_overlay/`, `MANIFEST.json` sha256 `5fe54b5d…`, 45 tệp). Lớp vá này thêm tên cổ đông, cả cổ đông cá nhân, và được đẩy lên nền tảng ở lô 20. Lớp vá được áp bằng chính hàm `apply_overlay` của `scripts/lib/ztools.py`.

**Chỉ nhập sau khi bên em báo lớp vá trên nền tảng là `MANIFEST.json` sha `5fe54b5d…` (lô 20).** Bước 1 bên dưới kiểm lại điều này.

Khi giải nén, bản mới ra đúng thư mục mà skill chạy sau lô 20, trùng từng byte. Sau khi thay, tool chạy y như sau lô 20. Chỉ khác là skill không còn phải áp lớp vá mỗi lần chạy.

Zip giữ nguyên cấu trúc của zip gốc: thư viện Linux arm64 (16 tệp `.so`), quyền tệp (83 tệp 755) và thứ tự các mục. Mọi mục có cùng một mtime cố định là 2026-11-30 00:00. Zip được cắt thành từng phần 7.000.000 byte như bản gốc.

| Tệp (đường dẫn trong skill) | Byte | sha256 |
|---|---|---|
| `vendor/ztools.zip.00` | 7.000.000 | `1a085e329785a70dbaf00cb7c01916861b5f66bec5d6db290c23bf4fd6d612bf` |
| `vendor/ztools.zip.01` | 7.000.000 | `9822b44acb3641b8cbd4b11a9a4c1feb7728333ecfd96f25e1b1d3aa1d12d83c` |
| `vendor/ztools.zip.02` | 7.000.000 | `92a73eab0a85ef821148ff6a2548d6081a4fc9de994d48598bc99c37e32d04e2` |
| `vendor/ztools.zip.03` | 7.000.000 | `a386e2b9d15608ef6d63634b0eb519ba4442b4d48894d4ca7978ebc02b610704` |
| `vendor/ztools.zip.04` | 771.104 | `0af211291e3a5963c505fec39a9610bbd30a67a061dd10abb8c089cffb8ef25c` |
| `vendor/ztools.zip.sha256` | 126 | `8bca5e830c55a962f42d421b04d895a5e7c7ffabede092a7a849eae7d8576315` |

Zip ghép từ 5 phần: 28.771.104 byte, sha256 `16c5bf1b38ba191702d2a6c9bea654e3367de33c6fc745dece24d86c77e3d66c`. Đây là số ghi ở dòng đầu `ztools.zip.sha256`. Tên zip ở cuối dòng chỉ để người đọc biết đây là bản nào, `lib/ztools.py` chỉ đọc số sha.

Tự kiểm ở máy: `cat vendor/ztools.zip.0* | shasum -a 256` phải ra `16c5bf1b…`.

## Thay trong skill `research-tools`

Cả lần thay là một lượt `skill_import`, làm theo docs topic `skills` của harness ("Thay cả skill bằng zip"). Không dùng được `skill_update`: một phần 7 MB khi mã hoá base64 thành khoảng 9,3 MB, vượt mức khoảng 4 MiB của một lời gọi qua gateway.

Lần nhập phải làm đúng ba việc, không đụng tệp nào khác:

1. Thay `vendor/ztools.zip.00` … `vendor/ztools.zip.04` và `vendor/ztools.zip.sha256` bằng 6 tệp trong `vendor/` ở đây. Bản cũ cũng có 5 phần nên không thừa phần nào.
2. **Xoá cả thư mục `vendor/ztools_overlay/`**, gồm `MANIFEST.json` và 45 tệp dưới `tep/`. Nếu còn giữ thư mục này, `lib/ztools.py` sẽ áp lớp vá lên bản mới. Các tệp `.patch` kiểm sha của tệp gốc 80ef5c27 (`_patch_base`), nên mọi lời gọi ztools sẽ trượt với lỗi `lớp vá ztools: bản vá ztools/tools/BRIDGE.json dựng trên tệp có sha256 195a66a1…, bản phát hành có cdb56d1d…`. Lỗi này đã được thử ở máy.
3. Giữ nguyên `scripts/lib/ztools.py`. Khi không có lớp vá, hàm này dùng thẳng bản phát hành, như trước khi có lớp vá.

Các bước:

1. Chờ bên em báo đã đẩy lô 20 (lớp vá `5fe54b5d…`). Sau đó gọi `skill_get {name: "research-tools"}` để lấy `digest`, gọi là D0, ngay trước khi nhập, sau mọi lần `skill_update` khác. Kiểm hai điều:
   - `skill_get` với `path: "vendor/ztools.zip.sha256"`: nội dung phải bắt đầu bằng `64bfaa64…`.
   - `skill_get` với `path: "vendor/ztools_overlay/MANIFEST.json"`: `sha256` phải là `5fe54b5d3d4c5ece23e677d4d2dd89ad3ffcced374895746dde044836beb6b57`.

   Nếu một trong hai khác thì dừng và báo lại, vì bản mới được dựng cho đúng lớp vá này. Nếu MANIFEST vẫn là `91e4a297…` thì lô 20 chưa lên: chờ, đừng nhập.
2. Gọi `skill_export {name: "research-tools", part: 0}` để biết `parts`, rồi lấy đủ các phần, ghép theo thứ tự và so với `zipSha256`. `digest` trong câu trả lời phải bằng D0. **Lưu zip này lại, đây là bản để hoàn tác.**
3. Chạy `python3 lam_zip_nhap.py thay --xuat <bản xuất>.zip --ra ra-thay`. Script chỉ dùng thư viện chuẩn và kiểm lại bước 1 trên chính bản xuất. Nó dựng `ra-thay/nhap.zip`, cắt `nhap.zip` thành các phần `ra-thay/phan/NN.bin`, mỗi phần 2 MiB, và ghi base64 của từng phần vào `NN.b64`. Thông số cho bước 4 và 5 nằm trong `ra-thay/nhap.json`: `zipSha256`, `parts`, sha256 từng phần. Script bỏ 46 tệp `vendor/ztools_overlay/`, thay 6 tệp `vendor/ztools.zip*`, còn mọi tệp khác giữ nguyên nội dung. Nếu không dùng script thì tự làm đúng ba việc ở trên rồi cắt thành phần, mỗi phần tối đa 3 MiB.
4. Gọi `skill_upload` cho từng phần (`part`, `base64`, `sha256` của phần). Phần 0 không gửi `uploadId`. Câu trả lời của phần 0 cho `uploadId` để dùng ở các phần sau.
5. Gọi `skill_import {name: "research-tools", uploadId, parts, zipSha256, expectDigest: D0}`. Câu trả lời `changed since read: skill digest` nghĩa là skill vừa đổi ở nơi khác. Khi đó làm lại từ bước 1.

## Thử sau khi nhập

1. Gọi `skill_get` và kiểm:
   - có `digest` mới, gọi là D1;
   - `vendor/ztools.zip.sha256` có `sha256` `8bca5e83…`;
   - 5 phần có sha đúng như bảng trên;
   - không còn tệp nào dưới `vendor/ztools_overlay/`.
2. Chạy `skill_script_run {skill: "research-tools", script: "scripts/selftest.py"}`: phải thoát 0. Bước này kiểm phần chung của skill, không gọi ztools.
3. Thử ztools thật theo một trong hai cách:
   - Chạy một lượt `role_pack`: `skill_script_run {skill: "research-tools", script: "scripts/role_pack.py", stdin: "{\"snapshot_id\": \"<snapshot của một lượt đã chạy, ví dụ VCB-20261127>\", \"role\": \"ho-so\"}"}`. Câu trả lời phải có `rules` và `slots`, không có lỗi `ztools …`. Lượt này ghi thêm một lượt gói vào job đó.
   - Chạy workflow `investment-research-next` cho một mã với `{"ticker": "VCB", "data_as_of": "2026-11-27", "trigger": "on_demand", "che_do": "lam-moi", "config_version": "investment-research@1.5"}`. Mọi node phải pass như lượt chạy sau lô 20. Số trong bài phải giống lượt chạy sau lô 20 cùng ngày dữ liệu, vì mã ztools trùng từng byte. Trên runner, thư mục giải nén là `/tmp/ztools/16c5bf1b38ba1917`, không còn hậu tố `-5fe54b5d3d4c5ece` của lớp vá.

## Hoàn tác

Hoàn tác là đưa lại bản phát hành gốc 80ef5c27 (`64bfaa64…`) và lớp vá `5fe54b5d…`.

- **Nếu skill chưa đổi gì khác sau lần nhập:** lấy `digest` D1, chạy `python3 lam_zip_nhap.py cat --zip <bản xuất ở bước 2>.zip --ra ra-cat`, rồi `skill_upload` và `skill_import` với `expectDigest: D1`.
- **Nếu skill đã có thay đổi khác:** `skill_export` bản hiện tại, rồi chạy `python3 lam_zip_nhap.py hoan-tac --xuat <bản xuất hiện tại>.zip --cu <bản xuất ở bước 2>.zip --ra ra-hoan-tac`. Script lấy lại 5 phần gốc, tệp sha gốc và thư mục lớp vá từ bản xuất trước khi nhập. Mọi tệp khác giữ như hiện tại. Sau đó `skill_upload` và `skill_import`.
- **Nếu không còn bản xuất ở bước 2:** dùng `vendor/` của bản xuất skill ngày 30/11, có 5 phần `ztools.zip.NN` gốc; bên gửi có sẵn và gửi kèm khi cần. Chạy `python3 lam_zip_nhap.py hoan-tac --xuat <bản xuất hiện tại>.zip --cu-vendor <thư mục vendor đó> --ra ra-hoan-tac`. Lớp vá lấy từ `hoan-tac/ztools_overlay/` ở đây, bản sao đúng 46 tệp trên nền tảng sau lô 20. `hoan-tac/ztools.zip.sha256.goc` là tệp sha gốc để đối chiếu.

Script dừng nếu đầu vào không đúng trạng thái cần có: bản xuất phải có bản phát hành `16c5bf1b…` và không còn lớp vá; bản gốc phải có `64bfaa64…` và lớp vá `5fe54b5d…`.

## Bản mới được dựng thế nào (để đối chiếu, không cần chạy)

`dung/dung_ban_phat_hanh.py` dựng bản mới theo các bước sau:

1. Ghép 5 phần gốc, kiểm sha `64bfaa64…`, rồi giải nén bằng `zipfile.extractall` như `lib/ztools.py`.
2. Áp lớp vá bằng `apply_overlay` của `scripts/lib/ztools.py`.
3. So 45 tệp của lớp vá với `native/py/ztools` của nhánh `native/f2-codong-3011` @ `f4edefa1`: trùng từng byte cả bản đã commit lẫn bản trong worktree.
4. Nén lại:
   - tệp không đổi chép nguyên dữ liệu nén của zip gốc;
   - 39 tệp đổi và 6 tệp mới nén deflate mức 6;
   - tệp mới được chèn ở cuối thư mục cha.
5. Kiểm lại: ghép các phần, kiểm sha, chạy `testzip` và `unzip -t`, giải nén rồi so với cây ở bước 2 (5.469 tệp và 1.167 thư mục trùng từng byte). Quyền tệp và thứ tự 6.630 mục gốc giữ nguyên; zip mới có 6.636 mục.

Dựng hai lần ra cùng sha.

`README-AWS.md` trong zip vẫn ghi ngày đóng gói 17/11 vì được giữ nguyên để cây trùng bản đang chạy. Nhánh `native/f2-codong-3011` còn khác bản này ở tài liệu (README, SKILL.md, `references/*.md` của tool, `forecast/config/FORMULAS.md`), thư mục `examples/` và hai tệp cấu hình cũ `quarterly_results.config@0.1.0.json`, `research_md_check.config@0.1.0.json` (bản này còn giữ, nhánh đã chuyển sang @0.2.0). Lớp vá không mang những phần này, và chúng không ảnh hưởng lúc chạy.
