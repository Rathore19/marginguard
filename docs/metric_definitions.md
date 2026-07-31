# MarginGuard Metric Definitions

## Product revenue

Revenue generated from products sold.

`product_revenue = quantity × unit_selling_price`

Source: `raw.order_items`

## Product cost

Cost incurred by ShoppingWheels for products sold.

`product_cost = quantity × unit_cost`

Source: `raw.order_items`

## Gross profit

Profit remaining after subtracting product cost from product revenue.

`gross_profit = product_revenue - product_cost`

This does not yet include delivery cost, refunds, payment fees, or other operating costs.

## Gross margin percentage

The percentage of product revenue remaining after product cost.

`gross_margin_percentage = gross_profit / product_revenue`

Gross margin percentage should be null when product revenue is zero.

## Order subtotal

The value of products before order-level discounts and delivery fees.

Source: `raw.orders.subtotal_amount`

## Discount amount

The reduction applied to an order through a promotion.

Source: `raw.orders.discount_amount`

## Final customer payment

The amount charged to the customer.

`final_amount = subtotal_amount - discount_amount + delivery_fee`

Source: `raw.orders`

## Delivery contribution

The difference between the delivery fee charged and the delivery cost incurred.

`delivery_contribution = delivery_fee - delivery_cost`

This may be negative when delivery is free or subsidised.

## Order contribution before refunds

An initial estimate of order profitability.

`order_contribution = product_revenue - product_cost - discount_amount + delivery_fee - delivery_cost`

This definition may be refined later.

## Promotion redemption rate

The proportion of assigned promotions that were redeemed.

`redemption_rate = redeemed_assignments / total_assignments`

Source: `raw.promotion_assignments`

## Repeat customer

Not yet finalised.

A working future definition may classify a customer as repeating when they place another completed order within a chosen time window after their first promotional order.

The exact window will be decided during analytical implementation.

## Fraud loss

Not yet finalised.

A future definition may include:

- promotional discount given
- product cost
- delivery cost
- approved refunds
- recovered customer payments

Ground-truth labels must not be included directly in the financial calculation.