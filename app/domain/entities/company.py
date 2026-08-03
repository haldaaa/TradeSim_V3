from dataclasses import dataclass, field


@dataclass
class Company:
    id: int
    name: str
    budget: float
    margin_rate: float                        # Random at creation, fixed for lifetime
    inventory: dict[int, int] = field(default_factory=dict)  # product_id -> quantity
    inventory_max: int = 300
    is_active: bool = True
    # Multiplier applied to the global operating cost. Every company starts at
    # 1.0 (everyone pays the same); events may later push a single company up or
    # down without touching the others. Kept as a rate rather than an amount so
    # the global setting still steers the whole market, preserving relative gaps.
    tax_rate: float = 1.0

    def operating_cost(self, base_amount: float) -> float:
        """What this company owes at a levy, given the market-wide base amount."""
        return round(base_amount * self.tax_rate, 2)

    def get_inventory(self, product_id: int) -> int:
        return self.inventory.get(product_id, 0)

    def can_afford(self, unit_price: float, quantity: int) -> bool:
        return self.budget >= unit_price * quantity

    def add_to_inventory(self, product_id: int, quantity: int) -> None:
        current = self.get_inventory(product_id)
        self.inventory[product_id] = current + quantity

    def deduct_from_inventory(self, product_id: int, quantity: int) -> None:
        if self.get_inventory(product_id) < quantity:
            raise ValueError(
                f"Company {self.id} has insufficient inventory for product {product_id}"
            )
        self.inventory[product_id] -= quantity

    def selling_price(self, purchase_price: float) -> float:
        """Price charged to the customer market: purchase price + margin."""
        return round(purchase_price * (1 + self.margin_rate), 2)

    def total_inventory_units(self) -> int:
        return sum(self.inventory.values())

    def __repr__(self) -> str:
        return f"Company(id={self.id}, name={self.name!r}, budget={self.budget:.2f})"
