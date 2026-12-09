"""不调用真实 LLM/MCP 的规划进度回归测试。"""

import asyncio
import json
import threading
import unittest
from unittest.mock import Mock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.agents.trip_planner_agent import FixedSimpleAgent, MultiAgentTripPlanner
from app.api.routes import trip
from app.models.schemas import TripPlan, TripPlanningProgress, TripRequest
from app.services.trip_progress import PlanningCancelled


def request_data():
    return TripRequest(
        city="北京", start_date="2026-11-10", end_date="2026-11-10",
        travel_days=1, transportation="公共交通", accommodation="经济型酒店"
    )


def plan_data():
    return TripPlan(
        city="北京", start_date="2026-11-10", end_date="2026-11-10",
        days=[], overall_suggestions="提前预约"
    )


def fake_planner(response=None):
    planner = MultiAgentTripPlanner.__new__(MultiAgentTripPlanner)
    for name in ("attraction_agent", "weather_agent", "hotel_agent", "planner_agent"):
        setattr(planner, name, Mock())
        getattr(planner, name).run.return_value = "查询结果"
    planner.planner_agent.run.return_value = response or plan_data().model_dump_json()
    return planner


class PlannerProgressTests(unittest.TestCase):
    def test_tool_activity_matches_execution_and_is_not_sent_to_llm(self):
        agent = FixedSimpleAgent.__new__(FixedSimpleAgent)
        agent._history = []
        agent.enable_tool_calling = True
        agent._get_enhanced_system_prompt = Mock(return_value="system")
        agent.llm = Mock()
        agent.llm.invoke.side_effect = ["[TOOL_CALL]", "搜索完成"]
        agent._parse_tool_calls = Mock(side_effect=[[
            {"tool_name": "amap_maps_text_search", "parameters": {}, "original": "[TOOL_CALL]"}
        ], []])
        agent._execute_tool_call = Mock(return_value="地点列表")
        agent.add_message = Mock()
        messages = []

        def activity(message):
            messages.append(message)
            if message == "正在调用高德地点搜索":
                agent._execute_tool_call.assert_not_called()
            if message == "高德地点搜索已返回，正在整理查询结果":
                agent._execute_tool_call.assert_called_once()

        self.assertEqual(agent.run("查询景点", on_activity=activity), "搜索完成")
        self.assertEqual(len(messages), 4)
        for call in agent.llm.invoke.call_args_list:
            self.assertNotIn("on_activity", call.kwargs)

    def test_stages_follow_real_work_and_reset_history(self):
        planner = fake_planner()
        stages = []

        def progress(event):
            stages.append(event.stage)
            if event.stage == "weather":
                planner.attraction_agent.run.assert_called_once()
                planner.weather_agent.run.assert_not_called()
            if event.stage == "validating":
                planner.planner_agent.run.assert_called_once()

        result = planner.plan_trip(request_data(), progress)
        self.assertEqual(result.city, "北京")
        self.assertEqual(stages, ["attractions", "weather", "hotels", "itinerary", "validating"])
        for agent in (planner.attraction_agent, planner.weather_agent, planner.hotel_agent, planner.planner_agent):
            agent.clear_history.assert_called_once()

    def test_invalid_result_reports_fallback(self):
        events = []
        result = fake_planner("不是 JSON").plan_trip(request_data(), events.append)
        self.assertEqual(len(result.days), 1)
        self.assertEqual(events[-1].stage, "fallback")
        self.assertEqual(events[-1].status, "warning")

    def test_agent_failure_reports_fallback(self):
        planner = fake_planner()
        planner.attraction_agent.run.side_effect = RuntimeError("service down")
        events = []
        planner.plan_trip(request_data(), events.append)
        self.assertEqual(events[-1].stage, "fallback")
        planner.weather_agent.run.assert_not_called()

    def test_cancellation_does_not_create_fallback(self):
        planner = fake_planner()
        planner._create_fallback_plan = Mock()
        with self.assertRaises(PlanningCancelled):
            planner.plan_trip(request_data(), Mock(side_effect=PlanningCancelled))
        planner._create_fallback_plan.assert_not_called()
        planner.attraction_agent.run.assert_not_called()


