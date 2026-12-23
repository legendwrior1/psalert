import os
import sys
import time
import requests

PRODUCTS = {
    "94967679": "PS5 Fortnite Flowering Chaos bundle",
    "94961316": "PS5 Digital Edition console",
}
ZIP = "10022"
RADIUS = 50
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "CHANGE-ME")
KEY = "9f36aeafbe60771e321a7cc95a78140772ab3e96"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148",
    "Accept": "application/json",
}
BASE = "https://redsky.target.com/redsky_aggregations/v1/web"


def get(path, params):
    for attempt in range(3):
        r = requests.get(f"{BASE}/{path}", params=params, headers=HEADERS, timeout=20)
        if r.status_code == 200:
            return r.json()
        print(f"{path}: HTTP {r.status_code}, retry {attempt + 1}", file=sys.stderr)
        time.sleep(4 * (attempt + 1))
    return None


def nearby_stores():
    data = get("nearby_stores_v1", {"limit": 20, "within": RADIUS, "place": ZIP, "key": KEY})
    if not data:
        return []
    stores = data["data"]["nearby_stores"]["stores"]
    return [(s["store_id"], s.get("location_name", s["store_id"])) for s in stores]


def pickup_statuses(store_id):
    """Returns {tcin: status} for all products at one store."""
    data = get(
        "product_summary_with_fulfillment_v1",
        {
            "key": KEY,
            "tcins": ",".join(PRODUCTS),
            "store_id": store_id,
            "zip": ZIP,
            "state": "NY",
            "channel": "WEB",
        },
    )
    if not data:
        return {}
    out = {}
    summaries = data["data"]["product_summaries"]
    for i, s in enumerate(summaries):
        tcin = str(s.get("tcin") or list(PRODUCTS)[i])
        opts = s["fulfillment"]["store_options"]
        out[tcin] = opts[0]["order_pickup"]["availability_status"] if opts else "UNKNOWN"
    return out


def notify(tcin, stores):
    requests.post(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=("Pickup available at: " + ", ".join(stores)).encode("utf-8"),
        headers={
            "Title": f"In stock: {PRODUCTS[tcin]}",
            "Priority": "urgent",
            "Click": f"https://www.target.com/p/-/A-{tcin}",
            "Tags": "video_game",
        },
        timeout=20,
    )


def main():
    hits = {tcin: [] for tcin in PRODUCTS}
    for store_id, name in nearby_stores():
        try:
            statuses = pickup_statuses(store_id)
        except Exception as e:
            print(f"{name}: error {e}", file=sys.stderr)
            continue
        print(f"{name}: {statuses}")
        for tcin, status in statuses.items():
            if status in ("IN_STOCK", "LIMITED_STOCK"):
                hits[tcin].append(name)
        time.sleep(1)
    for tcin, stores in hits.items():
        if stores:
            notify(tcin, stores)


if __name__ == "__main__":
    main()
