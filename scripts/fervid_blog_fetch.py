# -*- coding: utf-8 -*-
"""팀퍼비드 네이버 블로그(y2k4209) 기발행 글에서 본문 텍스트와 사진을 내려받는다.

사용:
  python fervid_blog_fetch.py titles <출력폴더>              # 전체 글 제목 목록(titles.tsv: logNo, 제목, 날짜)
  python fervid_blog_fetch.py post <출력폴더> <logNo> [...]   # 글마다 <출력폴더>/_blogsrc/<logNo>/ 에 본문.txt + NN.jpg

- 팀퍼비드 본인 블로그 사진이라 팀퍼비드 자료로 쓸 수 있다(사장님 허락 2026-12-23).
- 사진에는 이미 팀퍼비드 로고가 들어 있으므로, fervid_info_build.py 는 경로에 '/_blogsrc/' 가 있으면 로고를 다시 넣지 않는다.
- 00.jpg 는 대개 그 글의 썸네일(글자 들어간 이미지)이라 본문 사진으로 쓰지 않는다.
- 본문.txt 는 그 작업에서 실제로 한 일의 근거 자료다. 글에 없는 사실을 지어내지 않는다.
"""
import os, re, sys, time, urllib.parse, urllib.request

UA = {"User-Agent": "Mozilla/5.0", "Referer": "https://blog.naver.com/"}
BLOG = "y2k4209"

def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read()

def titles(out):
    rows = []
    for p in range(1, 200):
        u = (f"https://blog.naver.com/PostTitleListAsync.naver?blogId={BLOG}&viewdate=&currentPage={p}"
             "&categoryNo=&parentCategoryNo=&countPerPage=30")
        r = get(u).decode("utf-8", "ignore").replace("\\'", "'")
        items = re.findall(r'"logNo":"(\d+)","title":"(.*?)".*?"addDate":"(.*?)"', r)
        if not items: break
        rows += [(n, urllib.parse.unquote_plus(t), d) for n, t, d in items]
        time.sleep(0.3)
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "titles.tsv"), "w", encoding="utf-8").write("\n".join("\t".join(x) for x in rows))
    print(len(rows), "건 →", os.path.join(out, "titles.tsv"))

def post(out, no):
    h = get(f"https://blog.naver.com/PostView.naver?blogId={BLOG}&logNo={no}&redirect=Dlog&widgetTypeCall=true").decode("utf-8", "ignore")
    d = os.path.join(out, "_blogsrc", no); os.makedirs(d, exist_ok=True)
    title = re.search(r'<meta property="og:title" content="([^"]*)"', h)
    texts = re.findall(r'<p class="se-text-paragraph[^"]*"[^>]*>(.*?)</p>', h, re.S)
    clean = [re.sub(r"<[^>]+>", "", t).replace("&nbsp;", " ").strip() for t in texts]
    imgs = re.findall(r'data-lazy-src="(https://postfiles\.pstatic\.net/[^"]+)"', h)
    with open(os.path.join(d, "본문.txt"), "w", encoding="utf-8") as f:
        f.write(f"logNo {no}\n제목: {title.group(1) if title else ''}\n사진 {len(imgs)}장 (00=썸네일)\n\n")
        f.write("\n".join(c for c in clean if c))
    for i, u in enumerate(imgs):
        fp = os.path.join(d, f"{i:02d}.jpg")
        if not os.path.exists(fp):
            open(fp, "wb").write(get(urllib.parse.quote(u.split("?")[0], safe=":/%") + "?type=w966")); time.sleep(0.15)
    print(no, len(imgs), "장 →", d)

if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    if sys.argv[1] == "titles": titles(sys.argv[2])
    else:
        for n in sys.argv[3:]: post(sys.argv[2], n)
