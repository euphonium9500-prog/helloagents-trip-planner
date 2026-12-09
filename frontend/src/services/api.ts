import axios from 'axios'
import type { TripFormData, TripPlanResponse, TripPlanningProgress } from '@/types'
import { readTripPlanStream } from './tripStream'
import type { RouteFetcher, RoadRoute } from './mapRoutes'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

export const fetchRoadRoute: RouteFetcher = async (body, signal) => {
  const response = await apiClient.post<RoadRoute>('/api/map/route/coordinates', body, { signal, timeout: 20000 })
  return response.data
}

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 600000, // 10分钟超时:多智能体生成+LLM限流重试,完整行程通常需要数分钟
  headers: {
    'Content-Type': 'application/json'
  }
})

// 请求拦截器
apiClient.interceptors.request.use(
  (config) => {
    console.log('发送请求:', config.method?.toUpperCase(), config.url)
    return config
  },
  (error) => {
    console.error('请求错误:', error)
    return Promise.reject(error)
  }
)

// 响应拦截器
apiClient.interceptors.response.use(
  (response) => {
    console.log('收到响应:', response.status, response.config.url)
    return response
  },
  (error) => {
    console.error('响应错误:', error.response?.status, error.message)
    return Promise.reject(error)
  }
)

/**
 * 生成旅行计划
 */
export async function generateTripPlan(formData: TripFormData): Promise<TripPlanResponse> {
  try {
    const response = await apiClient.post<TripPlanResponse>('/api/trip/plan', formData)
    return response.data
  } catch (error: any) {
    console.error('生成旅行计划失败:', error)
    throw new Error(error.response?.data?.detail || error.message || '生成旅行计划失败')
  }
}

/** 生成计划的同时接收后端真实进度，保留原来的非流式接口供其他调用方使用。 */
export async function generateTripPlanStream(
  formData: TripFormData,
  onProgress: (progress: TripPlanningProgress) => void,
  signal?: AbortSignal
): Promise<TripPlanResponse> {
  const controller = new AbortController()
  const abort = () => controller.abort()
  signal?.addEventListener('abort', abort, { once: true })
  if (signal?.aborted) abort()
  let timedOut = false
  const timeout = setTimeout(() => {
    timedOut = true
    controller.abort()
  }, 600000)

  try {
    const response = await fetch(`${API_BASE_URL.replace(/\/$/, '')}/api/trip/plan/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
      body: JSON.stringify(formData),
      signal: controller.signal
    })
    if (!response.ok) {
      const error = await response.json().catch(() => ({}))
      const detail = Array.isArray(error.detail)
        ? error.detail.map((item: { msg: string }) => item.msg).join('；')
        : error.detail
      throw new Error(detail || `规划请求失败（${response.status}）`)
    }
    if (!response.body) throw new Error('当前浏览器不支持实时进度，请更换浏览器重试')
    return await readTripPlanStream(response.body, onProgress)
  } catch (error) {
    if (timedOut) throw new Error('旅行规划已超时，请稍后重试')
    if (error instanceof TypeError) throw new Error('无法连接规划服务，请检查网络后重试')
    throw error
  } finally {
    clearTimeout(timeout)
    signal?.removeEventListener('abort', abort)
  }
}

/**
 * 健康检查
 */
export async function healthCheck(): Promise<any> {
  try {
    const response = await apiClient.get('/health')
    return response.data
  } catch (error: any) {
    console.error('健康检查失败:', error)
    throw new Error(error.message || '健康检查失败')
  }
}

export default apiClient

