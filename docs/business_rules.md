# ShoppingWheels Business Rules

## Dataset scope

The synthetic dataset represents one year of activity for ShoppingWheels, an online grocery delivery company operating in Germany, Austria, and the Netherlands.

The raw data contains observable operational records. Hidden synthetic labels are stored separately in the `ground_truth` schema and must not be used during normal analysis.

## Customers

- Each customer account has one unique `customer_id`.
- Customers belong to Germany, Austria, or the Netherlands.
- Customer segments are not stored in the raw data.
- Customer segments will later be derived from order frequency, recency, spending, and promotion usage.
- Subscribers usually receive free delivery, although ShoppingWheels may still incur a delivery cost.

## Products

- Each product has one unique `product_id`.
- Every product has a positive unit cost.
- List price is higher than unit cost.
- Prices and costs are currently fixed in the product table.
- Historical price and cost changes are not modelled in this version.
- Hidden product response characteristics are used by the generator but are not exposed in raw data.

## Promotions

- Each promotion has a defined start and end date.
- Promotions may be fixed discounts, percentage discounts, product discounts, or free-delivery offers.
- Promotions may be assigned to customers without being redeemed.
- A customer may use no promotion or one promotion on an order.
- Promotion scenario labels are stored only in the ground-truth schema.

## Orders

- Each order belongs to one customer.
- Each completed order contains at least one order item.
- Order values must not be negative.
- The order final amount is calculated as:

  `subtotal_amount - discount_amount + delivery_fee`

- Delivery cost represents the cost to ShoppingWheels.
- Delivery fee represents the amount charged to the customer.
- These two values are not the same.

## Order items

- Each order item belongs to one order and one product.
- Quantity must be a positive integer.
- Unit selling price cannot exceed unit list price.
- Unit cost represents the product cost at the time of purchase.
- Product-level revenue and gross profit are calculated from order-item data.

## Promotion abuse

- Synthetic abuse clusters may share devices, addresses, payment methods, or phone numbers.
- Some legitimate customers may also share identifiers.
- Shared identifiers alone do not prove abuse.
- Synthetic abuse labels are stored separately from raw operational data.

## Refunds

- Each refund belongs to an existing order and customer.
- Refund dates occur after the related order.
- Refund amounts cannot exceed the applicable order value.
- Most refunds are legitimate.
- Suspicious refund labels are stored only in the ground-truth schema.