"""旅行规划API路由"""

import asyncio
import json
import logging
from threading import Event, Lock
from typing import Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from ...models.schemas import (
    TripRequest,
    TripPlanResponse,
    TripPlanningProgress
)
from ...agents.trip_planner_agent import get_trip_planner_agent
from ...services.trip_progress import PlanningCancelled, ProgressCallback

router = APIRouter(prefix="/trip", tags=["旅行规划"])
logger = logging.getLogger(__name__)
# 共享 Agent 有可变的对话历史，所有规划入口必须串行访问。
_planning_lock = Lock()
HEARTBEAT_SECONDS = 15


def _run_planning(
    request: TripRequest,
    progress_callback: Optional[ProgressCallback] = None,
    cancelled: Optional[Event] = None,
):
    def report(message: str):
        if progress_callback:
            progress_callback(TripPlanningProgress(
                stage="initializing", percent=0, message=message
            ))

    report("正在连接旅行规划服务")
    if not _planning_lock.acquire(blocking=False):
        report("前面的规划任务正在处理中，正在排队等待")
        while not _planning_lock.acquire(timeout=0.25):
            if cancelled and cancelled.is_set():
                raise PlanningCancelled()
    try:
        if cancelled and cancelled.is_set():
            raise PlanningCancelled()
        report("正在初始化智能体和地图工具，首次使用可能需要较长时间")
        agent = get_trip_planner_agent()
        if cancelled and cancelled.is_set():
            raise PlanningCancelled()
        return agent.plan_trip(request, progress_callback=progress_callback)
    finally:
        _planning_lock.release()


@router.post(
    "/plan/stream",
    summary="实时生成旅行计划",
    description="通过 SSE 依次返回 progress、result 或 error 事件；长时间操作期间发送心跳。",
    response_class=StreamingResponse,
)
async def plan_trip_stream(request: TripRequest):
    async def events():
        loop = asyncio.get_running_loop()
        queue = asyncio.Queue()
        cancelled = Event()

        def send(event: str, payload: dict):
            if cancelled.is_set():
                raise PlanningCancelled()
            loop.call_soon_threadsafe(queue.put_nowait, (event, payload))

        def worker():
            percent = 0
            used_fallback = False

            def on_progress(progress: TripPlanningProgress):
                nonlocal percent, used_fallback
                percent = progress.percent
                used_fallback = used_fallback or progress.stage == "fallback"
                send("progress", progress.model_dump())

            try:
                plan = _run_planning(request, on_progress, cancelled)
                message = (
                    "已生成备用示例行程，景点、天气和预算等信息需自行核实"
                    if used_fallback else "旅行计划生成成功"
                )
                on_progress(TripPlanningProgress(
                    stage="completed", percent=100, status="completed", message=message
                ))
                send("result", TripPlanResponse(
                    success=True, message=message, data=plan
                ).model_dump(mode="json"))
            except PlanningCancelled:
                pass
            except Exception:
                logger.exception("实时生成旅行计划失败")
                if not cancelled.is_set():
                    send("error", TripPlanningProgress(
                        stage="error", percent=percent, status="error",
                        message="生成旅行计划失败，请稍后重试"
                    ).model_dump())

        # LLM/MCP 为同步调用，放入工作线程，避免阻塞进度推送和其他 API。
        task = asyncio.create_task(asyncio.to_thread(worker))
        try:
            while True:
                try:
                    event, payload = await asyncio.wait_for(
                        queue.get(), timeout=HEARTBEAT_SECONDS
                    )
                except asyncio.TimeoutError:
                    yield ": heartbeat\n\n"
                    continue
                yield f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"
                if event in ("result", "error"):
                    break
        finally:
            # 已发出的外部调用会在返回后停止，后续阶段不再执行。
            cancelled.set()
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    return StreamingResponse(events(), media_type="text/event-stream", headers={
        "Cache-Control": "no-cache",
        "X-Accel-Buffering": "no",
    })


@router.post(
    "/plan",
    response_model=TripPlanResponse,
    summary="生成旅行计划",
    description="根据用户输入的旅行需求,生成详细的旅行计划"
)
def plan_trip(request: TripRequest):
    """
    生成旅行计划

    Args:
        request: 旅行请求参数

    Returns:
        旅行计划响应
    """
    try:
        print(f"\n{'='*60}")
        print(f"📥 收到旅行规划请求:")
        print(f"   城市: {request.city}")
        print(f"   日期: {request.start_date} - {request.end_date}")
        print(f"   天数: {request.travel_days}")
        print(f"{'='*60}\n")

        # 获取Agent实例
        print("🔄 获取多智能体系统实例...")
        # 生成旅行计划
        print("🚀 开始生成旅行计划...")
        trip_plan = _run_planning(request)

        print("✅ 旅行计划生成成功,准备返回响应\n")

        return TripPlanResponse(
            success=True,
            message="旅行计划生成成功",
            data=trip_plan
        )

    except Exception as e:
        print(f"❌ 生成旅行计划失败: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"生成旅行计划失败: {str(e)}"
        )


@router.get(
    "/health",
    summary="健康检查",
    description="检查旅行规划服务是否正常"
)
async def health_check():
    """健康检查"""
    try:
        # 检查Agent是否可用
        agent = get_trip_planner_agent()
        
        return {
            "status": "healthy",
            "service": "trip-planner",
            "agent_name": agent.agent.name,
            "tools_count": len(agent.agent.list_tools())
        }
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=f"服务不可用: {str(e)}"
        )

