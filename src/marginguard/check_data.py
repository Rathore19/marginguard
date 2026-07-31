import duckdb


def main() -> None:
    con = duckdb.connect("data/marginguard.duckdb")

    print("\nTables")
    con.sql("show all tables").show()

    print("\nCustomer count")
    con.sql("""
        select count(*) as customer_count
        from raw.customers
    """).show()

    print("\nOrder count")
    con.sql("""
        select count(*) as order_count
        from raw.orders
    """).show()

    print("\nOrphaned order items")
    con.sql("""
        select count(*) as orphaned_order_items
        from raw.order_items oi
        left join raw.orders o
            on oi.order_id = o.order_id
        where o.order_id is null
    """).show()

    con.close()


if __name__ == "__main__":
    main()