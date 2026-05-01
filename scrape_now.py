"""Scrape newsminimalist.com articles with scores >= 4."""
import asyncio
import re
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, channel="chrome")
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 1080},
        )
        page = await context.new_page()
        page.set_default_timeout(30000)

        print("Fetching newsminimalist.com ...")
        await page.goto("https://www.newsminimalist.com", wait_until="domcontentloaded")
        await page.wait_for_timeout(5000)

        # Wait for article summaries to appear
        try:
            await page.wait_for_selector("summary", timeout=10000)
        except:
            pass

        articles = await page.evaluate("""() => {
            const results = [];
            document.querySelectorAll('summary').forEach(el => {
                const text = el.innerText.trim();
                const scoreMatch = text.match(/^\\[([\\d.]+)\\]/);
                if (!scoreMatch) return;

                const score = parseFloat(scoreMatch[1]);
                // Get lines: first line is "[score]", rest is the article info
                const lines = text.split('\\n').map(l => l.trim()).filter(Boolean);
                const titleLine = lines[1] || '';
                // Title is everything before the first "(" that has source info
                const timeMatch = titleLine.match(/\\b(\\d+[hmd]|\\d+h\\s*ago)\\b/i);
                const timeStr = timeMatch ? timeMatch[0] : '';
                const title = titleLine
                    .replace(/\\b\\d+[hmd]\\b/i, '')
                    .replace(/\\d+h\\s*ago/i, '')
                    .replace(/\\(.*?\\)$/, '')
                    .trim();

                // Find the source link
                const sourceLink = el.closest('li')?.querySelector('a[href^="http"]');
                const href = sourceLink?.href || '';

                const sourceMatch = titleLine.match(/\\(([^)]+)\\)/);
                const sourceInfo = sourceMatch ? sourceMatch[1] : '';

                results.push({
                    score: score,
                    title: title,
                    source: sourceInfo,
                    href: href,
                    time: timeStr,
                    fullText: text.substring(0, 300)
                });
            });
            return results;
        }""")

        await browser.close()

        # Filter score >= 4
        filtered = [a for a in articles if a['score'] >= 4]
        filtered.sort(key=lambda x: x['score'], reverse=True)

        print(f"\n=== NewsMinimalist 今日新闻 (评分 ≥ 4) ===")
        print(f"总计抓取 {len(articles)} 条，过滤后 {len(filtered)} 条\n")

        for i, a in enumerate(filtered, 1):
            print(f"{i}. [{a['score']}] {a['title']}")
            if a['source']:
                print(f"   来源: {a['source']} | 时间: {a['time']}")
            if a['href']:
                print(f"   链接: {a['href']}")
            print()

        # Also save to JSON
        import json
        with open("news_2026-05-01.json", "w", encoding="utf-8") as f:
            json.dump(filtered, f, ensure_ascii=False, indent=2)
        print(f"已保存到 news_2026-05-01.json")

asyncio.run(main())
