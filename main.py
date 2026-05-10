import time
import requests
from playwright.sync_api import sync_playwright
import os

# 从环境变量读取密钥（安全不泄密）
ZHIPU_API_KEY = os.environ.get("ZHIPU_API_KEY", "")
XIANYU_COOKIE = os.environ.get("XIANYU_COOKIE", "")

INTERVAL = 360  # 6分钟轮询一次，避免风控
KEYWORDS = ["雕母", "古钱币"]  # 你要监控的关键词

def analyze_image(image_url):
    """用智谱AI免费接口分析图片，判断是否为雕母"""
    if not ZHIPU_API_KEY:
        return "⚠️ 请先配置智谱API密钥"
    headers = {"Authorization": f"Bearer {ZHIPU_API_KEY}", "Content-Type": "application/json"}
    data = {
        "model": "glm-4v-flash",
        "messages": [{"role": "user", "content": [{"type": "text", "text": "判断这枚古钱币是否为雕母，只回答是/否+简要理由"}, {"type": "image_url", "image_url": {"url": image_url}}]}]
    }
    try:
        res = requests.post("https://open.bigmodel.cn/api/paas/v4/chat/completions", json=data, headers=headers)
        return res.json()["choices"][0]["message"]["content"]
    except Exception as e:
        return f"分析失败: {str(e)}"

def main():
    print("=== 闲鱼雕母监控启动成功 ===")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        # 加载闲鱼Cookie，保持登录状态
        if XIANYU_COOKIE:
            cookies = []
            for cookie in XIANYU_COOKIE.split("; "):
                if "=" in cookie:
                    name, value = cookie.split("=", 1)
                    cookies.append({"name": name, "value": value, "domain": ".2.taobao.com", "path": "/"})
            page.context.add_cookies(cookies)

        while True:
            print(f"\n[{time.ctime()}] 正在轮询...")
            for keyword in KEYWORDS:
                url = f"https://2.taobao.com/search.htm?q={keyword}&sort=new"
                page.goto(url, timeout=60000)
                items = page.locator(".item-wrap").all()[:5]  # 只看最新5个商品
                for item in items:
                    try:
                        img = item.locator("img").get_attribute("src")
                        title = item.locator(".title").inner_text()
                        price = item.locator(".price").inner_text()
                        print(f"发现商品: {title} | 价格: {price}")
                        result = analyze_image(img)
                        print(f"AI判断: {result}")
                        if "是" in result:
                            print("🔥 疑似雕母！请立即打开闲鱼查看！")
                    except:
                        continue
                print(f"等待{INTERVAL}秒后再次轮询...")
                time.sleep(INTERVAL)

if __name__ == "__main__":
    main()
