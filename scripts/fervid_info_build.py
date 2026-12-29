# -*- coding: utf-8 -*-
"""팀퍼비드 정보성 글 산출물 빌더 (/팀퍼비드정보성 전용)

사용: python fervid_info_build.py <content.py 경로>

content.py 에 정의할 값
  FOLDER   : 출력 폴더 (예: D:\\업무\\팀퍼비드_블로그\\정보성16_바디킷 [완료])
  THUMB    : {"car","line1","line2","photo","mosaic":"x0,y0,x1,y1" 또는 "0,0,0,0","extra":[...]}
  TITLE, SUBTITLE, INTRO[문단], OUTRO[문단], TIPS_TITLE, TIPS[항목], CTA[문단], HASHTAGS[태그], ZIP(파일명)
  BODY     : ("h", 소제목) / ("p", 문단) / ("img", 번호, 라벨, 원본 절대경로, 부제목, [문단...])
             도식은 fervid_infographic.py 로 만든 PNG 경로를 img 원본으로 넣는다.

만드는 것: _upload(승인 로고 합성, NN_라벨.jpg) · 00_썸네일_800x800.jpg · 블로그_본문_v3.1.md
          · 블로그_네이버복사용.txt · 블로그_미리보기.html · 글자수/금지표현 검사 · ZIP(_조사자료 제외)
"""
import json, os, re, subprocess, sys, zipfile, html, importlib.util, tempfile
for _st in (sys.stdout, sys.stderr):
    try: _st.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

if len(sys.argv) < 2:
    sys.exit("사용: python fervid_info_build.py <content.py 경로>")
spec = importlib.util.spec_from_file_location("content", sys.argv[1])
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)

