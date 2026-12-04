"""outbox/viewtrap/<날짜>/post.json 을 읽어 텔레그램에 사진 + 버튼, 이어서 분석 글을 보낸다.

post.json 형식:
{
  "photo": "cards.jpg",                # 같은 폴더의 이미지 (10MB 이하)
  "caption": "짧은 제목 한두 줄",        # 1024자 이하
  "button": {"title": "자세히 보기", "url": "https://claude.ai/artifact/..."},
  "text": "총평·동향 분석 (길면 여러 통으로 나뉨)"
}
토큰은 TELEGRAM_BOT_TOKEN 환경변수(워크플로에서 전용 봇 토큰을 넣어 줌).
"""
import json
import os
import sys
import time

import requests

from send_telegram import get_chat_id, send_text

API = "https://api.telegram.org/bot{token}/{method}"


def main(post_path: str) -> None:
    base = os.path.dirname(post_path)
    post = json.load(open(post_path, encoding="utf-8"))
    token = os.environ["TELEGRAM_BOT_TOKEN"].strip()
    chat_id = get_chat_id()
    btn = post.get("button") or {}
    markup = {"inline_keyboard": [[{"text": btn["title"], "url": btn["url"]}]]} if btn.get("url") else None

    with open(os.path.join(base, post["photo"]), "rb") as f:
        data = {"chat_id": chat_id, "caption": post.get("caption", "")[:1024]}
        if markup:
            data["reply_markup"] = json.dumps(markup, ensure_ascii=False)
        r = requests.post(API.format(token=token, method="sendPhoto"), data=data,
                          files={"photo": f}, timeout=60).json()
    if not r.get("ok"):
        # 사진이 너무 크면 파일(문서)로 다시 보냄
        with open(os.path.join(base, post["photo"]), "rb") as f:
            r = requests.post(API.format(token=token, method="sendDocument"), data=data,
                              files={"document": f}, timeout=60).json()
    if not r.get("ok"):
        raise RuntimeError(f"사진 발송 실패: {r.get('description')}")

    text = post.get("text", "").strip()
    chunks, cur = [], ""
    for para in text.split("\n\n"):
        if len(cur) + len(para) + 2 > 3900:
            chunks.append(cur)
            cur = para
        else:
            cur = f"{cur}\n\n{para}" if cur else para
    if cur:
        chunks.append(cur)
    for i, c in enumerate(chunks):
        time.sleep(1)
        last = i == len(chunks) - 1
        send_text(c, button_title=btn.get("title") if last else None, url=btn.get("url") if last else None)
    print(f"sent photo + {len(chunks)} message(s) from {post_path}")


if __name__ == "__main__":
    main(sys.argv[1])
