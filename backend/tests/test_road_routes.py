import unittest
from unittest.mock import Mock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.routes.map import router
from app.services.road_route_service import parse_route, RoadRouteError, get_road_route
from app.api.routes.map import RouteCoordinate


class RoadRouteTests(unittest.TestCase):
    def test_driving_and_walking_parse_actual_steps(self):
        data = {"status": "1", "route": {"paths": [{"distance": "500", "duration": "300", "steps": [
            {"polyline": "116.1,39.1;116.2,39.2;116.3,39.1"},
        ]}]}}
        for mode in ("driving", "walking"):
            result = parse_route(data, mode)
            self.assertEqual(len(result["paths"][0]), 3)
            self.assertEqual(result["distance"], 500)
            self.assertEqual(result["duration"], 300)

    def test_transit_includes_walking_and_first_bus_line_separately(self):
        data = {"status": "1", "route": {"transits": [{"distance": "900", "duration": "600", "segments": [{
            "walking": {"steps": [{"polyline": "116,39;116.1,39.1"}]},
            "bus": {"buslines": [{"polyline": "116.1,39.1;116.2,39.2"}, {"polyline": "117,39;117.1,39.1"}]}
        }]}]}}
        result = parse_route(data, "transit")
        self.assertEqual(len(result["paths"]), 2)
        self.assertEqual(result["paths"][1][-1], [116.2, 39.2])

    def test_rejects_api_errors_empty_routes_and_empty_geometry(self):
        for data in ({"status": "0", "info": "INVALID_USER_KEY"}, {"status": "1", "route": {}},
                     {"status": "1", "route": {"paths": [{"steps": []}]}}):
            with self.assertRaises(RoadRouteError):
                parse_route(data, "driving")

    def test_transit_uses_configured_web_service_key_and_city(self):
        response = Mock()
        response.json.return_value = {"status": "1", "route": {"transits": [{"segments": [{
            "walking": {"steps": [{"polyline": "116,39;116.1,39.1"}]}
        }]}]}}
        point = RouteCoordinate(longitude=116, latitude=39)
        with patch('app.services.road_route_service.get_settings', return_value=Mock(amap_api_key='test-key')), \
             patch('app.services.road_route_service.requests.get', return_value=response) as get:
            get_road_route(point, point, "北京", "transit")
        self.assertTrue(get.call_args.args[0].endswith('/transit/integrated'))
        self.assertEqual(get.call_args.kwargs['params']['city'], '北京')
        self.assertEqual(get.call_args.kwargs['params']['key'], 'test-key')

    def test_endpoint_validation_and_provider_failure(self):
        app = FastAPI()
        app.include_router(router, prefix='/api')
        client = TestClient(app)
        body = {"origin": {"longitude": 116, "latitude": 39}, "destination": {"longitude": 116.1, "latitude": 39.1}, "city": "北京", "mode": "driving"}
        with patch('app.api.routes.map.get_road_route', return_value={"paths": [[[116, 39], [116.1, 39.1]]], "distance": 1, "duration": 2}):
            self.assertEqual(client.post('/api/map/route/coordinates', json=body).status_code, 200)
        for invalid in ({**body, 'mode': 'invalid'}, {**body, 'origin': {'longitude': 181, 'latitude': 39}}):
            self.assertEqual(client.post('/api/map/route/coordinates', json=invalid).status_code, 422)
        with patch('app.api.routes.map.get_road_route', side_effect=RoadRouteError('高德服务不可用')):
            response = client.post('/api/map/route/coordinates', json=body)
            self.assertEqual(response.status_code, 502)
            self.assertEqual(response.json()['detail'], '高德服务不可用')
