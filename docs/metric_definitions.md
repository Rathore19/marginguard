# MarginGuard Metric Definitions

This document defines the financial and behavioural metrics used in the
MarginGuard analytics project. Metric names are intentionally explicit about
their grain:

- `line_` means one row per `order_item_id`.
- `order_` means one row per `order_id`.
- `product_` means the metric only includes product economics, not delivery,
  refunds, payment fees, or other operating costs.

## Product Revenue

Revenue generated from products sold.

`product_revenue = quantity x unit_selling_price`

Source: `raw.order_items`

In `int_order_item_profitability`, this appears as `line_product_revenue`.
The `line_` prefix means the value is calculated at the order-item line grain,
not at the whole-order grain.

Example:

- quantity: `3`
- unit selling price: `2.50`
- `line_product_revenue = 3 x 2.50 = 7.50`

## Product Cost

Cost incurred by ShoppingWheels for products sold.

`product_cost = quantity x unit_cost`

Source: `raw.order_items`

In `int_order_item_profitability`, this appears as `line_product_cost`. It is
named this way because it measures product cost for one order-item line, before
considering delivery, refunds, or order-level promotions.

Example:

- quantity: `3`
- unit cost: `1.40`
- `line_product_cost = 3 x 1.40 = 4.20`

## Gross Profit

Profit remaining after subtracting product cost from product revenue.

`gross_profit = product_revenue - product_cost`

This does not yet include delivery cost, refunds, payment fees, or other
operating costs.

In `int_order_item_profitability`, this appears as `line_gross_profit`.
It is called gross profit because it is revenue after product cost only. It is
not contribution profit, because delivery costs, refunds, and order-level
discount allocation are not included.

Example:

- `line_product_revenue = 7.50`
- `line_product_cost = 4.20`
- `line_gross_profit = 7.50 - 4.20 = 3.30`

## Gross Margin Percentage

The percentage of product revenue remaining after product cost.

`gross_margin_percentage = gross_profit / product_revenue`

Gross margin percentage should be null when product revenue is zero.

In `int_order_item_profitability`, this appears as
`line_gross_margin_percentage`. The name makes clear that the percentage is
calculated from one item line's product revenue and product cost.

Example:

- `line_gross_profit = 3.30`
- `line_product_revenue = 7.50`
- `line_gross_margin_percentage = 3.30 / 7.50 = 0.44`

This differs from `line_gross_profit`: gross profit is money, while gross
margin percentage is a ratio.

## Line-Level Profitability Metrics

These metrics are created in
`marginguard_analytics.models.intermediate.int_order_item_profitability`.
The model has one row per `order_item_id`, so each metric describes a single
product line inside an order.

### Line List Revenue

The product value of an order-item line before item-level discounts.

`line_list_revenue = quantity x unit_list_price`

Source: `int_order_item_profitability`

It is named `line_list_revenue` because it uses the listed shelf/catalog price
for a single order-item line. It is not actual realised product revenue if the
item was discounted.

Example:

- quantity: `3`
- unit list price: `3.00`
- `line_list_revenue = 3 x 3.00 = 9.00`

Compared with `line_product_revenue`, this shows the pre-discount value.

### Line Product Revenue

The actual product revenue for an order-item line after item-level discounts.

`line_product_revenue = quantity x unit_selling_price`

Source: `int_order_item_profitability`

It is named `product_revenue` rather than simply `revenue` because it excludes
delivery fees and other order-level charges. It is named `line_` because it is
calculated for one `order_item_id`.

Example:

- quantity: `3`
- unit selling price: `2.50`
- `line_product_revenue = 3 x 2.50 = 7.50`

This differs from `line_list_revenue` because it uses the actual selling price,
not the original list price.

### Line Product Discount

The item-level discount implied by the difference between list price and selling
price.

`line_product_discount = quantity x (unit_list_price - unit_selling_price)`

Source: `int_order_item_profitability`

It is named `product_discount` because it only captures discounts visible in the
item's unit selling price. It does not allocate order-level discounts from
`orders.discount_amount`.

Example:

- quantity: `3`
- unit list price: `3.00`
- unit selling price: `2.50`
- `line_product_discount = 3 x (3.00 - 2.50) = 1.50`

This differs from `order_discount_amount`: `line_product_discount` belongs to an
item line, while `order_discount_amount` belongs to the whole order.

### Line Product Cost

The product cost for an order-item line.

`line_product_cost = quantity x unit_cost`

