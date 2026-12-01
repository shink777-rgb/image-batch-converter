# -*- coding: utf-8 -*-
"""
이미지 일괄 변환기 (폴더 단위)
- HEIC/HEIF, JPG, PNG, BMP, GIF, TIFF, WEBP → JPG / PNG / WEBP / BMP / TIFF
- 하위 폴더 포함, 폴더 구조 유지, 크기 조절, EXIF 유지, 자동 회전
- 모든 처리는 내 PC 안에서만 이루어집니다 (외부 전송 없음)

작성자: SHINK777
필요 라이브러리: pip install pillow pillow-heif
"""

import os
import sys
import threading
import time
from pathlib import Path

from PIL import Image, ImageOps

# HEIC 지원 (pillow-heif 설치 시 자동 활성화)
try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
    HEIC_OK = True
except Exception:
    HEIC_OK = False

APP_TITLE = "이미지 일괄 변환기 v1.0  -  SHINK777"

INPUT_EXTS = {".heic", ".heif", ".jpg", ".jpeg", ".png", ".bmp",
              ".gif", ".tif", ".tiff", ".webp"}

OUTPUT_FORMATS = {
    "JPG":  ("JPEG", ".jpg"),
    "PNG":  ("PNG", ".png"),
    "WEBP": ("WEBP", ".webp"),
    "BMP":  ("BMP", ".bmp"),
    "TIFF": ("TIFF", ".tif"),
}


# ───────────────────────── 변환 핵심 로직 ─────────────────────────
def find_images(src_dir: Path, recursive: bool, only_exts=None):
    exts = only_exts or INPUT_EXTS
    it = src_dir.rglob("*") if recursive else src_dir.glob("*")
    files = [p for p in it if p.is_file() and p.suffix.lower() in exts]
    files.sort()
    return files


def unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    i = 1
    while True:
        cand = path.with_name(f"{path.stem}_{i}{path.suffix}")
        if not cand.exists():
            return cand
        i += 1


def convert_one(src: Path, dst: Path, fmt_key: str, quality: int,
                max_side: int, keep_exif: bool, auto_rotate: bool):
    pil_fmt, _ = OUTPUT_FORMATS[fmt_key]
    with Image.open(src) as im:
        exif = im.info.get("exif") if keep_exif else None
        if auto_rotate:
            im = ImageOps.exif_transpose(im)
        if max_side and max(im.size) > max_side:
            im.thumbnail((max_side, max_side), Image.LANCZOS)

        # JPG/BMP는 투명도 미지원 → 흰 배경으로 합성
        if pil_fmt in ("JPEG", "BMP"):
            if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
                im = im.convert("RGBA")
                bg = Image.new("RGB", im.size, (255, 255, 255))
                bg.paste(im, mask=im.split()[-1])
                im = bg
            elif im.mode != "RGB":
                im = im.convert("RGB")

        params = {}
        if pil_fmt in ("JPEG", "WEBP"):
            params["quality"] = quality
        if pil_fmt == "JPEG":
            params["optimize"] = True
        if exif and pil_fmt in ("JPEG", "WEBP", "PNG", "TIFF"):
            # 자동 회전 후에는 방향 태그를 1로 초기화해 이중 회전 방지
            if auto_rotate:
                try:
                    ex = Image.Exif()
                    ex.load(exif)
                    ex[0x0112] = 1
                    exif = ex.tobytes()
                except Exception:
                    pass
            params["exif"] = exif

        dst.parent.mkdir(parents=True, exist_ok=True)
        im.save(dst, pil_fmt, **params)


def run_batch(opts, on_progress=None, on_log=None, stop_event=None):
    """opts: dict(src, dst, recursive, keep_tree, fmt, quality, max_side,
    keep_exif, auto_rotate, exists('skip'|'rename'|'overwrite'), heic_only)"""
    log = on_log or (lambda s: None)
    src = Path(opts["src"])
    dst_root = Path(opts["dst"])
    only = {".heic", ".heif"} if opts.get("heic_only") else None
    files = find_images(src, opts["recursive"], only)
    # 출력 폴더가 입력 폴더 안에 있으면 그 안의 파일은 제외
    try:
        dst_res = dst_root.resolve()
        files = [f for f in files if dst_res not in f.resolve().parents]
    except Exception:
        pass

    total = len(files)
    ok = skip = fail = 0
    log(f"대상 파일 {total}개 발견")
    _, ext = OUTPUT_FORMATS[opts["fmt"]]
    t0 = time.time()

    for i, f in enumerate(files, 1):
        if stop_event and stop_event.is_set():
            log("⏹ 사용자가 중지했습니다.")
            break
        rel = f.relative_to(src) if opts["keep_tree"] else Path(f.name)
        out = (dst_root / rel).with_suffix(ext)
        try:
            if out.exists():
                if opts["exists"] == "skip":
                    skip += 1
                    log(f"건너뜀(이미 있음): {rel}")
                    if on_progress:
                        on_progress(i, total)
                    continue
                if opts["exists"] == "rename":
                    out = unique_path(out)
            if f.suffix.lower() in (".heic", ".heif") and not HEIC_OK:
                raise RuntimeError("HEIC 지원 라이브러리(pillow-heif)가 설치되지 않았습니다")
            convert_one(f, out, opts["fmt"], opts["quality"], opts["max_side"],
                        opts["keep_exif"], opts["auto_rotate"])
            ok += 1
            log(f"✔ {rel}  →  {out.name}")
        except Exception as e:
            fail += 1
            log(f"✖ 실패: {rel}  ({e})")
        if on_progress:
            on_progress(i, total)

    el = time.time() - t0
    log(f"── 완료: 성공 {ok} / 건너뜀 {skip} / 실패 {fail}  (소요 {el:.1f}초)")
    return ok, skip, fail


