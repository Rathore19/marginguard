# stg_products

Source CSV: `data/raw/products.csv`

Staging model: `marginguard_analytics/models/staging/stg_products.sql`

Grain: one row per product in the grocery catalog.

Primary key: `product_id`.

Observed raw row count: 300.

## Columns

| Column | Role | Definition |
| --- | --- | --- |
| `product_id` | PK | Unique product identifier. |
| `product_name` | Attribute | Customer-facing product name. |
| `category` | Dropdown | Product category used for catalog and profitability analysis. |
| `brand_type` | Dropdown | Whether the item is a ShoppingWheels private-label product or a third-party national brand. |
| `unit_cost` | Measure | Cost to ShoppingWheels for one unit of the product. |
| `list_price` | Measure | Standard shelf/catalog price for one unit before item-level discounts. |

## Dropdown Options

`category`

- `Produce`: fresh fruit and vegetable products.
- `Dairy`: milk, cheese, yogurt, and related refrigerated dairy products.
- `Bakery`: bread, pastries, and baked goods.
- `Meat`: meat and poultry products.
- `Frozen`: frozen grocery products.
- `Beverages`: drinks and beverage products.
- `Snacks`: snack foods.
- `Household`: household supplies and cleaning products.
- `Personal Care`: personal hygiene and care products.
- `Baby`: baby food, diapers, and related baby products.

`brand_type`

- `private_label`: ShoppingWheels-owned or store-brand product.
- `national_brand`: third-party branded product.
