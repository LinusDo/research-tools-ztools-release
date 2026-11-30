"""Dựng bản phát hành ztools mới = bản phát hành gốc (vendor/ztools.zip.NN) + lớp vá dạng văn bản (vendor/ztools_overlay/),
áp bằng chính hàm apply_overlay của scripts/lib/ztools.py, rồi nén lại thành zip cùng cấu trúc với zip gốc và cắt thành phần.

Tất định: thứ tự mục giữ như zip gốc (mục mới chèn cuối cây thư mục cha, theo tên), mọi mục cùng một mtime cố định, tệp không đổi
chép nguyên dữ liệu nén của zip gốc (không nén lại), tệp đổi hoặc mới nén deflate mức 6. Chỉ dùng thư viện chuẩn.

Cách chạy:
  python3 -I dung_ban_phat_hanh.py --goc <thư mục vendor gốc có ztools.zip.NN> --lib <thư mục scripts có lib/ztools.py> \
      --lop-va <thư mục ztools_overlay> --manifest-sha <sha256 MANIFEST.json> --worktree <worktree nhánh gộp> \
      --nhanh <tên nhánh> --tam <thư mục tạm rỗng> --ra <thư mục ra> --ten <tên zip mới>
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import zipfile
import zlib

PHAN = 7_000_000
GIO = (2026, 11, 30, 0, 0, 0)   # mtime cố định của mọi mục
DOS_DATE = ((GIO[0] - 1980) << 9) | (GIO[1] << 5) | GIO[2]
DOS_TIME = (GIO[3] << 11) | (GIO[4] << 5) | (GIO[5] // 2)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def la_van_ban(data):
    """Cờ văn bản kiểu Info-ZIP (internal_attr bit 0): không có byte 0-6, 14-25, 28-31 và có ít nhất một byte 9, 10, 13 hay >= 32."""
    if not data:
        return False
    den = set(range(0, 7)) | set(range(14, 26)) | set(range(28, 32))
    co = set(data)
    if co & den:
        return False
    return bool(co & ({9, 10, 13} | set(range(32, 256))))


def ghep(vendor):
    parts = sorted(n for n in os.listdir(vendor) if re.fullmatch(r"ztools\.zip\.\d{2}", n))
    data = b"".join(open(os.path.join(vendor, n), "rb").read() for n in parts)
    want = open(os.path.join(vendor, "ztools.zip.sha256")).read().split()[0]
    got = sha(data)
    if got != want:
        sys.exit(f"LỖI: sha256 zip ghép {got} khác {want}")
    return data, parts, want


def cay(root):
    """{đường dẫn: bytes} của tệp và tập thư mục (đường dẫn kết thúc bằng '/') dưới root; từ chối link."""
    files, dirs = {}, set()
    for dp, dns, fns in os.walk(root):
        for d in dns:
            p = os.path.join(dp, d)
            if os.path.islink(p):
                sys.exit(f"LỖI: link {p}")
            dirs.add(os.path.relpath(p, root).replace(os.sep, "/") + "/")
        for f in fns:
            p = os.path.join(dp, f)
            if os.path.islink(p):
                sys.exit(f"LỖI: link {p}")
            files[os.path.relpath(p, root).replace(os.sep, "/")] = open(p, "rb").read()
    return files, dirs


def du_lieu_nen(raw, info):
    """Dữ liệu nén nguyên văn của một mục trong zip gốc (không có data descriptor)."""
    if info.flag_bits & 0x08:
        sys.exit(f"LỖI: {info.filename} có data descriptor")
    h = raw[info.header_offset:info.header_offset + 30]
    sig, _, _, _, _, _, _, _, _, nl, el = struct.unpack("<IHHHHHIIIHH", h)
    if sig != 0x04034B50:
        sys.exit(f"LỖI: đầu mục {info.filename} sai")
    start = info.header_offset + 30 + nl + el
    return raw[start:start + info.compress_size]


def thu_tu(goc_infos, files, dirs):
    """Danh sách tên theo thứ tự: mục gốc giữ chỗ; mục mới chèn ngay sau mục cuối của cây thư mục cha, theo tên."""
    goc_names = [i.filename for i in goc_infos]
    co = set(goc_names)
    moi = sorted((set(files) | dirs) - co)
    order = list(goc_names)
    for name in moi:
        parent = name.rstrip("/").rsplit("/", 1)[0] + "/" if "/" in name.rstrip("/") else ""
        idx = -1
        for k, n in enumerate(order):
            if parent == "" or n.startswith(parent):
                idx = k
        order.insert(idx + 1, name)
    return order


def viet_zip(path, order, goc_raw, goc_by_name, files):
    out = open(path, "wb")
    central = []
    for name in order:
        gi = goc_by_name.get(name)
        is_dir = name.endswith("/")
        if is_dir:
            method, crc, csize, usize, comp = 0, 0, 0, 0, b""
            ver_need = gi.extract_version if gi else 10
            ext = gi.external_attr if gi else ((0o40755 << 16) | 0x10)
            internal = gi.internal_attr if gi else 0
        else:
            data = files[name]
            usize, crc = len(data), zlib.crc32(data) & 0xFFFFFFFF
            if gi and gi.CRC == crc and gi.file_size == usize and goc_file_bytes(goc_raw, gi) == data:
                method, csize, comp = gi.compress_type, gi.compress_size, du_lieu_nen(goc_raw, gi)
                internal = gi.internal_attr
            else:
                c = zlib.compressobj(6, zlib.DEFLATED, -15)
                comp = c.compress(data) + c.flush()
                method, csize = 8, len(comp)
                internal = 1 if la_van_ban(data) else 0
            ver_need = gi.extract_version if gi else 20
            ext = gi.external_attr if gi else (0o100644 << 16)
        ver_made = ((gi.create_system if gi else 3) << 8) | (gi.create_version if gi else 30)
        bname = name.encode("ascii")
        offset = out.tell()
        out.write(struct.pack("<IHHHHHIIIHH", 0x04034B50, ver_need, 0, method, DOS_TIME, DOS_DATE, crc, csize, usize,
                              len(bname), 0))
        out.write(bname)
        out.write(comp)
        central.append(struct.pack("<IHHHHHHIIIHHHHHII", 0x02014B50, ver_made, ver_need, 0, method, DOS_TIME, DOS_DATE, crc,
                                   csize, usize, len(bname), 0, 0, 0, internal, ext, offset) + bname)
    cd_start = out.tell()
    for c in central:
        out.write(c)
    cd_size = out.tell() - cd_start
    if len(central) > 0xFFFF or cd_start > 0xFFFFFFFF:
        sys.exit("LỖI: cần zip64")
    out.write(struct.pack("<IHHHHIIH", 0x06054B50, 0, 0, len(central), len(central), cd_size, cd_start, 0))
    out.close()


_GOC_ZIP = {}


def goc_file_bytes(goc_raw, gi):
    return _GOC_ZIP["z"].read(gi)


def main():
    ap = argparse.ArgumentParser()
    for k in ("goc", "lib", "lop-va", "manifest-sha", "worktree", "nhanh", "tam", "ra", "ten"):
        ap.add_argument("--" + k, required=True)
    a = ap.parse_args()
    tam, ra = os.path.abspath(a.tam), os.path.abspath(a.ra)
    if os.path.exists(tam) and os.listdir(tam):
        sys.exit(f"LỖI: thư mục tạm {tam} phải rỗng")
    os.makedirs(tam, exist_ok=True)
    os.makedirs(ra, exist_ok=True)

    # 1. Ghép zip gốc, kiểm sha, giải nén như _release của lib/ztools.py (zipfile.extractall)
    goc_raw, goc_parts, goc_sha = ghep(a.goc)
    print(f"[1] zip gốc: {len(goc_parts)} phần, {len(goc_raw)} byte, sha256 {goc_sha} (khớp ztools.zip.sha256)")
    goc_zip_path = os.path.join(tam, "goc.zip")
    open(goc_zip_path, "wb").write(goc_raw)
    base = os.path.join(tam, "goc")
    with zipfile.ZipFile(goc_zip_path) as z:
        z.extractall(base)
    _GOC_ZIP["z"] = zipfile.ZipFile(goc_zip_path)
    goc_infos = _GOC_ZIP["z"].infolist()

    # 2. Áp lớp vá bằng apply_overlay của lib/ztools.py
    mpath = os.path.join(a.lop_va, "MANIFEST.json")
    msha = sha(open(mpath, "rb").read())
    if msha != a.manifest_sha:
        sys.exit(f"LỖI: MANIFEST.json sha256 {msha} khác {a.manifest_sha}")
    sys.path.insert(0, os.path.abspath(a.lib))
    from lib import ztools as zt   # noqa: E402
    moi = os.path.join(tam, "moi")
    zt.apply_overlay(base, moi, path=os.path.join(tam, "khong-co.tar.xz"), folder=a.lop_va)
    manifest = {k: v for k, v in json.load(open(mpath, encoding="utf-8")).items() if not k.startswith("_")}
    print(f"[2] áp lớp vá MANIFEST {msha}: {len(manifest)} tệp, hàm {zt.__file__}:apply_overlay")

    # 3. So mọi tệp của lớp vá với nhánh gộp (bản đã commit và bản trong worktree)
    tip = subprocess.run(["git", "-C", a.worktree, "rev-parse", a.nhanh], capture_output=True, text=True, check=True).stdout.strip()
    lech = []
    for rel, want in sorted(manifest.items()):
        cur = open(os.path.join(moi, rel), "rb").read()
        commit = subprocess.run(["git", "-C", a.worktree, "show", f"{tip}:native/py/{rel}"], capture_output=True, check=True).stdout
        wt = open(os.path.join(a.worktree, "native", "py", rel), "rb").read()
        if not (cur == commit == wt and sha(cur) == want):
            lech.append(rel)
    if lech:
        sys.exit(f"LỖI: {len(lech)} tệp lệch nhánh gộp: {lech}")
    print(f"[3] {len(manifest)}/{len(manifest)} tệp của lớp vá giống từng byte với {a.nhanh} @ {tip[:8]} (commit và worktree)")

    # 4. Nén lại
    files, dirs = cay(moi)
    goc_by_name = {i.filename: i for i in goc_infos}
    goc_set = set(goc_by_name)
    thieu = sorted(n for n in goc_set if n not in files and n not in dirs)
    if thieu:
        sys.exit(f"LỖI: cây mới thiếu mục của zip gốc: {thieu[:5]}")
    order = thu_tu(goc_infos, files, dirs)
    zname = a.ten
    zpath = os.path.join(tam, zname)
    viet_zip(zpath, order, goc_raw, goc_by_name, files)
    data = open(zpath, "rb").read()
    zsha = sha(data)
    vendor = os.path.join(ra, "vendor")
    os.makedirs(vendor, exist_ok=True)
    for n in os.listdir(vendor):
        if re.fullmatch(r"ztools\.zip\.\d{2}", n) or n == "ztools.zip.sha256":
            os.remove(os.path.join(vendor, n))
    names = []
    for k in range(0, len(data), PHAN):
        n = f"ztools.zip.{k // PHAN:02d}"
        open(os.path.join(vendor, n), "wb").write(data[k:k + PHAN])
        names.append(n)
    open(os.path.join(vendor, "ztools.zip.sha256"), "w").write(f"{zsha}  {zname}\n")
    doi = sorted(n for n in files if n in goc_set and _GOC_ZIP["z"].read(goc_by_name[n]) != files[n])
    them = sorted(n for n in order if n not in goc_set)
    print(f"[4] zip mới {zname}: {len(order)} mục ({len(them)} mới, {len(doi)} đổi), {len(data)} byte, {len(names)} phần, "
          f"sha256 {zsha}")

    # 5. Kiểm: ghép lại từ thư mục ra, sha, giải nén, so cây
    raw2, parts2, sha2 = ghep(vendor)
    if sha2 != zsha:
        sys.exit("LỖI: sha ghép lại khác")
    chk_zip = os.path.join(tam, "kiem.zip")
    open(chk_zip, "wb").write(raw2)
    with zipfile.ZipFile(chk_zip) as z:
        bad = z.testzip()
        if bad:
            sys.exit(f"LỖI: testzip {bad}")
        infos2 = z.infolist()
        z.extractall(os.path.join(tam, "kiem"))
    f2, d2 = cay(os.path.join(tam, "kiem"))
    if f2 != files or d2 != dirs:
        sys.exit(f"LỖI: cây giải nén khác cây mới: tệp {len(set(f2) ^ set(files))}, thư mục {len(d2 ^ dirs)}")
    # quyền tệp, cờ, thứ tự so với zip gốc
    quyen = [i.filename for i in infos2 if i.filename in goc_by_name and i.external_attr != goc_by_name[i.filename].external_attr]
    if quyen:
        sys.exit(f"LỖI: quyền tệp đổi: {quyen[:5]}")
    goc_order = [n for n in (i.filename for i in infos2) if n in goc_set]
    if goc_order != [i.filename for i in goc_infos]:
        sys.exit("LỖI: thứ tự mục gốc đổi")
    mt = {i.date_time for i in infos2}
    so = [i.filename for i in infos2 if i.filename.endswith(".so") or ".so." in i.filename]
    so_goc = [i.filename for i in goc_infos if i.filename.endswith(".so") or ".so." in i.filename]
    print(f"[5] ghép lại {len(parts2)} phần: sha256 khớp; testzip sạch; giải nén: {len(f2)} tệp, {len(d2)} thư mục, trùng cây "
          f"bước 2 từng byte; quyền tệp {len(infos2) - len(them)} mục gốc giữ nguyên; thứ tự mục gốc giữ nguyên; mtime {sorted(mt)}; "
          f"thư viện .so {len(so)}/{len(so_goc)}")
    print(json.dumps({"zip": zname, "sha256": zsha, "bytes": len(data),
                      "parts": {n: sha(open(os.path.join(vendor, n), "rb").read()) for n in names},
                      "sha256_file": sha(open(os.path.join(vendor, "ztools.zip.sha256"), "rb").read()),
                      "moi": them, "doi": doi}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
