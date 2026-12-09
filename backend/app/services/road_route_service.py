"""高德 Web 服务坐标路线规划，无需启动 MCP 或调用 LLM。"""

import requests

from ..config import get_settings


class RoadRouteError(Exception):
    pass


def parse_route(data: dict, mode: str) -> dict:
    """保留各道路段独立几何，公交换乘间不添加虚构的直线。"""
    if data.get("status") != "1":
        raise RoadRouteError(f"高德路线查询失败：{data.get('info', 'UNKNOWN_ERROR')}")
    route = data.get("route") or {}
    options = route.get("transits" if mode == "transit" else "paths") or []
    if not options:
        raise RoadRouteError("当前两点间没有可用路线，请尝试其他交通方式")
    selected = options[0]
    paths = []

    def add_polyline(step):
        points = []
        for pair in (step.get("polyline") or "").split(";"):
            if pair:
                lng, lat = pair.split(",")
                points.append([float(lng), float(lat)])
        if len(points) >= 2:
            paths.append(points)

    if mode == "transit":
        for segment in selected.get("segments", []):
            for step in (segment.get("walking") or {}).get("steps", []):
                add_polyline(step)
            lines = (segment.get("bus") or {}).get("buslines") or []
            if lines:
                add_polyline(lines[0])
    else:
        for step in selected.get("steps", []):
            add_polyline(step)
    if not paths:
        raise RoadRouteError("高德未返回可绘制的道路路径")
    return {
        "paths": paths,
        "distance": float(selected.get("distance") or 0),
        "duration": float(selected.get("duration") or 0),
    }


def get_road_route(origin, destination, city: str, mode: str) -> dict:
    api_key = get_settings().amap_api_key
    if not api_key:
        raise RoadRouteError("后端未配置 AMAP_API_KEY")
    endpoint = {"driving": "driving", "walking": "walking", "transit": "transit/integrated"}[mode]
    params = {
        "key": api_key,
        "origin": f"{origin.longitude},{origin.latitude}",
        "destination": f"{destination.longitude},{destination.latitude}",
        "extensions": "all",
    }
    if mode == "transit":
        params.update(city=city, cityd=city)
    try:
        response = requests.get(f"https://restapi.amap.com/v3/direction/{endpoint}", params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError) as error:
        # 不把包含 key 的完整请求 URL 或异常返回给前端。
        raise RoadRouteError("高德路线服务连接失败，请稍后重试") from error
    return parse_route(data, mode)
