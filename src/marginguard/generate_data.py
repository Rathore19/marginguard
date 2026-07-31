from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd


START_DATE = pd.Timestamp("2025-01-01")
END_DATE = pd.Timestamp("2025-12-31")
OUTPUT_DIR = Path("data/raw")
GROUND_TRUTH_DIR = Path("data/ground_truth")
HIDDEN_RAW_COLUMNS = {
    "customer_segment",
    "is_synthetic_abuser",
    "discount_sensitivity",
    "is_synthetic_bad_discount",
    "expected_quality",
    "is_synthetic_suspicious",
}

COUNTRIES = ["DE", "AT", "NL"]
SEGMENTS = ["new", "regular", "loyal", "high_value", "price_sensitive", "at_risk"]
PROMOTION_QUALITIES = [
    "profitable",
    "unprofitable",
    "incremental",
    "non_incremental",
    "abuse_prone",
    "neutral",
]
MONETARY_COLUMNS = {
    "products": ["unit_cost", "list_price"],
    "promotions": ["discount_value", "minimum_order_value"],
    "orders": ["subtotal_amount", "discount_amount", "delivery_fee", "delivery_cost", "final_amount"],
    "order_items": ["unit_list_price", "unit_selling_price", "unit_cost"],
    "refunds": ["refund_amount"],
}


@dataclass(frozen=True)
class GeneratorConfig:
    seed: int = 42
    customers: int = 5000
    products: int = 300
    promotions: int = 15
    orders: int = 40000
    start_date: pd.Timestamp = START_DATE
    end_date: pd.Timestamp = END_DATE


def _choice(rng: np.random.Generator, values: list[str], size: int, p: list[float] | None = None) -> np.ndarray:
    return rng.choice(np.array(values, dtype=object), size=size, p=p)


def _dates(rng: np.random.Generator, start: pd.Timestamp, end: pd.Timestamp, size: int) -> pd.Series:
    days = int((end - start).days)
    offsets = rng.integers(0, days + 1, size=size)
    seconds = rng.integers(0, 86_400, size=size)
    return pd.Series(start + pd.to_timedelta(offsets, unit="D") + pd.to_timedelta(seconds, unit="s"))


def _money(values: np.ndarray | pd.Series) -> np.ndarray:
    return np.round(np.maximum(np.asarray(values, dtype=float), 0), 2)


