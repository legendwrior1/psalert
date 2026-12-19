import os
import sys
import requests

TCIN = "94967679"
ZIP = "10022"
RADIUS = 50
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "CHANGE-ME")
KEY = "9f36aeafbe60771e321a7cc95a78140772ab3e96"
HEADERS = {"User-Agent": "Mozilla/5.0"}
BASE = "https://redsky.target.com/redsky_aggregations/v1/web"


def nearby_stores():
    r = requests.get(
        f"{BASE}/nearby_stores_v1",
        params={"limit": 20, "within": RADIUS, "place": ZIP, "key": KEY},
        headers=HEADERS,
        timeout=20,
    )
    r.raise_for_status()
    stores = r.json()["data"]["nearby_stores"]["stores"]
    return [(s["store_id"], s.get("location_name", s["store_id"])) for s in stores]


def pickup_status(store_id):
    r = requests.get(
        f"{BASE}/product_summary_with_fulfillment_v1",
        params={
            "key": KEY,
            "tcins": TCIN,
            "store_id": store_id,
            "zip": ZIP,
            "state": "NY",
            "channel": "WEB",
        },
        headers=HEADERS,
        timeout=20,
    )
    r.raise_for_status()
    summary = r.json()["data"]["product_summaries"][0]
    opts = summary["fulfillment"]["store_options"]
    return opts[0]["order_pickup"]["availability_status"] if opts else "UNKNOWN"


def notify(msg):
    requests.post(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=msg.encode("utf-8"),
        headers={
            "Title": "PS5 in stock at Target",
            "Priority": "urgent",
            "Click": f"https://www.target.com/p/-/A-{TCIN}",
            "Tags": "video_game",
        },
        timeout=20,
    )


def main():
    hits = []
    for store_id, name in nearby_stores():
        try:
            status = pickup_status(store_id)
        except Exception as e:
            print(f"{name}: error {e}", file=sys.stderr)
            continue
        print(f"{name}: {status}")
        if status in ("IN_STOCK", "LIMITED_STOCK"):
            hits.append(name)
    if hits:
        notify("Pickup available at: " + ", ".join(hits))


if __name__ == "__main__":
    main()