Source: `int_order_item_profitability`

It is named `product_cost` because it only includes the cost of goods sold for
the product. It does not include delivery cost, payment cost, support cost, or
refund cost.

Example:

- quantity: `3`
- unit cost: `1.40`
- `line_product_cost = 3 x 1.40 = 4.20`

This differs from `order_delivery_cost`, which is a logistics cost attached to
the order, not the product line.

### Line Gross Profit

Product profit for one order-item line before delivery, refunds, and order-level
discount allocation.

`line_gross_profit = line_product_revenue - line_product_cost`

Source: `int_order_item_profitability`

It is named `gross_profit` because it stops after product revenue and product
cost. It is not named `net_profit` or `contribution` because the model does not
yet allocate order-level costs or losses.

Example:

- `line_product_revenue = 7.50`
- `line_product_cost = 4.20`
- `line_gross_profit = 7.50 - 4.20 = 3.30`

This differs from `line_product_discount`: discount measures price reduction;
gross profit measures remaining product profit after cost.

### Line Gross Margin Percentage

The share of item-level product revenue remaining after product cost.

`line_gross_margin_percentage = line_gross_profit / line_product_revenue`

Source: `int_order_item_profitability`

It is named as a percentage because it normalises profit relative to revenue.
This makes low-price and high-price products easier to compare. It should be
null when `line_product_revenue` is zero.

Example:

- `line_gross_profit = 3.30`
- `line_product_revenue = 7.50`
- `line_gross_margin_percentage = 3.30 / 7.50 = 0.44`

This differs from `line_gross_profit`: a product can have higher euro profit but
lower margin percentage if it is expensive but less efficient.

## Simple Comparison Example

One order item has:

- quantity: `3`
- unit list price: `3.00`
- unit selling price: `2.50`
- unit cost: `1.40`

The line-level metrics are:

- `line_list_revenue = 3 x 3.00 = 9.00`
- `line_product_revenue = 3 x 2.50 = 7.50`
- `line_product_discount = 3 x (3.00 - 2.50) = 1.50`
- `line_product_cost = 3 x 1.40 = 4.20`
- `line_gross_profit = 7.50 - 4.20 = 3.30`
- `line_gross_margin_percentage = 3.30 / 7.50 = 0.44`

The important difference is that each metric answers a different question:

- list revenue asks, "What would this line be worth before discount?"
- product revenue asks, "What did we actually sell the product for?"
- product discount asks, "How much product price did we give away?"
- product cost asks, "What did the product cost ShoppingWheels?"
- gross profit asks, "How many euros remain after product cost?"
- gross margin percentage asks, "What share of product revenue remains?"

## Order Subtotal

The value of products before order-level discounts and delivery fees.

Source: `raw.orders.subtotal_amount`

In `int_order_item_profitability`, this appears as `order_subtotal_amount`.
It is included as order context and for reconciliation against the sum of
`line_list_revenue`.

## Discount Amount

The reduction applied to an order through a promotion.

Source: `raw.orders.discount_amount`

In `int_order_item_profitability`, this appears as `order_discount_amount`.
It is intentionally not allocated to item rows yet.

## Final Customer Payment

The amount charged to the customer.

`final_amount = subtotal_amount - discount_amount + delivery_fee`

Source: `raw.orders`

In `int_order_item_profitability`, this appears as `order_final_amount`.
It is order-level context, not item-level revenue.

## Delivery Contribution

The difference between the delivery fee charged and the delivery cost incurred.

`delivery_contribution = delivery_fee - delivery_cost`

This may be negative when delivery is free or subsidised.

## Order Contribution Before Refunds

An initial estimate of order profitability.

`order_contribution = product_revenue - product_cost - discount_amount + delivery_fee - delivery_cost`

This definition may be refined later. It should not be confused with
`line_gross_profit`, which deliberately excludes order-level discounts and
delivery economics.

## Promotion Redemption Rate

The proportion of assigned promotions that were redeemed.

`redemption_rate = redeemed_assignments / total_assignments`

Source: `raw.promotion_assignments`

## Repeat Customer

Not yet finalised.

A working future definition may classify a customer as repeating when they place
another completed order within a chosen time window after their first
promotional order.

The exact window will be decided during analytical implementation.

## Fraud Loss

Not yet finalised.

A future definition may include:

- promotional discount given
- product cost
- delivery cost
- approved refunds
- recovered customer payments

Ground-truth labels must not be included directly in the financial calculation.
