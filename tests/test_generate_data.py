import pandas as pd

from marginguard.generate_data import GeneratorConfig, PROMOTION_QUALITIES, generate_dataset


RAW_TABLES = [
    "customers",
    "products",
    "promotions",
    "promotion_assignments",
    "orders",
    "order_items",
    "customer_identifiers",
    "refunds",
]
GROUND_TRUTH_TABLES = [
    "customer_abuse_labels",
    "product_scenario_labels",
    "promotion_scenario_labels",
    "refund_suspicion_labels",
]
HIDDEN_COLUMNS = {
    "customer_segment",
    "is_synthetic_abuser",
    "discount_sensitivity",
    "is_synthetic_bad_discount",
    "expected_quality",
    "is_synthetic_suspicious",
}


def small_dataset():
    return generate_dataset(GeneratorConfig(seed=123, customers=250, products=40, promotions=8, orders=1200))


def test_reproducibility_with_same_seed():
    first = generate_dataset(GeneratorConfig(seed=77, customers=120, products=25, promotions=7, orders=300))
    second = generate_dataset(GeneratorConfig(seed=77, customers=120, products=25, promotions=7, orders=300))
    for table_name in first:
        pd.testing.assert_frame_equal(first[table_name], second[table_name])


def test_hidden_fields_are_absent_from_raw_tables():
    tables = small_dataset()
    for table_name in RAW_TABLES:
        assert not HIDDEN_COLUMNS.intersection(tables[table_name].columns)


def test_expected_raw_and_ground_truth_columns():
    tables = small_dataset()
    assert list(tables["customers"].columns) == [
        "customer_id",
        "created_at",
        "country",
        "is_subscriber",
        "subscription_start_date",
    ]
    assert list(tables["products"].columns) == [
        "product_id",
        "product_name",
        "category",
        "brand_type",
        "unit_cost",
        "list_price",
    ]
    assert list(tables["promotions"].columns) == [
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
    assert list(tables["customer_abuse_labels"].columns) == [
        "customer_id",
        "is_synthetic_abuser",
        "abuse_cluster_id",
        "abuse_pattern",
    ]
    assert list(tables["product_scenario_labels"].columns) == [
        "product_id",
        "is_bad_discount_candidate",
        "scenario_reason",
        "hidden_discount_response",
    ]
    assert list(tables["promotion_scenario_labels"].columns) == [
        "promotion_id",
        "expected_quality",
        "planted_scenario",
    ]
    assert list(tables["refund_suspicion_labels"].columns) == [
        "refund_id",
        "is_synthetic_suspicious",
        "suspicion_reason",
    ]


def test_primary_keys_are_unique():
    tables = small_dataset()
    keys = {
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
    for table, key in keys.items():
        assert tables[table][key].is_unique


def test_ground_truth_has_one_to_one_entity_coverage():
    tables = small_dataset()
    assert set(tables["customer_abuse_labels"]["customer_id"]) == set(tables["customers"]["customer_id"])
    assert set(tables["product_scenario_labels"]["product_id"]) == set(tables["products"]["product_id"])
    assert set(tables["promotion_scenario_labels"]["promotion_id"]) == set(tables["promotions"]["promotion_id"])
    assert set(tables["refund_suspicion_labels"]["refund_id"]) == set(tables["refunds"]["refund_id"])


def test_raw_foreign_keys_are_valid():
    tables = small_dataset()
    customers = set(tables["customers"]["customer_id"])
    products = set(tables["products"]["product_id"])
    promotions = set(tables["promotions"]["promotion_id"])
    orders = set(tables["orders"]["order_id"])
    assert set(tables["promotion_assignments"]["customer_id"]).issubset(customers)
    assert set(tables["promotion_assignments"]["promotion_id"]).issubset(promotions)
    assert set(tables["orders"]["customer_id"]).issubset(customers)
    assert set(tables["orders"]["promotion_id"].dropna()).issubset(promotions)
    assert set(tables["order_items"]["order_id"]).issubset(orders)
    assert set(tables["order_items"]["product_id"]).issubset(products)
    assert set(tables["refunds"]["order_id"]).issubset(orders)


def test_monetary_values_are_non_negative():
    tables = small_dataset()
    checks = {
        "products": ["unit_cost", "list_price"],
        "promotions": ["discount_value", "minimum_order_value"],
        "orders": ["subtotal_amount", "discount_amount", "delivery_fee", "delivery_cost", "final_amount"],
        "order_items": ["unit_list_price", "unit_selling_price", "unit_cost"],
        "refunds": ["refund_amount"],
    }
    for table, columns in checks.items():
        for column in columns:
            assert (tables[table][column] >= 0).all()


def test_order_total_reconciliation():
    tables = small_dataset()
    item_totals = (
        tables["order_items"]
        .assign(line_total=tables["order_items"]["quantity"] * tables["order_items"]["unit_list_price"])
        .groupby("order_id")["line_total"]
        .sum()
        .round(2)
    )
    orders = tables["orders"].set_index("order_id")
    assert (item_totals.sub(orders.loc[item_totals.index, "subtotal_amount"]).abs() <= 0.02).all()
    valid = tables["orders"][tables["orders"]["order_status"].isin(["completed", "partially_refunded", "fully_refunded"])]
    expected = (valid["subtotal_amount"] - valid["discount_amount"] + valid["delivery_fee"]).round(2)
    assert (expected.sub(valid["final_amount"]).abs() <= 0.02).all()


def test_planted_ground_truth_scenarios_exist():
    tables = small_dataset()
    assert tables["customer_abuse_labels"]["is_synthetic_abuser"].any()
    assert tables["product_scenario_labels"]["is_bad_discount_candidate"].any()
    required = {"profitable", "unprofitable", "incremental", "non_incremental", "abuse_prone"}
    assert required.issubset(set(tables["promotion_scenario_labels"]["expected_quality"]))
    assert set(tables["promotion_scenario_labels"]["expected_quality"]).issubset(set(PROMOTION_QUALITIES))
    suspicious_share = tables["refund_suspicion_labels"]["is_synthetic_suspicious"].mean()
    assert 0 < suspicious_share < 0.5