def generate_customers(config: GeneratorConfig, rng: np.random.Generator) -> pd.DataFrame:
    customers = pd.DataFrame(
        {
            "customer_id": [f"C{idx:06d}" for idx in range(1, config.customers + 1)],
            "created_at": _dates(rng, config.start_date - pd.Timedelta(days=180), config.end_date, config.customers),
            "country": _choice(rng, COUNTRIES, config.customers, [0.58, 0.18, 0.24]),
            # Documented proportions: regular customers dominate, with meaningful high-value,
            # price-sensitive, at-risk, and new cohorts for targeting analysis.
            "customer_segment": _choice(
                rng,
                SEGMENTS,
                config.customers,
                [0.12, 0.36, 0.18, 0.09, 0.18, 0.07],
            ),
            "is_subscriber": rng.random(config.customers) < 0.32,
        }
    )
    customers["subscription_start_date"] = pd.NaT
    subscriber_mask = customers["is_subscriber"]
    subscriber_offsets = rng.integers(0, 60, size=int(subscriber_mask.sum()))
    customers.loc[subscriber_mask, "subscription_start_date"] = (
        customers.loc[subscriber_mask, "created_at"].reset_index(drop=True)
        + pd.to_timedelta(subscriber_offsets, unit="D")
    ).to_numpy()
    abuser_rate = 0.02
    abuser_ids = rng.choice(customers.index.to_numpy(), size=max(1, int(config.customers * abuser_rate)), replace=False)
    customers["is_synthetic_abuser"] = False
    customers.loc[abuser_ids, "is_synthetic_abuser"] = True
    customers["abuse_cluster_id"] = pd.NA
    customers["abuse_pattern"] = pd.NA
    abuse_patterns = ["shared_device_and_payment", "repeated_welcome_offer", "shared_address_cluster", "refund_abuse"]
    abuser_indices = customers.index[customers["is_synthetic_abuser"]].to_numpy()
    for cluster_num, cluster_indices in enumerate(np.array_split(abuser_indices, max(1, len(abuser_indices) // 8)), start=1):
        if len(cluster_indices) == 0:
            continue
        customers.loc[cluster_indices, "abuse_cluster_id"] = f"AC{cluster_num:04d}"
        customers.loc[cluster_indices, "abuse_pattern"] = abuse_patterns[(cluster_num - 1) % len(abuse_patterns)]
    customers.loc[customers["is_synthetic_abuser"], "created_at"] = _dates(
        rng, config.start_date + pd.Timedelta(days=20), config.start_date + pd.Timedelta(days=80), len(abuser_ids)
    ).to_numpy()
    return customers.sort_values("customer_id").reset_index(drop=True)


def generate_products(config: GeneratorConfig, rng: np.random.Generator) -> pd.DataFrame:
    categories = ["Produce", "Dairy", "Bakery", "Meat", "Frozen", "Beverages", "Snacks", "Household", "Personal Care", "Baby"]
    category_margin = {
        "Produce": 0.30,
        "Dairy": 0.24,
        "Bakery": 0.34,
        "Meat": 0.20,
        "Frozen": 0.27,
        "Beverages": 0.32,
        "Snacks": 0.38,
        "Household": 0.29,
        "Personal Care": 0.42,
        "Baby": 0.22,
    }
    product_categories = _choice(rng, categories, config.products)
    brand_type = _choice(rng, ["private_label", "national_brand"], config.products, [0.42, 0.58])
    base_cost = rng.lognormal(mean=1.35, sigma=0.55, size=config.products)
    margin = np.array([category_margin[c] for c in product_categories]) + rng.normal(0, 0.035, config.products)
    margin = np.clip(margin, 0.12, 0.48)

    bad_count = max(3, int(config.products * 0.08))
    bad_idx = rng.choice(np.arange(config.products), size=bad_count, replace=False)
    margin[bad_idx] = rng.uniform(0.08, 0.15, bad_count)
    unit_cost = _money(base_cost)
    list_price = _money(unit_cost / (1 - margin))
    list_price = np.maximum(list_price, unit_cost + 0.20)
    sensitivity = _choice(rng, ["low", "medium", "high"], config.products, [0.28, 0.47, 0.25])
    sensitivity[bad_idx] = "low"

    return pd.DataFrame(
        {
            "product_id": [f"P{idx:05d}" for idx in range(1, config.products + 1)],
            "product_name": [f"{cat} Item {idx:03d}" for idx, cat in enumerate(product_categories, start=1)],
            "category": product_categories,
            "brand_type": brand_type,
            "unit_cost": unit_cost,
            "list_price": _money(list_price),
            "discount_sensitivity": sensitivity,
            # Scenario 4: these low-margin products are deliberately bad discount candidates;
            # discounted units receive weak volume uplift and depressed gross profit.
            "is_synthetic_bad_discount": [idx in set(bad_idx) for idx in range(config.products)],
        }
    )


def generate_promotions(config: GeneratorConfig, rng: np.random.Generator) -> pd.DataFrame:
    required_qualities = ["profitable", "unprofitable", "incremental", "non_incremental", "abuse_prone"]
    qualities = required_qualities + list(_choice(rng, PROMOTION_QUALITIES, max(0, config.promotions - len(required_qualities))))
    types_by_quality = {
        "profitable": "free_delivery",
        "unprofitable": "percentage_discount",
        "incremental": "fixed_discount",
        "non_incremental": "percentage_discount",
        "abuse_prone": "fixed_discount",
        "neutral": "product_discount",
    }
    segments_by_quality = {
        "profitable": "new",
        "unprofitable": "price_sensitive",
        "incremental": "at_risk",
        "non_incremental": "loyal",
        "abuse_prone": "new",
        "neutral": "regular",
    }
    starts = pd.date_range(config.start_date + pd.Timedelta(days=10), config.end_date - pd.Timedelta(days=35), periods=len(qualities))
    rows = []
    for idx, quality in enumerate(qualities, start=1):
        promo_type = types_by_quality.get(quality, "product_discount")
        discount = {
            "free_delivery": 4.99,
            "percentage_discount": 0.10 if quality != "unprofitable" else 0.25,
            "fixed_discount": 7.50 if quality == "abuse_prone" else 5.00,
            "product_discount": 0.15,
        }[promo_type]
        start = pd.Timestamp(starts[idx - 1]).normalize()
        rows.append(
            {
                "promotion_id": f"PR{idx:03d}",
                "promotion_name": f"{quality.replace('_', ' ').title()} Campaign {idx:02d}",
                "promotion_type": promo_type,
                "discount_value": discount,
                "start_date": start,
                "end_date": min(start + pd.Timedelta(days=int(rng.integers(21, 46))), config.end_date),
                "target_segment": segments_by_quality.get(quality, "regular"),
                "minimum_order_value": 25.0 if quality in {"profitable", "incremental"} else 15.0,
                "new_customers_only": quality in {"profitable", "abuse_prone"},
                "expected_quality": quality,
            }
        )
    return pd.DataFrame(rows)


def generate_assignments(
    config: GeneratorConfig, rng: np.random.Generator, customers: pd.DataFrame, promotions: pd.DataFrame
) -> pd.DataFrame:
    assignment_count = config.customers * 3
    customer_weights = customers["customer_segment"].map(
        {"new": 1.3, "regular": 1.0, "loyal": 1.1, "high_value": 1.0, "price_sensitive": 1.7, "at_risk": 1.4}
    ).to_numpy(dtype=float, copy=True)
    customer_weights[customers["is_synthetic_abuser"].to_numpy()] *= 3.5
    customer_weights = customer_weights / customer_weights.sum()

    customer_idx = rng.choice(customers.index.to_numpy(), size=assignment_count, p=customer_weights)
    promo_idx = rng.choice(promotions.index.to_numpy(), size=assignment_count)
    rows = []
    redemption_by_quality = {
        "profitable": 0.34,
        "unprofitable": 0.48,
        "incremental": 0.38,
        "non_incremental": 0.62,
        "abuse_prone": 0.54,
        "neutral": 0.28,
    }
    segment_boost = {"price_sensitive": 0.16, "loyal": 0.10, "high_value": -0.03, "at_risk": -0.02, "new": 0.04, "regular": 0.0}
    for idx, (cidx, pidx) in enumerate(zip(customer_idx, promo_idx, strict=True), start=1):
        customer = customers.iloc[cidx]
        promo = promotions.iloc[pidx]
        span = max(1, int((promo["end_date"] - promo["start_date"]).days))
        assigned = promo["start_date"] + pd.Timedelta(days=int(rng.integers(0, span + 1)))
        prob = redemption_by_quality[promo["expected_quality"]] + segment_boost[customer["customer_segment"]]
        if customer["is_synthetic_abuser"] and promo["expected_quality"] in {"abuse_prone", "profitable"}:
            prob += 0.22
        rows.append(
            {
                "assignment_id": f"A{idx:08d}",
                "promotion_id": promo["promotion_id"],
                "customer_id": customer["customer_id"],
                "assigned_at": assigned,
                "expires_at": min(assigned + pd.Timedelta(days=14), promo["end_date"] + pd.Timedelta(days=1)),
                "was_redeemed": bool(rng.random() < np.clip(prob, 0.03, 0.90)),
            }
        )
    return pd.DataFrame(rows)


def _eligible_redeemed_assignments(assignments: pd.DataFrame) -> pd.DataFrame:
    return assignments[assignments["was_redeemed"]].copy()


def generate_orders_and_items(
    config: GeneratorConfig,
    rng: np.random.Generator,
    customers: pd.DataFrame,
    products: pd.DataFrame,
    promotions: pd.DataFrame,
    assignments: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    segment_order_weight = {"new": 0.35, "regular": 1.0, "loyal": 1.65, "high_value": 2.3, "price_sensitive": 1.15, "at_risk": 0.55}
    weights = customers["customer_segment"].map(segment_order_weight).to_numpy(dtype=float, copy=True)
    weights[customers["is_synthetic_abuser"].to_numpy()] *= 1.8
    weights = weights / weights.sum()
    order_customer_idx = rng.choice(customers.index.to_numpy(), size=config.orders, p=weights)

    redeemed = _eligible_redeemed_assignments(assignments)
    redeemed_by_customer = {cid: grp.to_dict("records") for cid, grp in redeemed.groupby("customer_id")}
    promo_by_id = promotions.set_index("promotion_id").to_dict("index")
    products_by_id = products.set_index("product_id")

    product_weights = products["discount_sensitivity"].map({"low": 0.8, "medium": 1.0, "high": 1.25}).to_numpy(dtype=float, copy=True)
    product_weights[products["is_synthetic_bad_discount"].to_numpy()] *= 0.75
    product_weights = product_weights / product_weights.sum()

    order_rows = []
    item_rows = []
    item_id = 1
    statuses = ["completed", "cancelled", "partially_refunded", "fully_refunded"]
    status_probs = [0.92, 0.035, 0.035, 0.010]

    for order_num, cidx in enumerate(order_customer_idx, start=1):
        customer = customers.iloc[cidx]
        segment = customer["customer_segment"]
        first_order_date = max(config.start_date, pd.Timestamp(customer["created_at"]).normalize())
        order_ts = _dates(rng, first_order_date, config.end_date, 1).iloc[0]
        promotion_id = None
        promo = None
        base_use = 0.22 + (0.18 if segment == "price_sensitive" else 0) + (0.20 if customer["is_synthetic_abuser"] else 0)
        candidates = [
            a
            for a in redeemed_by_customer.get(customer["customer_id"], [])
            if pd.Timestamp(a["assigned_at"]) <= order_ts <= pd.Timestamp(a["expires_at"])
        ]
        if candidates and rng.random() < min(base_use, 0.82):
            picked = candidates[int(rng.integers(0, len(candidates)))]
            promotion_id = picked["promotion_id"]
            promo = promo_by_id[promotion_id]

        basket_mean = {"new": 3.2, "regular": 5.0, "loyal": 6.1, "high_value": 7.2, "price_sensitive": 4.8, "at_risk": 3.5}[segment]
        distinct_items = int(np.clip(rng.poisson(basket_mean - 1) + 1, 1, 12))
        if promo and promo["expected_quality"] == "incremental":
            distinct_items += 1
        chosen_products = rng.choice(products.index.to_numpy(), size=min(distinct_items, len(products)), replace=False, p=product_weights)

        product_discount_rate = 0.0
        if promo and promo["promotion_type"] == "product_discount":
            product_discount_rate = float(promo["discount_value"])
        elif promo and promo["expected_quality"] == "unprofitable":
            product_discount_rate = 0.05

        subtotal = 0.0
        selling_total = 0.0
        for pidx in chosen_products:
            product = products.iloc[pidx]
            sensitivity_qty_boost = {"low": 0, "medium": 0.25, "high": 0.65}[product["discount_sensitivity"]]
            # Scenario 4: poor discount candidates get little quantity lift even when discounted.
            if product["is_synthetic_bad_discount"] and product_discount_rate > 0:
                sensitivity_qty_boost = 0.05
            qty_lambda = 1.25 + (sensitivity_qty_boost if product_discount_rate > 0 else 0)
            quantity = max(1, int(rng.poisson(qty_lambda)) + 1)
            unit_list = float(product["list_price"])
            unit_selling = round(unit_list * (1 - product_discount_rate), 2)
            subtotal += unit_list * quantity
            selling_total += unit_selling * quantity
            item_rows.append(
                {
                    "order_item_id": f"OI{item_id:010d}",
                    "order_id": f"O{order_num:08d}",
                    "product_id": product["product_id"],
                    "quantity": quantity,
                    "unit_list_price": unit_list,
                    "unit_selling_price": unit_selling,
                    "unit_cost": float(product["unit_cost"]),
                }
            )
            item_id += 1

        subtotal = round(subtotal, 2)
        line_discount = max(0.0, round(subtotal - selling_total, 2))
        order_discount = 0.0
        if promo:
            if promo["promotion_type"] == "percentage_discount":
                order_discount = subtotal * float(promo["discount_value"])
            elif promo["promotion_type"] == "fixed_discount" and subtotal >= float(promo["minimum_order_value"]):
                order_discount = float(promo["discount_value"])
            elif promo["promotion_type"] == "free_delivery":
                order_discount = 0.0

        discount_amount = min(subtotal, round(line_discount + order_discount, 2))
        delivery_cost = round(float(rng.uniform(3.50, 7.25)), 2)
        delivery_fee = 0.0 if customer["is_subscriber"] and rng.random() < 0.82 else round(float(rng.choice([2.99, 3.99, 4.99])), 2)
        if promo and promo["promotion_type"] == "free_delivery":
            delivery_fee = 0.0
        status = str(rng.choice(statuses, p=status_probs))
        final_amount = round(max(0.0, subtotal - discount_amount + delivery_fee), 2)
        if status == "cancelled":
            discount_amount = 0.0
            delivery_fee = 0.0
            final_amount = 0.0

        # Scenarios 1-3 and 5-6 are planted through promotion/customer behavior:
        # profitable/incremental promotions target new or at-risk customers and create higher basket activity;
        # non-incremental promotions target already-frequent loyal customers; badly targeted/unprofitable
        # campaigns over-discount price-sensitive baskets; abusers overuse new-customer/abuse-prone promos.
        order_rows.append(
            {
                "order_id": f"O{order_num:08d}",
                "customer_id": customer["customer_id"],
                "order_timestamp": order_ts,
                "country": customer["country"],
                "order_status": status,
                "promotion_id": promotion_id,
                "subtotal_amount": subtotal,
                "discount_amount": _money([discount_amount])[0],
                "delivery_fee": delivery_fee,
                "delivery_cost": delivery_cost,
                "final_amount": final_amount,
            }
        )

    return pd.DataFrame(order_rows), pd.DataFrame(item_rows)


def generate_identifiers(config: GeneratorConfig, rng: np.random.Generator, customers: pd.DataFrame) -> pd.DataFrame:
    rows = []
    identifier_id = 1
    abusers = customers[customers["is_synthetic_abuser"]].copy()
    abuser_clusters = np.array_split(abusers["customer_id"].to_numpy(), max(1, len(abusers) // 8))
    shared_abuser_values: dict[str, dict[str, str]] = {}
    for cluster_num, cluster in enumerate(abuser_clusters, start=1):
        for cid in cluster:
            shared_abuser_values[cid] = {
                "device": f"dev_abuse_{cluster_num:03d}",
                "delivery_address": f"addr_abuse_{cluster_num:03d}",
                "payment_method": f"pay_abuse_{cluster_num:03d}",
                "phone_number": f"phone_abuse_{cluster_num:03d}_{int(rng.integers(1, 4))}",
            }

    household_addresses = [f"addr_household_{idx:04d}" for idx in range(max(20, config.customers // 80))]
    for _, customer in customers.iterrows():
        types = ["device", "delivery_address", "payment_method"]
        if rng.random() < 0.64:
            types.append("phone_number")
        first_seen = min(pd.Timestamp(customer["created_at"]), config.end_date)
        for id_type in types:
            if customer["customer_id"] in shared_abuser_values and rng.random() < 0.78:
                value = shared_abuser_values[customer["customer_id"]][id_type]
            elif id_type == "delivery_address" and rng.random() < 0.10:
                value = str(rng.choice(household_addresses))
            else:
                value = f"{id_type[:4]}_{customer['customer_id'].lower()}_{int(rng.integers(1000, 9999))}"
            rows.append(
                {
                    "identifier_id": f"ID{identifier_id:08d}",
                    "customer_id": customer["customer_id"],
                    "identifier_type": id_type,
                    "identifier_value": value,
                    "first_seen_at": first_seen,
                }
            )
            identifier_id += 1
    return pd.DataFrame(rows)


def generate_refunds(config: GeneratorConfig, rng: np.random.Generator, customers: pd.DataFrame, orders: pd.DataFrame) -> pd.DataFrame:
    customer_abuser = customers.set_index("customer_id")["is_synthetic_abuser"].to_dict()
    eligible = orders[orders["order_status"].isin(["completed", "partially_refunded", "fully_refunded"])].copy()
    base_prob = np.where(eligible["customer_id"].map(customer_abuser).to_numpy(), 0.16, 0.028)
    status_boost = eligible["order_status"].map({"completed": 0.0, "partially_refunded": 0.55, "fully_refunded": 0.85}).to_numpy()
    selected = eligible[rng.random(len(eligible)) < np.clip(base_prob + status_boost, 0, 0.95)]
    reasons = ["missing_items", "damaged_items", "late_delivery", "wrong_items", "customer_claim", "suspected_abuse"]
    rows = []
    def build_refund(refund_number: int, order: pd.Series, force_suspicious: bool = False) -> dict[str, object]:
        is_abuser = bool(customer_abuser[order["customer_id"]])
        suspicious = bool(force_suspicious or (is_abuser and rng.random() < 0.48))
        reason = "suspected_abuse" if suspicious and rng.random() < 0.55 else str(rng.choice(reasons[:-1]))
        suspicion_reason = None
        if suspicious:
            suspicion_reason = str(
                rng.choice(["repeat_claim_pattern", "promotion_refund_abuse", "linked_account_pattern", "unusual_refund_frequency"])
            )
        status = str(rng.choice(["requested", "approved", "rejected"], p=[0.18, 0.70, 0.12]))
        max_value = max(0.01, float(order["final_amount"]))
        if order["order_status"] == "fully_refunded":
            amount = max_value
        else:
            amount = min(max_value, round(float(rng.uniform(2.0, max(2.01, max_value * 0.45))), 2))
        return {
            "refund_id": f"R{refund_number:08d}",
            "order_id": order["order_id"],
            "customer_id": order["customer_id"],
            "refund_timestamp": pd.Timestamp(order["order_timestamp"]) + pd.Timedelta(days=int(rng.integers(1, 15))),
            "refund_amount": _money([amount])[0],
            "refund_reason": reason,
            "refund_status": status,
            "is_synthetic_suspicious": suspicious,
            "suspicion_reason": suspicion_reason,
        }

    for idx, (_, order) in enumerate(selected.iterrows(), start=1):
        rows.append(build_refund(idx, order))
    if not any(row["is_synthetic_suspicious"] for row in rows):
        abuser_orders = eligible[eligible["customer_id"].map(customer_abuser)]
        if not abuser_orders.empty:
            rows.append(build_refund(len(rows) + 1, abuser_orders.iloc[0], force_suspicious=True))
    return pd.DataFrame(rows)


def split_observable_and_ground_truth(internal: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    customers = internal["customers"]
    products = internal["products"]
    promotions = internal["promotions"]
    refunds = internal["refunds"]

    raw_customers = customers[
        ["customer_id", "created_at", "country", "is_subscriber", "subscription_start_date"]
    ].copy()
    raw_products = products[["product_id", "product_name", "category", "brand_type", "unit_cost", "list_price"]].copy()
    raw_promotions = promotions[
        [
            "promotion_id",
            "promotion_name",
            "promotion_type",
            "discount_value",
            "start_date",
            "end_date",
            "target_segment",
            "minimum_order_value",
            "new_customers_only",
        ]
    ].copy()
    raw_refunds = refunds[
        ["refund_id", "order_id", "customer_id", "refund_timestamp", "refund_amount", "refund_reason", "refund_status"]
    ].copy()

    product_labels = products[["product_id", "is_synthetic_bad_discount", "discount_sensitivity"]].rename(
        columns={
            "is_synthetic_bad_discount": "is_bad_discount_candidate",
            "discount_sensitivity": "hidden_discount_response",
        }
    )
    product_labels["scenario_reason"] = np.select(
        [
            product_labels["is_bad_discount_candidate"],
            product_labels["hidden_discount_response"].eq("high"),
            product_labels["hidden_discount_response"].eq("medium"),
        ],
        ["low_margin_weak_uplift", "strong_uplift", "healthy_margin"],
        default="neutral",
    )

    promotion_labels = promotions[["promotion_id", "expected_quality"]].copy()
    promotion_labels["planted_scenario"] = promotion_labels["expected_quality"].map(
        {
            "profitable": "genuinely_profitable_promotion",
            "unprofitable": "badly_targeted_or_over_discounted",
            "incremental": "incremental_promotion",
            "non_incremental": "non_incremental_discounting",
            "abuse_prone": "promotion_abuse_cluster",
            "neutral": "baseline_campaign",
        }
    )

    return {
        "customers": raw_customers,
        "products": raw_products,
        "promotions": raw_promotions,
        "promotion_assignments": internal["promotion_assignments"],
        "orders": internal["orders"],
        "order_items": internal["order_items"],
        "customer_identifiers": internal["customer_identifiers"],
        "refunds": raw_refunds,
        "customer_abuse_labels": customers[
            ["customer_id", "is_synthetic_abuser", "abuse_cluster_id", "abuse_pattern"]
        ].copy(),
        "product_scenario_labels": product_labels[
            ["product_id", "is_bad_discount_candidate", "scenario_reason", "hidden_discount_response"]
        ].copy(),
        "promotion_scenario_labels": promotion_labels[["promotion_id", "expected_quality", "planted_scenario"]],
        "refund_suspicion_labels": refunds[["refund_id", "is_synthetic_suspicious", "suspicion_reason"]].copy(),
    }


def generate_dataset(config: GeneratorConfig) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(config.seed)
    customers = generate_customers(config, rng)
    products = generate_products(config, rng)
    promotions = generate_promotions(config, rng)
    assignments = generate_assignments(config, rng, customers, promotions)
    orders, order_items = generate_orders_and_items(config, rng, customers, products, promotions, assignments)
    identifiers = generate_identifiers(config, rng, customers)
    refunds = generate_refunds(config, rng, customers, orders)
    internal = {
        "customers": customers,
        "products": products,
        "promotions": promotions,
        "promotion_assignments": assignments,
        "orders": orders,
        "order_items": order_items,
        "customer_identifiers": identifiers,
        "refunds": refunds,
    }
    tables = split_observable_and_ground_truth(internal)
    validate_dataset(tables, config)
    return tables


def validate_dataset(tables: dict[str, pd.DataFrame], config: GeneratorConfig) -> None:
    primary_keys = {
        "customers": "customer_id",
        "products": "product_id",
        "promotions": "promotion_id",
        "promotion_assignments": "assignment_id",
        "orders": "order_id",
        "order_items": "order_item_id",
        "customer_identifiers": "identifier_id",
        "refunds": "refund_id",
        "customer_abuse_labels": "customer_id",
        "product_scenario_labels": "product_id",
        "promotion_scenario_labels": "promotion_id",
        "refund_suspicion_labels": "refund_id",
    }
    required = {
        "customers": ["customer_id", "created_at", "country", "is_subscriber", "subscription_start_date"],
        "products": ["product_id", "product_name", "category", "brand_type", "unit_cost", "list_price"],
        "promotions": ["promotion_id", "promotion_name", "promotion_type", "discount_value", "start_date", "end_date", "target_segment", "minimum_order_value", "new_customers_only"],
        "promotion_assignments": ["assignment_id", "promotion_id", "customer_id", "assigned_at", "expires_at", "was_redeemed"],
        "orders": ["order_id", "customer_id", "order_timestamp", "country", "order_status", "promotion_id", "subtotal_amount", "discount_amount", "delivery_fee", "delivery_cost", "final_amount"],
        "order_items": ["order_item_id", "order_id", "product_id", "quantity", "unit_list_price", "unit_selling_price", "unit_cost"],
        "customer_identifiers": ["identifier_id", "customer_id", "identifier_type", "identifier_value", "first_seen_at"],
        "refunds": ["refund_id", "order_id", "customer_id", "refund_timestamp", "refund_amount", "refund_reason", "refund_status"],
        "customer_abuse_labels": ["customer_id", "is_synthetic_abuser", "abuse_cluster_id", "abuse_pattern"],
        "product_scenario_labels": ["product_id", "is_bad_discount_candidate", "scenario_reason", "hidden_discount_response"],
        "promotion_scenario_labels": ["promotion_id", "expected_quality", "planted_scenario"],
        "refund_suspicion_labels": ["refund_id", "is_synthetic_suspicious", "suspicion_reason"],
    }
    raw_table_names = [
        "customers",
        "products",
        "promotions",
        "promotion_assignments",
        "orders",
        "order_items",
        "customer_identifiers",
        "refunds",
    ]
    for name, df in tables.items():
        missing = set(required[name]) - set(df.columns)
        if missing:
            raise ValueError(f"{name} missing required columns: {sorted(missing)}")
        if name in raw_table_names and HIDDEN_RAW_COLUMNS.intersection(df.columns):
            raise ValueError(f"{name} exposes hidden columns: {sorted(HIDDEN_RAW_COLUMNS.intersection(df.columns))}")
        if df[primary_keys[name]].duplicated().any():
            raise ValueError(f"{name} primary key is not unique")
        nullable = {"promotion_id", "subscription_start_date", "abuse_cluster_id", "abuse_pattern", "suspicion_reason"}
        null_required = [col for col in required[name] if col not in nullable and df[col].isna().any()]
        if null_required:
            raise ValueError(f"{name} has null required values: {null_required}")
        for col in MONETARY_COLUMNS.get(name, []):
            if (df[col] < 0).any():
                raise ValueError(f"{name}.{col} contains negative values")

    customers = tables["customers"]
    products = tables["products"]
    promotions = tables["promotions"]
    assignments = tables["promotion_assignments"]
    orders = tables["orders"]
    items = tables["order_items"]
    refunds = tables["refunds"]
    customer_labels = tables["customer_abuse_labels"]
    product_labels = tables["product_scenario_labels"]
    promotion_labels = tables["promotion_scenario_labels"]
    refund_labels = tables["refund_suspicion_labels"]

    if len(customers) != config.customers or len(products) != config.products or len(promotions) != config.promotions or len(orders) != config.orders:
        raise ValueError("Generated row counts do not match requested parameters")
    if not set(assignments["customer_id"]).issubset(set(customers["customer_id"])):
        raise ValueError("promotion_assignments contains invalid customer_id")
    if not set(assignments["promotion_id"]).issubset(set(promotions["promotion_id"])):
        raise ValueError("promotion_assignments contains invalid promotion_id")
    if not set(orders["customer_id"]).issubset(set(customers["customer_id"])):
        raise ValueError("orders contains invalid customer_id")
    used_promos = set(orders["promotion_id"].dropna())
    if not used_promos.issubset(set(promotions["promotion_id"])):
        raise ValueError("orders contains invalid promotion_id")
    if not set(items["order_id"]).issubset(set(orders["order_id"])):
        raise ValueError("order_items contains invalid order_id")
    if not set(items["product_id"]).issubset(set(products["product_id"])):
        raise ValueError("order_items contains invalid product_id")
    if not set(refunds["order_id"]).issubset(set(orders["order_id"])) or not set(refunds["customer_id"]).issubset(set(customers["customer_id"])):
        raise ValueError("refunds contains invalid foreign keys")
    if set(customer_labels["customer_id"]) != set(customers["customer_id"]):
        raise ValueError("customer_abuse_labels must cover every raw customer exactly once")
    if set(product_labels["product_id"]) != set(products["product_id"]):
        raise ValueError("product_scenario_labels must cover every raw product exactly once")
    if set(promotion_labels["promotion_id"]) != set(promotions["promotion_id"]):
        raise ValueError("promotion_scenario_labels must cover every raw promotion exactly once")
    if set(refund_labels["refund_id"]) != set(refunds["refund_id"]):
        raise ValueError("refund_suspicion_labels must cover every raw refund exactly once")

    assignment_dates = assignments.merge(promotions[["promotion_id", "start_date", "end_date"]], on="promotion_id")
    if ((assignment_dates["assigned_at"] < assignment_dates["start_date"]) | (assignment_dates["assigned_at"] > assignment_dates["end_date"])).any():
        raise ValueError("promotion assignment dates fall outside promotion windows")
    if (assignment_dates["expires_at"] <= assignment_dates["assigned_at"]).any():
        raise ValueError("promotion assignment expiry is not after assignment")

    subtotal_check = items.assign(line_total=items["quantity"] * items["unit_list_price"]).groupby("order_id")["line_total"].sum().round(2)
    order_subtotals = orders.set_index("order_id")["subtotal_amount"].round(2)
    if (subtotal_check.sub(order_subtotals.loc[subtotal_check.index]).abs() > 0.02).any():
        raise ValueError("order subtotals do not reconcile to order_items")
    valid_orders = orders[orders["order_status"].isin(["completed", "partially_refunded", "fully_refunded"])]
    expected_final = (valid_orders["subtotal_amount"] - valid_orders["discount_amount"] + valid_orders["delivery_fee"]).round(2)
    if (expected_final.sub(valid_orders["final_amount"]).abs() > 0.02).any():
        raise ValueError("order final amounts do not reconcile")
    if (items["quantity"] <= 0).any() or (items["unit_selling_price"] > items["unit_list_price"]).any():
        raise ValueError("order_items contains invalid quantity or selling price")
    refund_orders = refunds.merge(orders[["order_id", "final_amount", "order_timestamp"]], on="order_id")
    if (refund_orders["refund_amount"] > refund_orders["final_amount"] + 0.01).any():
        raise ValueError("refund amount exceeds order value")
    if (refund_orders["refund_timestamp"] <= refund_orders["order_timestamp"]).any():
        raise ValueError("refund timestamp is not after order timestamp")
    if not customer_labels["is_synthetic_abuser"].any():
        raise ValueError("no synthetic abusers generated")
    if customer_labels["is_synthetic_abuser"].mean() > 0.03 or customer_labels["is_synthetic_abuser"].mean() < 0.01:
        raise ValueError("synthetic abuser share is outside the expected 1-3% range")
    legitimate = customer_labels[~customer_labels["is_synthetic_abuser"]]
    if legitimate["abuse_cluster_id"].notna().any() or legitimate["abuse_pattern"].notna().any():
        raise ValueError("legitimate customers must not have abuse labels")
    if not product_labels["is_bad_discount_candidate"].any():
        raise ValueError("no poor discount candidates generated")
    required_qualities = {"profitable", "unprofitable", "incremental", "non_incremental", "abuse_prone"}
    if not required_qualities.issubset(set(promotion_labels["expected_quality"])):
        raise ValueError("not all planted promotion-quality scenarios are represented")
    suspicious_share = refund_labels["is_synthetic_suspicious"].mean()
    if suspicious_share <= 0:
        raise ValueError("no suspicious refunds generated")
    if suspicious_share >= 0.5:
        raise ValueError("suspicious refunds must remain a minority")
    discounted_items = items[items["unit_selling_price"] < items["unit_list_price"]]
    bad_discounted = discounted_items.merge(product_labels, on="product_id")
    if bad_discounted[bad_discounted["is_bad_discount_candidate"]]["quantity"].mean() > bad_discounted[~bad_discounted["is_bad_discount_candidate"]]["quantity"].mean():
        raise ValueError("poor discount candidates do not show weak discounted volume behaviour")


def write_dataset(tables: dict[str, pd.DataFrame], output_dir: Path = OUTPUT_DIR, ground_truth_dir: Path = GROUND_TRUTH_DIR) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    ground_truth_dir.mkdir(parents=True, exist_ok=True)
    raw_names = [
        "customers",
        "products",
        "promotions",
        "promotion_assignments",
        "orders",
        "order_items",
        "customer_identifiers",
        "refunds",
    ]
    ground_truth_names = [
        "customer_abuse_labels",
        "product_scenario_labels",
        "promotion_scenario_labels",
        "refund_suspicion_labels",
    ]
    for name in raw_names:
        tables[name].to_csv(output_dir / f"{name}.csv", index=False)
    for name in ground_truth_names:
        tables[name].to_csv(ground_truth_dir / f"{name}.csv", index=False)


def print_summary(tables: dict[str, pd.DataFrame], config: GeneratorConfig, output_dir: Path = OUTPUT_DIR) -> None:
    print("Generated synthetic MarginGuard dataset")
    for name in [
        "customers",
        "products",
        "promotions",
        "promotion_assignments",
        "orders",
        "order_items",
        "customer_identifiers",
        "refunds",
        "customer_abuse_labels",
        "product_scenario_labels",
        "promotion_scenario_labels",
        "refund_suspicion_labels",
    ]:
        print(f"{name}: {len(tables[name]):,}")
    print(f"output: {output_dir.as_posix()}/")
    print(f"ground_truth: {GROUND_TRUTH_DIR.as_posix()}/")
    print(f"seed: {config.seed}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate reproducible synthetic MarginGuard CSV data.")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--customers", type=int, default=5000)
    parser.add_argument("--products", type=int, default=300)
    parser.add_argument("--promotions", type=int, default=15)
    parser.add_argument("--orders", type=int, default=40000)
    parser.add_argument("--output", type=Path, default=OUTPUT_DIR)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = GeneratorConfig(
        seed=args.seed,
        customers=args.customers,
        products=args.products,
        promotions=args.promotions,
        orders=args.orders,
    )
    tables = generate_dataset(config)
    write_dataset(tables, args.output)
    print_summary(tables, config, args.output)


if __name__ == "__main__":
    main()
