"""旅行规划的请求级进度回调。"""

from typing import Callable

from ..models.schemas import TripPlanningProgress

ProgressCallback = Callable[[TripPlanningProgress], None]


class PlanningCancelled(Exception):
    """客户端已离开，在下一个阶段或工具调用处停止规划。"""