class StreamingProgressTests(unittest.IsolatedAsyncioTestCase):
    async def read_until(self, iterator, event):
        frames = []
        while True:
            frame = await asyncio.wait_for(anext(iterator), timeout=2)
            frames.append(frame)
            if frame.startswith(f"event: {event}\n"):
                return frames

    async def test_progress_arrives_before_worker_finishes_and_heartbeats_continue(self):
        release = threading.Event()
        finished = threading.Event()
        planner = Mock()

        def plan(request, progress_callback):
            progress_callback(TripPlanningProgress(stage="attractions", percent=10, message="搜索景点"))
            release.wait(timeout=3)
            finished.set()
            return plan_data()

        planner.plan_trip.side_effect = plan
        with patch.object(trip, "get_trip_planner_agent", return_value=planner), patch.object(trip, "HEARTBEAT_SECONDS", 0.02):
            response = await trip.plan_trip_stream(request_data())
            iterator = response.body_iterator
            try:
                while True:
                    frame = await asyncio.wait_for(anext(iterator), 2)
                    if '"stage": "attractions"' in frame:
                        break
                self.assertFalse(finished.is_set(), "进度必须在规划完成前发送")
                self.assertEqual(await asyncio.wait_for(anext(iterator), 2), ": heartbeat\n\n")
                release.set()
                frames = await self.read_until(iterator, "result")
                self.assertIn('"percent": 100', "".join(frames))
                payload = json.loads(frames[-1].split("data: ", 1)[1])
                self.assertEqual(payload["data"]["city"], "北京")
            finally:
                release.set()
                await iterator.aclose()

    async def test_initialization_failure_is_terminal_error(self):
        with patch.object(trip, "get_trip_planner_agent", side_effect=RuntimeError("init failure")):
            response = await trip.plan_trip_stream(request_data())
            frames = [frame async for frame in response.body_iterator]
        self.assertTrue(frames[-1].startswith("event: error\n"))
        self.assertNotIn("event: result", "".join(frames))
        self.assertNotIn("init failure", frames[-1])

    async def test_disconnection_stops_before_next_stage_and_releases_lock(self):
        entered = threading.Event()
        release = threading.Event()
        stopped = threading.Event()
        next_stage = Mock()
        planner = Mock()

        def plan(request, progress_callback):
            try:
                progress_callback(TripPlanningProgress(stage="attractions", percent=10, message="搜索景点"))
                entered.set()
                release.wait(timeout=3)
                progress_callback(TripPlanningProgress(stage="weather", percent=30, message="查询天气"))
                next_stage()
                return plan_data()
            finally:
                stopped.set()

        planner.plan_trip.side_effect = plan
        with patch.object(trip, "get_trip_planner_agent", return_value=planner):
            response = await trip.plan_trip_stream(request_data())
            iterator = response.body_iterator
            try:
                while True:
                    frame = await asyncio.wait_for(anext(iterator), 2)
                    if '"stage": "attractions"' in frame:
                        break
                await iterator.aclose()
            finally:
                release.set()
                await asyncio.to_thread(stopped.wait, 2)
        next_stage.assert_not_called()
        self.assertFalse(trip._planning_lock.locked())

    async def test_queue_can_be_cancelled_without_starting_agent(self):
        cancelled = threading.Event()
        events = []
        trip._planning_lock.acquire()
        try:
            with patch.object(trip, "get_trip_planner_agent") as get_agent:
                task = asyncio.create_task(asyncio.to_thread(
                    trip._run_planning, request_data(), events.append, cancelled
                ))
                while len(events) < 2:
                    await asyncio.sleep(0.001)
                self.assertIn("排队", events[-1].message)
                cancelled.set()
                with self.assertRaises(PlanningCancelled):
                    await asyncio.wait_for(task, 2)
                get_agent.assert_not_called()
        finally:
            trip._planning_lock.release()


class ApiCompatibilityTests(unittest.TestCase):
    def setUp(self):
        app = FastAPI()
        app.include_router(trip.router, prefix="/api")
        self.client = TestClient(app)

    def test_stream_rejects_invalid_request_before_opening_connection(self):
        response = self.client.post("/api/trip/plan/stream", json={})
        self.assertEqual(response.status_code, 422)

    def test_original_endpoint_still_returns_json(self):
        planner = Mock()
        planner.plan_trip.return_value = plan_data()
        with patch.object(trip, "get_trip_planner_agent", return_value=planner):
            response = self.client.post("/api/trip/plan", json=request_data().model_dump())
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["success"])


if __name__ == "__main__":
    unittest.main()
