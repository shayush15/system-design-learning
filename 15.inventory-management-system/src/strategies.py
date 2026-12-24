from __future__ import annotations

from abc import ABC, abstractmethod

from models import InsufficientStockError, ReservationItem


class AllocationStrategy(ABC):
    """Determines how a multi-SKU order is allocated across warehouses."""

    @abstractmethod
    def allocate(
        self,
        sku_quantities: dict[str, int],
        available_by_sku: dict[str, dict[str, int]],
    ) -> list[ReservationItem]:
        """Return ReservationItems or raise InsufficientStockError."""


class SingleWarehouseFirstStrategy(AllocationStrategy):
    """Prefers fulfilling the entire order from a single warehouse; falls back to split if allowed."""

    def __init__(self, allow_split_fallback: bool = True) -> None:
        self._allow_split_fallback = allow_split_fallback

    def allocate(
        self,
        sku_quantities: dict[str, int],
        available_by_sku: dict[str, dict[str, int]],
    ) -> list[ReservationItem]:
        # Gather all candidate warehouses
        all_warehouses: set[str] = set()
        for wh_map in available_by_sku.values():
            all_warehouses.update(wh_map.keys())

        # Try single warehouse fulfillment first (deterministic sorted order)
        for wh_id in sorted(all_warehouses):
            if all(
                available_by_sku.get(sku_id, {}).get(wh_id, 0) >= qty
                for sku_id, qty in sku_quantities.items()
            ):
                return [
                    ReservationItem(warehouse_id=wh_id, sku_id=sku_id, quantity=qty)
                    for sku_id, sorted_qty in sorted(sku_quantities.items())
                    for qty in [sorted_qty]
                ]

        if not self._allow_split_fallback:
            raise InsufficientStockError(
                "No single warehouse can fulfill the complete order and split is disabled"
            )

        return SplitWarehouseStrategy().allocate(sku_quantities, available_by_sku)


class SplitWarehouseStrategy(AllocationStrategy):
    """Allocates each SKU across warehouses (largest available first) to maximize fulfillment."""

    def allocate(
        self,
        sku_quantities: dict[str, int],
        available_by_sku: dict[str, dict[str, int]],
    ) -> list[ReservationItem]:
        items: list[ReservationItem] = []
        for sku_id in sorted(sku_quantities.keys()):
            needed = sku_quantities[sku_id]
            wh_map = available_by_sku.get(sku_id, {})
            # Sort by highest available first, then warehouse_id for determinism
            candidates = sorted(wh_map.items(), key=lambda kv: (-kv[1], kv[0]))
            for wh_id, avail in candidates:
                if needed == 0:
                    break
                if avail <= 0:
                    continue
                take = min(needed, avail)
                items.append(ReservationItem(warehouse_id=wh_id, sku_id=sku_id, quantity=take))
                needed -= take
            if needed > 0:
                total_avail = sum(wh_map.values())
                raise InsufficientStockError(
                    f"Insufficient total stock for {sku_id}: "
                    f"requested={sku_quantities[sku_id]}, available={total_avail}"
                )
        return items
