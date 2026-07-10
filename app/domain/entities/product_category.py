from dataclasses import dataclass, field


@dataclass
class ProductCategory:
    id: int
    name: str
    is_active: bool = True

    def __repr__(self) -> str:
        return f"ProductCategory(id={self.id}, name={self.name!r})"
