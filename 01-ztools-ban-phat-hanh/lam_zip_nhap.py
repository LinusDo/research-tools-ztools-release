"""Dựng zip để `skill_import` skill research-tools từ một bản xuất (`skill_export`), rồi cắt thành phần để `skill_upload`.

Chỉ dùng thư viện chuẩn Python 3. Không gọi mạng, không sửa tệp đầu vào. Ba lệnh:

  thay      bản xuất hiện tại -> zip nhập: thay vendor/ztools.zip.NN, vendor/ztools.zip.sha256 bằng bản phát hành mới
            (thư mục vendor/ cạnh tệp này) và bỏ cả thư mục vendor/ztools_overlay/. Mọi tệp khác giữ nguyên nội dung.
            python3 lam_zip_nhap.py thay --xuat ban-xuat.zip --ra ra-thay
  hoan-tac  bản xuất sau khi nhập -> zip nhập: đặt lại bản phát hành gốc và lớp vá. Lấy từ bản xuất trước khi nhập (--cu), hoặc
            từ thư mục vendor gốc (--cu-vendor) cộng thư mục lớp vá (--lop-va, mặc định hoan-tac/ztools_overlay cạnh tệp này).
            python3 lam_zip_nhap.py hoan-tac --xuat ban-xuat-sau.zip --cu ban-xuat-truoc.zip --ra ra-hoan-tac
  cat       chỉ cắt một zip có sẵn thành phần (ví dụ nhập lại nguyên bản xuất trước khi nhập).
            python3 lam_zip_nhap.py cat --zip ban-xuat-truoc.zip --ra ra-cat

Mỗi lệnh ghi vào --ra: nhap.zip, phan/NN.bin (mỗi phần tối đa --phan byte, mặc định 2 MiB), phan/NN.b64 (base64 của phần) và
nhap.json {zipSha256, bytes, parts, phan: [{part, file, bytes, sha256}]} cho skill_upload / skill_import.
"""
import argparse
import base64
import hashlib
import json
import os
import re
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
GOC_SHA = "64bfaa64f6e1f5e74c7ef4822ea1084ed55a50b8fbf35ddaae940ee4ec4da2c8"      # ztools 17/11 (80ef5c27), đang chạy
MOI_SHA = "16c5bf1b38ba191702d2a6c9bea654e3367de33c6fc745dece24d86c77e3d66c"      # bản phát hành mới = gốc + lớp vá
LOP_VA_SHA = "5fe54b5d3d4c5ece23e677d4d2dd89ad3ffcced374895746dde044836beb6b57"   # vendor/ztools_overlay/MANIFEST.json (lô 20)
PART = re.compile(r"vendor/ztools\.zip\.\d{2}")
NGAY = (1980, 1, 1, 0, 0, 0)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dung(msg):
    sys.exit(f"DỪNG: {msg}")


def doc_xuat(path):
    """(tiền tố thư mục bọc, [(ZipInfo, bytes)]) của một bản xuất skill; SKILL.md ở gốc hoặc trong đúng một thư mục bọc."""
    with zipfile.ZipFile(path) as z:
        rows = [(i, z.read(i)) for i in z.infolist() if not i.is_dir()]
    skill = [i.filename for i, _ in rows if i.filename.rsplit("/", 1)[-1] == "SKILL.md" and i.filename.count("/") <= 1]
    if len(skill) != 1:
        dung(f"{path}: không thấy đúng một SKILL.md ở gốc hoặc trong một thư mục bọc ({skill})")
    prefix = skill[0][:-len("SKILL.md")]
    return prefix, rows


def tach(prefix, rows):
    """{tên trong skill: bytes} các phần ztools, tệp sha, lớp vá; và danh sách tệp còn lại."""
    parts, sha_file, lop_va, rest = {}, None, {}, []
    for info, data in rows:
        name = info.filename[len(prefix):] if info.filename.startswith(prefix) else None
        if name is None:
            dung(f"tệp ngoài thư mục bọc: {info.filename}")
        if PART.fullmatch(name):
            parts[name] = data
        elif name == "vendor/ztools.zip.sha256":
            sha_file = data
        elif name.startswith("vendor/ztools_overlay/"):
            lop_va[name] = data
        else:
            rest.append((info, data))
    return parts, sha_file, lop_va, rest


def kiem_ban(parts, sha_file, want, nguon):
    if not parts or sha_file is None:
        dung(f"{nguon}: thiếu vendor/ztools.zip.NN hoặc vendor/ztools.zip.sha256")
    ghi = sha_file.decode().split()[0]
    got = sha(b"".join(parts[k] for k in sorted(parts)))
    if ghi != want or got != want:
        dung(f"{nguon}: ztools.zip.sha256 ghi {ghi[:12]}…, ghép các phần ra {got[:12]}…, cần {want[:12]}…")


def kiem_lop_va(lop_va, nguon, can_co):
    m = lop_va.get("vendor/ztools_overlay/MANIFEST.json")
    if not can_co:
        if lop_va:
            dung(f"{nguon}: còn vendor/ztools_overlay/ ({len(lop_va)} tệp), không phải trạng thái sau khi nhập")
        return
    if m is None or sha(m) != LOP_VA_SHA:
        dung(f"{nguon}: vendor/ztools_overlay/MANIFEST.json {'không có' if m is None else sha(m)[:12] + '…'}, cần {LOP_VA_SHA[:12]}…")


def doc_thu_muc(folder, under):
    out = {}
    for dp, _, fns in os.walk(folder):
        for f in fns:
            if f.startswith("."):
                continue
            p = os.path.join(dp, f)
            out[under + os.path.relpath(p, folder).replace(os.sep, "/")] = open(p, "rb").read()
    return out


