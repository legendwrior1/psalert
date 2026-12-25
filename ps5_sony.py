import os
import sys
import requests

URL = "https://direct.playstation.com/en-us/buy-consoles/playstation5-digital-edition-console-825-gb"
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "CHANGE-ME")
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "en-US,en;q=0.9",
}


def main():
    try:
        r = requests.get(URL, headers=HEADERS, timeout=30)
    except Exception as e:
        print(f"Sony: request failed {e}")
        return
    html = r.text
    print(f"Sony: HTTP {r.status_code}, {len(html)} chars")
    if r.status_code != 200 or "825" not in html:
        print("Sony: page not readable, skipping (possibly blocked)")
        return
    low = html.lower()
    unavailable = "currently unavailable" in low
    can_buy = "add to cart" in low
    print(f"Sony: unavailable_text={unavailable}, add_to_cart_text={can_buy}")
    if can_buy and not unavailable:
        requests.post(
            f"https://ntfy.sh/{NTFY_TOPIC}",
            data=b"PS5 Digital Edition may be available to ship from Sony. Check now.",
            headers={
                "Title": "PS5 Digital at PlayStation Direct",
                "Priority": "urgent",
                "Click": URL,
                "Tags": "video_game",
            },
            timeout=20,
        )


if __name__ == "__main__":
    main()
