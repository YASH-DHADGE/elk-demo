"""Generate the sample dataset: synthetic Indian e-commerce orders (data/orders.csv).

The data is made up. A fixed random seed means every run gives the same file.
"""
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

ROWS = 5000
random.seed(42)

# city: (state, latitude, longitude, weight)
CITIES = {
    "Mumbai": ("Maharashtra", 19.0760, 72.8777, 18),
    "Delhi": ("Delhi", 28.6139, 77.2090, 17),
    "Bengaluru": ("Karnataka", 12.9716, 77.5946, 16),
    "Hyderabad": ("Telangana", 17.3850, 78.4867, 11),
    "Chennai": ("Tamil Nadu", 13.0827, 80.2707, 9),
    "Pune": ("Maharashtra", 18.5204, 73.8567, 9),
    "Kolkata": ("West Bengal", 22.5726, 88.3639, 8),
    "Ahmedabad": ("Gujarat", 23.0225, 72.5714, 6),
    "Jaipur": ("Rajasthan", 26.9124, 75.7873, 4),
    "Lucknow": ("Uttar Pradesh", 26.8467, 80.9462, 3),
}

# category: (weight, {product: price in rupees})
CATALOG = {
    "Electronics": (25, {"Wireless Earbuds": 2499, "Smart Watch": 3999, "Bluetooth Speaker": 1799,
                         "Power Bank": 1299, "Android Smartphone": 14999}),
    "Fashion": (30, {"Men Cotton Shirt": 899, "Women Kurta": 1199, "Running Shoes": 2199,
                     "Denim Jeans": 1499, "Leather Wallet": 599}),
    "Home & Kitchen": (20, {"Mixer Grinder": 3299, "Non-Stick Pan": 849, "Bedsheet Set": 1099,
                            "Water Bottle": 399, "LED Desk Lamp": 749}),
    "Beauty": (15, {"Face Serum": 649, "Sunscreen": 449, "Hair Dryer": 1399, "Lipstick Set": 799}),
    "Books": (10, {"Python Programming Book": 699, "Data Science Handbook": 899,
                   "Mystery Novel": 349, "Exam Guide": 499}),
}

PAYMENTS = {"UPI": 45, "Credit Card": 20, "Debit Card": 14, "Cash on Delivery": 15, "Net Banking": 6}
STATUSES = {"Delivered": 82, "Shipped": 6, "Cancelled": 7, "Returned": 5}
# Month weights: October and November are the festive sale season.
MONTHS = {1: 8, 2: 7, 3: 8, 4: 8, 5: 9, 6: 8, 7: 9, 8: 10, 9: 10, 10: 16, 11: 15}


def pick(weights):
    return random.choices(list(weights), weights=list(weights.values()))[0]


def random_time(month):
    start = datetime(2026, month, 1)
    end = datetime(2026, month + 1, 1)
    return start + timedelta(seconds=random.randrange(int((end - start).total_seconds())))


def main():
    times = sorted(random_time(pick(MONTHS)) for _ in range(ROWS))
    rows = []
    for number, when in enumerate(times, start=1):
        city = pick({name: info[3] for name, info in CITIES.items()})
        state, lat, lon, _ = CITIES[city]
        category = pick({name: info[0] for name, info in CATALOG.items()})
        product, price = random.choice(list(CATALOG[category][1].items()))
        quantity = random.choices([1, 2, 3, 4], weights=[65, 22, 9, 4])[0]
        festive = when.month in (10, 11)
        discount = random.choice([10, 20, 30, 40] if festive else [0, 0, 5, 10, 15])
        status = pick(STATUSES)
        delivered = status in ("Delivered", "Returned")
        delivery_days = random.randint(1, 7) if delivered else ""
        rating = ""
        if status == "Delivered":
            # Slow deliveries get lower ratings.
            base = [2, 4, 12, 37, 45] if delivery_days <= 4 else [8, 14, 30, 30, 18]
            rating = random.choices([1, 2, 3, 4, 5], weights=base)[0]
        rows.append({
            "order_id": f"ORD{number:05d}",
            "order_date": when.strftime("%Y-%m-%dT%H:%M:%S+05:30"),
            "customer_id": f"CUST{random.randint(1, 1500):04d}",
            "city": city,
            "state": state,
            "lat": lat,
            "lon": lon,
            "category": category,
            "product": product,
            "quantity": quantity,
            "unit_price": price,
            "discount_pct": discount,
            "total_amount": round(price * quantity * (100 - discount) / 100, 2),
            "payment_method": pick(PAYMENTS),
            "order_status": status,
            "delivery_days": delivery_days,
            "rating": rating,
        })

    path = Path(__file__).with_name("orders.csv")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} orders to {path}")


if __name__ == "__main__":
    main()