# ───────────────────────── GUI ─────────────────────────
def run_gui():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox

    root = tk.Tk()
    root.title(APP_TITLE)
    root.geometry("760x620")
    root.minsize(680, 560)

    try:
        style = ttk.Style()
        if "vista" in style.theme_names():
            style.theme_use("vista")
    except Exception:
        pass

    v_src = tk.StringVar()
    v_dst = tk.StringVar()
    v_auto_dst = tk.BooleanVar(value=True)
    v_recursive = tk.BooleanVar(value=True)
    v_keep_tree = tk.BooleanVar(value=True)
    v_heic_only = tk.BooleanVar(value=False)
    v_fmt = tk.StringVar(value="JPG")
    v_quality = tk.IntVar(value=92)
    v_resize = tk.BooleanVar(value=False)
    v_max_side = tk.IntVar(value=1920)
    v_keep_exif = tk.BooleanVar(value=True)
    v_auto_rotate = tk.BooleanVar(value=True)
    v_exists = tk.StringVar(value="rename")
    stop_event = threading.Event()

    pad = {"padx": 8, "pady": 4}

    # 폴더 선택
    f1 = ttk.LabelFrame(root, text=" 폴더 ")
    f1.pack(fill="x", **pad)
    f1.columnconfigure(1, weight=1)

    def pick_src():
        d = filedialog.askdirectory(title="변환할 사진 폴더 선택")
        if d:
            d = os.path.normpath(d)
            v_src.set(d)
            if v_auto_dst.get():
                v_dst.set(str(Path(d) / "변환결과"))

    def pick_dst():
        d = filedialog.askdirectory(title="저장할 폴더 선택")
        if d:
            v_dst.set(os.path.normpath(d))
            v_auto_dst.set(False)

    ttk.Label(f1, text="입력 폴더").grid(row=0, column=0, sticky="w", **pad)
    ttk.Entry(f1, textvariable=v_src).grid(row=0, column=1, sticky="ew", **pad)
    ttk.Button(f1, text="찾아보기…", command=pick_src).grid(row=0, column=2, **pad)
    ttk.Label(f1, text="출력 폴더").grid(row=1, column=0, sticky="w", **pad)
    ttk.Entry(f1, textvariable=v_dst).grid(row=1, column=1, sticky="ew", **pad)
    ttk.Button(f1, text="찾아보기…", command=pick_dst).grid(row=1, column=2, **pad)
    ttk.Checkbutton(f1, text="출력 폴더 자동 지정 (입력폴더\\변환결과)",
                    variable=v_auto_dst).grid(row=2, column=1, sticky="w", padx=8)

    ff = ttk.Frame(f1)
    ff.grid(row=3, column=0, columnspan=3, sticky="w", **pad)
    ttk.Checkbutton(ff, text="하위 폴더 포함", variable=v_recursive).pack(side="left", padx=4)
    ttk.Checkbutton(ff, text="폴더 구조 유지", variable=v_keep_tree).pack(side="left", padx=12)
    ttk.Checkbutton(ff, text="HEIC/HEIF 파일만", variable=v_heic_only).pack(side="left", padx=12)

    # 변환 옵션
    f2 = ttk.LabelFrame(root, text=" 변환 옵션 ")
    f2.pack(fill="x", **pad)

    r = ttk.Frame(f2); r.pack(fill="x", **pad)
    ttk.Label(r, text="출력 형식").pack(side="left")
    for k in OUTPUT_FORMATS:
        ttk.Radiobutton(r, text=k, value=k, variable=v_fmt).pack(side="left", padx=6)

    r = ttk.Frame(f2); r.pack(fill="x", **pad)
    ttk.Label(r, text="화질(JPG/WEBP)").pack(side="left")
    q_lbl = ttk.Label(r, text="92", width=4)
    ttk.Scale(r, from_=50, to=100, variable=v_quality, length=260,
              command=lambda v: q_lbl.config(text=str(int(float(v))))).pack(side="left", padx=6)
    q_lbl.pack(side="left")

    r = ttk.Frame(f2); r.pack(fill="x", **pad)
    ttk.Checkbutton(r, text="크기 줄이기 — 긴 변 최대", variable=v_resize).pack(side="left")
    ttk.Spinbox(r, from_=100, to=10000, increment=100, textvariable=v_max_side,
                width=7).pack(side="left", padx=4)
    ttk.Label(r, text="px").pack(side="left")

    r = ttk.Frame(f2); r.pack(fill="x", **pad)
    ttk.Checkbutton(r, text="촬영정보(EXIF) 유지", variable=v_keep_exif).pack(side="left")
    ttk.Checkbutton(r, text="사진 방향 자동 보정", variable=v_auto_rotate).pack(side="left", padx=16)

    r = ttk.Frame(f2); r.pack(fill="x", **pad)
    ttk.Label(r, text="같은 이름 파일이 있으면").pack(side="left")
    for txt, val in (("새 이름으로 저장", "rename"), ("건너뛰기", "skip"), ("덮어쓰기", "overwrite")):
        ttk.Radiobutton(r, text=txt, value=val, variable=v_exists).pack(side="left", padx=6)

    # 실행
    f3 = ttk.Frame(root); f3.pack(fill="x", **pad)
    pb = ttk.Progressbar(f3, mode="determinate")
    pb.pack(side="left", fill="x", expand=True, padx=(0, 8))
    p_lbl = ttk.Label(f3, text="0 / 0", width=12)
    p_lbl.pack(side="left")
    btn_start = ttk.Button(f3, text="▶ 변환 시작")
    btn_start.pack(side="left", padx=4)
    btn_stop = ttk.Button(f3, text="■ 중지", state="disabled", command=stop_event.set)
    btn_stop.pack(side="left")

    # 로그
    f4 = ttk.LabelFrame(root, text=" 진행 기록 ")
    f4.pack(fill="both", expand=True, **pad)
    txt = tk.Text(f4, height=10, wrap="none", font=("Consolas", 9))
    sb = ttk.Scrollbar(f4, command=txt.yview)
    txt.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    txt.pack(fill="both", expand=True)

    status = ttk.Label(root, anchor="w",
                       text=("HEIC 지원: 사용 가능 ✔" if HEIC_OK else
                             "HEIC 지원: 꺼짐 ✖ (pillow-heif 설치 필요)") + "   |   작성자 SHINK777")
    status.pack(fill="x", padx=8, pady=(0, 6))

    def log(s):
        root.after(0, lambda: (txt.insert("end", s + "\n"), txt.see("end")))

    def progress(i, n):
        def _u():
            pb.config(maximum=max(n, 1), value=i)
            p_lbl.config(text=f"{i} / {n}")
        root.after(0, _u)

    def done(res):
        btn_start.config(state="normal")
        btn_stop.config(state="disabled")
        ok, skip, fail = res
        if messagebox.askyesno("완료", f"변환 완료\n\n성공 {ok}  /  건너뜀 {skip}  /  실패 {fail}\n\n출력 폴더를 열까요?"):
            try:
                os.startfile(v_dst.get())  # Windows
            except Exception:
                pass

    def start():
        src, dst = v_src.get().strip(), v_dst.get().strip()
        if not src or not Path(src).is_dir():
            messagebox.showwarning("확인", "입력 폴더를 선택하세요.")
            return
        if not dst:
            messagebox.showwarning("확인", "출력 폴더를 지정하세요.")
            return
        opts = dict(src=src, dst=dst, recursive=v_recursive.get(),
                    keep_tree=v_keep_tree.get(), fmt=v_fmt.get(),
                    quality=int(v_quality.get()),
                    max_side=int(v_max_side.get()) if v_resize.get() else 0,
                    keep_exif=v_keep_exif.get(), auto_rotate=v_auto_rotate.get(),
                    exists=v_exists.get(), heic_only=v_heic_only.get())
        txt.delete("1.0", "end")
        stop_event.clear()
        btn_start.config(state="disabled")
        btn_stop.config(state="normal")

        def worker():
            res = run_batch(opts, progress, log, stop_event)
            root.after(0, lambda: done(res))
        threading.Thread(target=worker, daemon=True).start()

    btn_start.config(command=start)

    if not HEIC_OK:
        log("※ HEIC 변환을 하려면 명령 프롬프트에서  pip install pillow-heif  를 실행하세요.")
    root.mainloop()


if __name__ == "__main__":
    run_gui()
