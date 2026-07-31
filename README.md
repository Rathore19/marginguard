# MarginGuard

A governed pricing analytics copilot for investigating margin, pricing and promotion performance.

## Synthetic Data

MarginGuard includes a reproducible synthetic dataset generator for ShoppingWheels, a fictional online grocery delivery company operating in Germany, Austria, and the Netherlands. The data is artificial and intentionally includes planted promotion-performance, poor-discount, and promotion-abuse patterns for analytics development.

The generated dataset has three layers:

- Raw operational-style data in `data/raw/`
- Hidden synthetic ground truth in `data/ground_truth/`
- Internal generator controls that are used during simulation and never written to CSV

The ground-truth files are evaluation answer keys. Do not use them when performing the actual analysis. Customer segments, fraud labels, and discount recommendations are intended to be derived later from observable behaviour.

The generator writes eight connected CSV tables under `data/raw/`:

- `customers`
- `products`
- `promotions`
- `promotion_assignments`
- `orders`
- `order_items`
- `customer_identifiers`
- `refunds`

It also writes four hidden label files under `data/ground_truth/`:

- `customer_abuse_labels`
- `product_scenario_labels`
- `promotion_scenario_labels`
- `refund_suspicion_labels`

## Setup

From the repository root, activate the project virtual environment and install the package locally:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

## Generate Data

```powershell
python -m marginguard.generate_data
```

Optional arguments:

```powershell
python -m marginguard.generate_data --seed 42 --customers 5000 --products 300 --promotions 15 --orders 40000
```

Generated CSV files are ignored by Git; `.gitkeep` files keep the output directories in the repository.

## Tests

```powershell
pytest
```
