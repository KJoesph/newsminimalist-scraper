"""Debug: open newsminimalist.com, dump HTML and screenshot."""
import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, channel="chrome")
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 1080},
        )
        page = await context.new_page()
        page.set_default_timeout(30000)

        print("Navigating to https://www.newsminimalist.com ...")
        try:
            response = await page.goto("https://www.newsminimalist.com", wait_until="domcontentloaded")
            print(f"Response status: {response.status if response else 'None'}")
            print(f"Page title: {await page.title()}")
        except Exception as e:
            print(f"Navigation error: {e}")

        # Wait for content
        await page.wait_for_timeout(5000)

        # Try waiting for common selectors
        try:
            await page.wait_for_selector("article, a[href], h2, h3, [class*=card], [class*=item]", timeout=8000)
            print("Found article-like elements!")
        except:
            print("No standard selectors found, continuing anyway...")

        # Screenshot
        await page.screenshot(path="debug_screenshot.png", full_page=True)
        print("Screenshot saved to debug_screenshot.png")

        # Dump HTML (first 10k chars)
        html = await page.content()
        print(f"\nHTML length: {len(html)}")
        with open("debug_page.html", "w", encoding="utf-8") as f:
            f.write(html)
        print("HTML saved to debug_page.html")

        # Try to find any links/articles
        articles = await page.evaluate("""() => {
            const items = [];
            // Try common article patterns
            document.querySelectorAll('a[href*="/article/"], a[href*="/news/"], article, [class*="card"], [class*="item"], h2 a, h3 a').forEach((el, i) => {
                if (i < 20) {
                    const link = el.href || el.closest('a')?.href || '';
                    items.push({
                        tag: el.tagName,
                        text: el.innerText?.substring(0, 200),
                        class: el.className,
                        href: link
                    });
                }
            });
            return items;
        }""")

        print(f"\nFound {len(articles)} article-like elements:")
        for i, a in enumerate(articles):
            print(f"\n  [{i}] {a['tag']}.{a['class'][:50]}")
            print(f"      text: {a['text'][:120]}")
            if a.get('href'):
                print(f"      href: {a['href'][:100]}")

        await browser.close()

asyncio.run(main())
