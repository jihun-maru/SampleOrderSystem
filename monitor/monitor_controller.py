from __future__ import annotations

from persistence.sample_repository import SampleRepository
from persistence.order_repository import OrderRepository
from persistence.production_repository import ProductionRepository
from model.order_status import OrderStatus


class MonitorController:
    def __init__(
        self,
        sample_repo: SampleRepository,
        order_repo: OrderRepository,
        production_repo: ProductionRepository,
    ) -> None:
        self._sample_repo = sample_repo
        self._order_repo = order_repo
        self._production_repo = production_repo

    def get_stock_summary(self) -> list[dict]:
        """시료별 재고 현황 반환. status: "여유" | "부족" | "고갈"."""
        samples = self._sample_repo.load_all()
        orders = self._order_repo.load_all()

        result = []
        for sample in samples:
            status = self._calc_stock_status(sample.stock, sample.sample_id, orders)
            result.append({
                "sample_id": sample.sample_id,
                "name": sample.name,
                "stock": sample.stock,
                "status": status,
            })
        return result

    def get_order_summary(self) -> dict[str, int]:
        """상태별 주문 건수 반환 (REJECTED 제외). 4개 키 항상 포함."""
        summary: dict[str, int] = {
            "RESERVED": 0,
            "PRODUCING": 0,
            "CONFIRMED": 0,
            "RELEASE": 0,
        }
        for order in self._order_repo.load_all():
            key = order.status.value
            if key in summary:
                summary[key] += 1
        return summary

    def get_production_summary(self) -> dict:
        """생산 라인 상태 반환. 파일 없으면 {"current_job": None, "queue": []}."""
        state = self._production_repo.load_state()
        if not state:
            return {"current_job": None, "queue": []}
        return {
            "current_job": state.get("current_job", None),
            "queue": state.get("queue", []),
        }

    def _calc_stock_status(self, stock: int, sample_id: str, orders: list) -> str:
        active_qty = sum(
            o.quantity
            for o in orders
            if o.sample_id == sample_id
            and o.status in (OrderStatus.CONFIRMED, OrderStatus.PRODUCING)
        )
        if stock == 0:
            return "고갈"
        if stock < active_qty:
            return "부족"
        return "여유"
