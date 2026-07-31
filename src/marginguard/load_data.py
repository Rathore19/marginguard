from pathlib import Path

import duckdb


PROJECT_ROOT = Path(__file__).resolve().parents[2]
# Allows the script to reliably find the data folder regardless of where the terminal was opened.

RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
GROUND_TRUTH_DIR = PROJECT_ROOT / "data" / "ground_truth"
DATABASE_PATH = PROJECT_ROOT / "data" / "marginguard.duckdb"


RAW_TABLES = {
    "customers": "customers.csv",
    "products": "products.csv",
    "promotions": "promotions.csv",
    "promotion_assignments": "promotion_assignments.csv",
    "orders": "orders.csv",
    "order_items": "order_items.csv",
    "customer_identifiers": "customer_identifiers.csv",
    "refunds": "refunds.csv",
}

GROUND_TRUTH_TABLES = {
    "customer_abuse_labels": "customer_abuse_labels.csv",
    "product_scenario_labels": "product_scenario_labels.csv",
    "promotion_scenario_labels": "promotion_scenario_labels.csv",
    "refund_suspicion_labels": "refund_suspicion_labels.csv",
}


def validate_input_files() -> None:
    """Check that all expected CSV files exist before loading."""

    missing_files: list[Path] = []

    for filename in RAW_TABLES.values():
        path = RAW_DATA_DIR / filename
        if not path.exists():
            missing_files.append(path)

    for filename in GROUND_TRUTH_TABLES.values():
        path = GROUND_TRUTH_DIR / filename
        if not path.exists():
            missing_files.append(path)

    if missing_files:
        formatted = "\n".join(f"- {path}" for path in missing_files)
        raise FileNotFoundError(
            f"Cannot load data because these files are missing:\n{formatted}"
        )


def load_csv_tables(
    connection: duckdb.DuckDBPyConnection,
    schema: str,
    directory: Path,
    tables: dict[str, str],
) -> None:
    """Load CSV files into DuckDB tables."""

    connection.execute(f"create schema if not exists {schema}")

    for table_name, filename in tables.items():
        csv_path = directory / filename

        connection.execute(
            f"""
            create or replace table {schema}.{table_name} as
            select *
            from read_csv_auto(
                ?,
                header = true,
                sample_size = -1
            )
            """,
            [str(csv_path)],
        )


def validate_loaded_data(
    connection: duckdb.DuckDBPyConnection,
) -> None:
    """Run basic checks after loading."""

    orphaned_order_items = connection.execute(
        """
        select count(*)
        from raw.order_items oi
        left join raw.orders o
            on oi.order_id = o.order_id
        where o.order_id is null
        """
    ).fetchone()[0]

    if orphaned_order_items > 0:
        raise ValueError(
            f"Found {orphaned_order_items} order items without a valid order."
        )

    orphaned_orders = connection.execute(
        """
        select count(*)
        from raw.orders o
        left join raw.customers c
            on o.customer_id = c.customer_id
        where c.customer_id is null
        """
    ).fetchone()[0]

    if orphaned_orders > 0:
        raise ValueError(
            f"Found {orphaned_orders} orders without a valid customer."
        )


def print_summary(
    connection: duckdb.DuckDBPyConnection,
) -> None:
    """Print loaded row counts."""

    print("Loaded MarginGuard data into DuckDB")
    print(f"Database: {DATABASE_PATH}")

    for schema, tables in (
        ("raw", RAW_TABLES),
        ("ground_truth", GROUND_TRUTH_TABLES),
    ):
        print(f"\n{schema}:")

        for table_name in tables:
            row_count = connection.execute(
                f"select count(*) from {schema}.{table_name}"
            ).fetchone()[0]

            print(f"  {table_name}: {row_count:,}")


def main() -> None:
    validate_input_files()

    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = duckdb.connect(str(DATABASE_PATH))

    try:
        load_csv_tables(
            connection=connection,
            schema="raw",
            directory=RAW_DATA_DIR,
            tables=RAW_TABLES,
        )

        load_csv_tables(
            connection=connection,
            schema="ground_truth",
            directory=GROUND_TRUTH_DIR,
            tables=GROUND_TRUTH_TABLES,
        )

        validate_loaded_data(connection)
        print_summary(connection)

    finally:
        connection.close()


if __name__ == "__main__":
    main()