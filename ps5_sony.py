import os
import re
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
        print("Sony: page not readable, skipping")
        return
    low = html.lower()
    n_unavail = low.count("currently unavailable")
    n_cart = low.count("add to cart")
    schema = re.findall(
        r"schema\.org/(InStock|OutOfStock|SoldOut|PreOrder|LimitedAvailability|BackOrder|Discontinued)",
        html,
        re.I,
    )
    print(f"Sony: unavailable_count={n_unavail} cart_count={n_cart} schema={schema}")
    for m in list(re.finditer("currently unavailable", low))[:2]:
        print("Sony ctx:", html[max(0, m.start() - 80): m.end() + 40].replace("\n", " "))

    if schema:
        in_stock = any(s.lower() in ("instock", "limitedavailability") for s in schema)
    else:
        in_stock = n_unavail == 0 and n_cart > 0
    print(f"Sony: in_stock={in_stock}")
    if in_stock:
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