AG = os.environ.get("CLAUDE_PLUGIN_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGO = os.path.join(AG, "assets", "fervid_logo.png")
FOLDER = C.FOLDER; UP = os.path.join(FOLDER, "_upload")
os.makedirs(FOLDER, exist_ok=True)
imgs = [b for b in C.BODY if b[0] == "img"]
def up(b): return f"{b[1]:02d}_{b[2]}.jpg"

missing = [b[3] for b in imgs if not os.path.exists(b[3])]
if missing:
    sys.exit("원본 사진 없음:\n" + "\n".join(missing))

# 0) 무브모터스 자료 차단 (2026-12-23: '차량 작업 사진' 폴더가 무브모터스 자료로 확정됨)
BANNED = ["차량 작업 사진", "블로그 업로드 사진", "무브", "move_am", "movemotors"]
def _norm(p): return p.replace("\\", "/").lower()
ban_hit = [b[3] for b in imgs + [("img", 0, "", C.THUMB["photo"])] if any(k.lower() in _norm(b[3]) for k in BANNED)]
if ban_hit:
    sys.exit("무브모터스 자료 폴더 사진이 들어 있어 빌드를 중단합니다:\n" + "\n".join(ban_hit))

# 1) 승인 로고 합성 → _upload  (팀퍼비드 블로그에서 받은 _blogsrc 사진은 이미 로고가 있어 그대로 복사)
os.makedirs(UP, exist_ok=True)
for f in os.listdir(UP): os.remove(os.path.join(UP, f))
def _is_blog(p): return "/_blogsrc/" in _norm(p)
from PIL import Image as _Im
for b in imgs:
    if _is_blog(b[3]):
        _Im.open(b[3]).convert("RGB").save(os.path.join(UP, up(b)), quality=95)
tj = os.path.join(tempfile.gettempdir(), "fervid_logo_targets_" + os.path.basename(FOLDER) + ".json")
json.dump([{"path": b[3], "out": os.path.join(UP, up(b))} for b in imgs if not _is_blog(b[3])],
          open(tj, "w", encoding="utf-8"), ensure_ascii=False)
r = subprocess.run([sys.executable, os.path.join(AG, "scripts", "logo_watermark.py"), LOGO, tj],
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
print(r.stdout[-1500:], r.stderr[-500:])

# 2) 썸네일
T = C.THUMB
r = subprocess.run([sys.executable, os.path.join(AG, "scripts", "fervid_thumbnail.py"), T["photo"], "--car", T["car"],
                    "--line1", T["line1"], "--line2", T.get("line2", ""), "--mosaic", T.get("mosaic", "0,0,0,0"),
                    *T.get("extra", []), "--out", os.path.join(FOLDER, "00_썸네일_800x800.jpg")],
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
print("thumb:", r.stdout.strip(), r.stderr[-300:])

# 3) MD (편집용)
L = ["━━━━━━━━━━━━━━━━━━━━━━━━━━━", "📌 썸네일 타이틀 (포토샵 편집용 — 발행 시 제외)",
     f"· 상단 문구  : {T['car']}", f"· 메인 작업명 : {T['line1']}", f"· 메인 작업명 : {T.get('line2','')}",
     "━━━━━━━━━━━━━━━━━━━━━━━━━━━", "", f"# {C.TITLE}", "", C.SUBTITLE, "", "───────────────────", ""]
L += [p + "\n" for p in C.INTRO]
for b in C.BODY:
    if b[0] == "h": L += ["───────────────────", "", f"## {b[1]}", ""]
    elif b[0] == "p": L += [b[1] + "\n"]
    else: L += [f"**[사진 {b[1]} — {b[4]}]** _({up(b)})_  ← 편집 표시, 발행 시 제외", ""] + [p + "\n" for p in b[5]]
L += ["───────────────────", "", "## 정리하며", ""] + [p + "\n" for p in C.OUTRO]
L += [f"## {C.TIPS_TITLE}", ""] + [f"- {t}" for t in C.TIPS] + [""]
L += ["───────────────────", ""] + [p + "\n" for p in C.CTA]
L += ["───────────────────", "", "### 사진 첨부 순서 체크리스트 (편집용 — 발행 시 제외)",
      "(업로드는 `_upload\\` 안의 같은 파일명 사진을 사용하세요 — 승인 로고가 합성된 최종본입니다.)", "",
      "| 순서 | 파일명 | 원본 | 섹션 부제목 |", "|---|---|---|---|"]
L += [f"| {b[1]} | {up(b)} | {os.path.basename(b[3].replace(chr(92), '/'))} | {b[4]} |" for b in imgs]
L += ["", " ".join(C.HASHTAGS), ""]
open(os.path.join(FOLDER, "블로그_본문_v3.1.md"), "w", encoding="utf-8").write("\n".join(L))

# 4) TXT (네이버 붙여넣기용)
X = [C.TITLE, "", C.SUBTITLE, ""] + [p + "\n" for p in C.INTRO]
for b in C.BODY:
    if b[0] == "h": X += [f"■ {b[1]}", ""]
    elif b[0] == "p": X += [b[1] + "\n"]
    else: X += [f"[📷 {up(b)} 삽입 위치 — 이 줄은 지우고 사진 넣기]", ""] + [p + "\n" for p in b[5]]
X += ["■ 정리하며", ""] + [p + "\n" for p in C.OUTRO] + [f"■ {C.TIPS_TITLE}", ""] + [f"· {t}" for t in C.TIPS] + [""]
X += [p + "\n" for p in C.CTA] + [" ".join(C.HASHTAGS)]
open(os.path.join(FOLDER, "블로그_네이버복사용.txt"), "w", encoding="utf-8-sig").write("\n".join(X))

# 5) HTML 미리보기
e = html.escape; H = []
for p in C.INTRO: H.append(f"<p>{e(p)}</p>")
for b in C.BODY:
    if b[0] == "h": H.append(f"<h2>{e(b[1])}</h2>")
    elif b[0] == "p": H.append(f"<p>{e(b[1])}</p>")
    else:
        H.append(f'<figure><img src="_upload/{up(b)}" alt="{e(b[4])}" loading="lazy"></figure>')
        H += [f"<p>{e(p)}</p>" for p in b[5]]
H.append("<h2>정리하며</h2>"); H += [f"<p>{e(p)}</p>" for p in C.OUTRO]
H.append(f"<h2>{e(C.TIPS_TITLE)}</h2><ul>" + "".join(f"<li>{e(t)}</li>" for t in C.TIPS) + "</ul>")
H.append('<div class="cta">' + "".join(f"<p>{e(p).replace(chr(10), '<br>')}</p>" for p in C.CTA) + "</div>")
H.append(f'<p class="tags">{e(" ".join(C.HASHTAGS))}</p>')
page = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>팀퍼비드 블로그 미리보기</title><style>
:root{{--bg:#fff;--fg:#222;--sub:#666;--line:#e5e5e5;--acc:#c8102e}}
@media (prefers-color-scheme:dark){{:root{{--bg:#16171a;--fg:#e8e8e8;--sub:#9a9a9a;--line:#333;--acc:#ff4d5e}}}}
body{{margin:0;background:var(--bg);color:var(--fg);font-family:'Noto Sans KR','Malgun Gothic',sans-serif}}
main{{max-width:800px;margin:0 auto;padding:32px 16px 80px}}
h1{{font-size:26px;line-height:1.45;margin:0 0 8px;word-break:keep-all}} .sub{{color:var(--sub);margin:0 0 28px;word-break:keep-all}}
h2{{font-size:20px;margin:44px 0 16px;padding-left:12px;border-left:4px solid var(--acc);word-break:keep-all}}
p,li{{font-size:17px;line-height:1.9;word-break:keep-all;overflow-wrap:break-word}}
figure{{margin:28px 0 14px}} img{{width:100%;height:auto;display:block;border-radius:6px}}
.cta{{margin-top:40px;padding:20px;border:1px solid var(--line);border-radius:8px}} .tags{{color:var(--acc);font-size:15px;margin-top:32px}}
</style></head><body><main><img src="00_썸네일_800x800.jpg" alt="썸네일" style="max-width:400px;margin:0 auto 24px">
<h1>{e(C.TITLE)}</h1><p class="sub">{e(C.SUBTITLE)}</p>
{chr(10).join(H)}
</main></body></html>"""
open(os.path.join(FOLDER, "블로그_미리보기.html"), "w", encoding="utf-8").write(page)

# 6) 글자수 + 금지표현 검사
ns = lambda s: len(re.sub(r"\s", "", s))
body_txt = "".join(C.INTRO) + "".join("".join(b[5]) if b[0] == "img" else (b[1] if b[0] == "p" else "") for b in C.BODY) \
    + "".join(C.OUTRO) + "".join(C.TIPS) + "".join(C.CTA)
print("total(no space):", ns(body_txt))
for b in imgs: print(f"  {up(b)} {ns(''.join(b[5]))}")
bad = re.findall(r"사진상|보입니다|보여 줍니다|확인할 수 있|확인되었|듯[ ,.]|추정|짐작|오너|무브|기장|010-|move_am|Team FERVID|Team_FERVID|자료 기준|임의로|개구부|둘레", body_txt + " ".join(C.HASHTAGS))
print("금지표현:", bad or "없음")

# 7) ZIP (_조사자료 제외)
zp = os.path.join(FOLDER, getattr(C, "ZIP", "팀퍼비드_정보성.zip"))
if os.path.exists(zp): os.remove(zp)
with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
    for root, dirs, files in os.walk(FOLDER):
        dirs[:] = [d for d in dirs if d != "_조사자료"]
        for f in files:
            fp = os.path.join(root, f)
            if fp != zp: z.write(fp, os.path.relpath(fp, FOLDER))
print("zip:", zp, len(zipfile.ZipFile(zp).namelist()))
