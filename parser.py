from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

from database import is_ad_sent, mark_ad_sent, get_all_active_subscriptions

async def parse_olx(query: str) -> list[dict]:
    url = f"https://www.olx.ua/uk/list/q-{query.replace("/add ", "").replace(' ', '-')}/"
    print(url)
    ads = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        await page.goto(url, timeout=60000)

        await page.wait_for_selector("div[data-cy='l-card']", timeout=15000)

        await page.evaluate("window.scrollBy(0, document.body.scrollHeight)")

        html = await page.content()
        await browser.close()

    soup = BeautifulSoup(html, "html.parser")

    cards = soup.find_all("div", {"data-cy": "l-card"})
    print(f"Знайдено карток: {len(cards)}")

    for card in cards[:10]:
        try:
            title_block = card.find("div", {"data-cy": "ad-card-title"})
            if not title_block:
                continue

            link_tag = title_block.find("a")
            title_tag = title_block.find("h4")

            if not link_tag or not title_tag:
                continue

            title = title_tag.text.strip()
            href = link_tag.get("href", "")

            if href.startswith("/"):
                ad_url = "https://www.olx.ua" + href
            else:
                ad_url = href

            ad_url = ad_url.split("?")[0]

            price_tag = title_block.find("p", {"data-testid": "ad-price"})
            price = price_tag.text.strip() if price_tag else "Ціна не вказана"

            img_tag = card.find("img")
            image = None
            if img_tag:
                src = img_tag.get("src", "")
                if src and "no_thumbnail" not in src:
                    image = src

            ads.append({
                "title": title,
                "price": price,
                "url":   ad_url,
                "image": image
            })

        except Exception as e:
            print(f"Помилка обробки картки: {e}")
            continue

    return ads

async def check_and_notify(bot):
    subscriptions = await get_all_active_subscriptions()

    for sub in subscriptions:
        user_id = sub["user_id"]
        query = sub["query"]

        ads = await parse_olx(query)

        for ad in ads:
            if await is_ad_sent(ad["url"], user_id):
                continue

            text = (
                f"🔔 <b>Нове оголошення по запиту «{query}»</b>\n\n"
                f"📌 {ad['title']}\n"
                f"💰 {ad['price']}\n"
                f"🔗 <a href='{ad['url']}'>Відкрити оголошення</a>"
            )

            try:
                if ad["image"]:
                    await bot.send_photo(
                        chat_id=user_id,
                        photo=ad["image"],
                        caption=text
                    )
                else:
                    await bot.send_message(
                        chat_id=user_id,
                        text=text
                    )

                await mark_ad_sent(ad["url"], user_id)

            except Exception:
                pass

if __name__ == "__main__":
    import asyncio

    async def test():
        results = await parse_olx("ноутбук")
        print(f"Знайдено: {len(results)} оголошень")
        for ad in results:
            print(f"  • {ad['title']} — {ad['price']}")
            print(f"    {ad['url']}")

    asyncio.run(test())