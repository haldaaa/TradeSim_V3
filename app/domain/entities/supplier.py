from dataclasses import dataclass, field


@dataclass
class Supplier:
    id: int
    name: str
    category_id: int                          # Specialized by category
    stock: dict[int, int] = field(default_factory=dict)  # product_id -> quantity
    stock_max: int = 500
    is_active: bool = True

    def get_stock(self, product_id: int) -> int:
        return self.stock.get(product_id, 0)

    def has_stock(self, product_id: int, quantity: int) -> bool:
        return self.get_stock(product_id) >= quantity

    def deduct_stock(self, product_id: int, quantity: int) -> None:
        if not self.has_stock(product_id, quantity):
            raise ValueError(
                f"Supplier {self.id} has insufficient stock for product {product_id}: "
                f"requested {quantity}, available {self.get_stock(product_id)}"
            )
        self.stock[product_id] -= quantity

    def restock(self, product_id: int, quantity: int) -> None:
        current = self.get_stock(product_id)
        self.stock[product_id] = min(current + quantity, self.stock_max)

    def __repr__(self) -> str:
        return f"Supplier(id={self.id}, name={self.name!r}, category_id={self.category_id})"
