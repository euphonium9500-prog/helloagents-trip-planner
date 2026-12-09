import type { TripPlan } from '@/types'

export type RouteMode = 'auto' | 'driving' | 'walking' | 'transit'
export interface RouteProgress {
  completed: number
  total: number
  failed: number
  distance: number
  duration: number
}

export function resolveRouteMode(mode: RouteMode, transportation: string): Exclude<RouteMode, 'auto'> {
  if (mode !== 'auto') return mode
  if (/公交|公共交通|地铁/.test(transportation)) return 'transit'
  if (/步行/.test(transportation)) return 'walking'
  return 'driving'
}

export interface RoadRoute {
  paths: [number, number][][]
  distance: number
  duration: number
}

export type RouteFetcher = (body: {
  origin: { longitude: number; latitude: number }
  destination: { longitude: number; latitude: number }
  city: string
  mode: Exclude<RouteMode, 'auto'>
}, signal: AbortSignal) => Promise<RoadRoute>

// 后端请求高德真实道路几何，前端只绘制返回的路径，不连接跨日景点。
export function createRouteRenderer(AMap: any, map: any, fetchRoute: RouteFetcher) {
  let generation = 0
  let controller: AbortController | null = null
  const overlays: any[] = []

  function clear() {
    generation++
    controller?.abort()
    controller = null
    if (overlays.length) map.remove(overlays.splice(0))
  }

  async function render(plan: TripPlan, mode: RouteMode, onProgress: (state: RouteProgress) => void) {
    clear()
    const current = generation
    controller = new AbortController()
    const signal = controller.signal
    const legs = plan.days.flatMap((day, dayIndex) => day.attractions.slice(1).map((to, index) => ({
      from: day.attractions[index], to, dayIndex,
      mode: resolveRouteMode(mode, day.transportation)
    })))
    const state: RouteProgress = { completed: 0, total: legs.length, failed: 0, distance: 0, duration: 0 }
    onProgress({ ...state })
    for (const leg of legs) {
      if (current !== generation) return
      let result: RoadRoute | null = null
      try {
        result = await fetchRoute({ origin: leg.from.location, destination: leg.to.location, city: plan.city, mode: leg.mode }, signal)
        if (!result.paths.length) throw new Error('高德未返回可绘制路线')
      } catch {
        result = null
      }
      // 取消请求和迟到的结果都不能重新绘制路线。
      if (current !== generation) return
      state.completed++
      if (result) {
        for (const path of result.paths) {
          const line = new AMap.Polyline({
            path,
            strokeColor: ['#1E5EFF', '#16a085', '#d46b08', '#722ed1'][leg.dayIndex % 4],
            strokeWeight: 5, strokeOpacity: 0.85, showDir: true
          })
          overlays.push(line)
          map.add(line)
        }
        state.distance += result.distance
        state.duration += result.duration
      } else state.failed++
      onProgress({ ...state })
    }
  }

  return { render, clear }
}
