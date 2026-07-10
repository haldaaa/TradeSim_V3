from dataclasses import dataclass


@dataclass
class Product:
    id: int
    name: str
    base_price: float        # Fixed reference price — events may apply a temporary multiplier
    category_id: int
    is_active: bool = True

    def __repr__(self) -> str:
        return f"Product(id={self.id}, name={self.name!r}, base_price={self.base_price})"