def vendor_tu_thu_muc(folder):
    parts = {f"vendor/{n}": open(os.path.join(folder, n), "rb").read() for n in os.listdir(folder)
             if re.fullmatch(r"ztools\.zip\.\d{2}", n)}
    sha_path = os.path.join(folder, "ztools.zip.sha256")
    return parts, (open(sha_path, "rb").read() if os.path.exists(sha_path) else None)


def viet(rest, prefix, them, out_zip):
    """Ghi zip: tệp còn lại giữ thứ tự và thuộc tính; tệp thêm (vendor) xếp theo tên, ngày 1980-01-01, quyền 644."""
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for info, data in rest:
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.external_attr, zi.compress_type, zi.create_system = info.external_attr, zipfile.ZIP_DEFLATED, info.create_system
            z.writestr(zi, data)
        for name in sorted(them):
            zi = zipfile.ZipInfo(prefix + name, date_time=NGAY)
            zi.external_attr, zi.compress_type, zi.create_system = 0o100644 << 16, zipfile.ZIP_DEFLATED, 3
            z.writestr(zi, them[name])


def cat(zip_path, ra, size):
    data = open(zip_path, "rb").read()
    folder = os.path.join(ra, "phan")
    os.makedirs(folder, exist_ok=True)
    rows = []
    for n, k in enumerate(range(0, len(data), size)):
        chunk = data[k:k + size]
        open(os.path.join(folder, f"{n:02d}.bin"), "wb").write(chunk)
        open(os.path.join(folder, f"{n:02d}.b64"), "w").write(base64.b64encode(chunk).decode())
        rows.append({"part": n, "file": f"phan/{n:02d}.b64", "bytes": len(chunk), "sha256": sha(chunk)})
    info = {"zip": os.path.basename(zip_path), "zipSha256": sha(data), "bytes": len(data), "parts": len(rows), "phan": rows}
    json.dump(info, open(os.path.join(ra, "nhap.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: info[k] for k in ("zipSha256", "bytes", "parts")}, ensure_ascii=False))
    return info


def main():
    ap = argparse.ArgumentParser(description="Dựng zip skill_import cho research-tools")
    ap.add_argument("lenh", choices=["thay", "hoan-tac", "cat"])
    ap.add_argument("--xuat", help="bản xuất hiện tại của skill (zip ghép từ skill_export)")
    ap.add_argument("--zip", help="lệnh cat: zip cần cắt")
    ap.add_argument("--vendor-moi", default=os.path.join(HERE, "vendor"))
    ap.add_argument("--cu", help="hoan-tac: bản xuất trước khi nhập (zip)")
    ap.add_argument("--cu-vendor", help="hoan-tac: thư mục có ztools.zip.NN và ztools.zip.sha256 gốc")
    ap.add_argument("--lop-va", default=os.path.join(HERE, "hoan-tac", "ztools_overlay"))
    ap.add_argument("--ra", required=True)
    ap.add_argument("--phan", type=int, default=2 * 1024 * 1024)
    a = ap.parse_args()
    if a.phan > 3 * 1024 * 1024:
        dung("mỗi phần tối đa 3 MiB (docs topic skills)")
    if os.path.exists(a.ra) and os.listdir(a.ra):
        dung(f"thư mục ra {a.ra} phải rỗng")
    os.makedirs(a.ra, exist_ok=True)
    out_zip = os.path.join(a.ra, "nhap.zip")
    if a.lenh == "cat":
        if not a.zip:
            dung("cần --zip")
        open(out_zip, "wb").write(open(a.zip, "rb").read())
        cat(out_zip, a.ra, a.phan)
        return
    if not a.xuat:
        dung("cần --xuat")
    prefix, rows = doc_xuat(a.xuat)
    parts, sha_file, lop_va, rest = tach(prefix, rows)
    if a.lenh == "thay":
        kiem_ban(parts, sha_file, GOC_SHA, "bản xuất hiện tại")
        kiem_lop_va(lop_va, "bản xuất hiện tại", True)
        moi, moi_sha = vendor_tu_thu_muc(a.vendor_moi)
        kiem_ban(moi, moi_sha, MOI_SHA, "bản phát hành mới")
        them = {**moi, "vendor/ztools.zip.sha256": moi_sha}
        bo = len(parts) + 1 + len(lop_va)
    else:
        kiem_ban(parts, sha_file, MOI_SHA, "bản xuất hiện tại")
        kiem_lop_va(lop_va, "bản xuất hiện tại", False)
        if a.cu:
            p2, r2 = doc_xuat(a.cu)
            cu_parts, cu_sha, cu_lop, _ = tach(p2, r2)
        elif a.cu_vendor:
            cu_parts, cu_sha = vendor_tu_thu_muc(a.cu_vendor)
            cu_lop = doc_thu_muc(a.lop_va, "vendor/ztools_overlay/")
        else:
            dung("hoan-tac cần --cu hoặc --cu-vendor")
        kiem_ban(cu_parts, cu_sha, GOC_SHA, "bản gốc")
        kiem_lop_va(cu_lop, "lớp vá", True)
        them = {**cu_parts, "vendor/ztools.zip.sha256": cu_sha, **cu_lop}
        bo = len(parts) + 1
    names = [i.filename for i, _ in rest] + [prefix + n for n in them]
    if any(n.rsplit("/", 1)[-1].startswith(".") or n.startswith("/") or ".." in n.split("/") for n in names):
        dung("có tên ẩn hoặc đường dẫn ra ngoài (skill_import sẽ từ chối)")
    viet(rest, prefix, them, out_zip)
    print(f"{a.lenh}: giữ {len(rest)} tệp, bỏ {bo}, thêm {len(them)}")
    cat(out_zip, a.ra, a.phan)


if __name__ == "__main__":
    main()
