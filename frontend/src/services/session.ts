import { shallowRef } from 'vue'
import axios from 'axios'
import apiClient from './api'
import type { TripPlan } from '@/types'

export interface Account {
  id: number
  username: string
}

interface Credentials {
  username: string
  password: string
}

export interface TripSummary {
  id: number
  city: string
  start_date: string
  end_date: string
  created_at: string
  updated_at: string
}

interface TripRecord extends Omit<TripSummary, 'city' | 'start_date' | 'end_date'> {
  plan: TripPlan
}

interface PendingTrip {
  ownerId: number
  clientRequestId: string
  plan: TripPlan
}

const tokenKey = 'trip-planner-token'
const pendingKey = 'trip-planner-pending'
export const account = shallowRef<Account | null>(null)
const pendingTrip = shallowRef<PendingTrip | null>(null)

try {
  pendingTrip.value = JSON.parse(sessionStorage.getItem(pendingKey) ?? 'null')
} catch {
  sessionStorage.removeItem(pendingKey)
}

export function sessionToken() {
  return sessionStorage.getItem(tokenKey)
}

function expireSession() {
  sessionStorage.removeItem(tokenKey)
  account.value = null
}

export function clearPendingTrip() {
  sessionStorage.removeItem(pendingKey)
  pendingTrip.value = null
}

export function signOut() {
  clearPendingTrip()
  sessionStorage.removeItem('tripPlan')
  expireSession()
}

function setAccount(user: Account) {
  if (pendingTrip.value && pendingTrip.value.ownerId !== user.id) clearPendingTrip()
  account.value = user
}

function authConfig(token: string) {
  return { headers: { Authorization: `Bearer ${token}` }, timeout: 15000 }
}

export function apiError(error: unknown, fallback: string) {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail
    if (typeof detail === 'string') return detail
    if (error.response?.status === 422) return '提交的数据格式有误，请检查后重试'
    return fallback
  }
  return error instanceof Error ? error.message : fallback
}

export async function registerAccount(credentials: Credentials) {
  await apiClient.post('/api/auth/register', credentials, { timeout: 15000 })
}

export async function signIn(credentials: Credentials) {
  const { data } = await apiClient.post<{ access_token: string }>('/api/auth/login', credentials, { timeout: 15000 })
  const { data: user } = await apiClient.get<Account>('/api/auth/me', authConfig(data.access_token))
  sessionStorage.setItem(tokenKey, data.access_token)
  setAccount(user)
}

async function withSession<T>(request: (config: ReturnType<typeof authConfig>) => Promise<{ data: T }>) {
  const token = sessionToken()
  if (!token) throw new Error('请先登录')
  try {
    return (await request(authConfig(token))).data
  } catch (error) {
    if (axios.isAxiosError(error) && error.response?.status === 401 && token === sessionToken()) {
      expireSession()
    }
    throw error
  }
}

export async function restoreSession() {
  const token = sessionToken()
  if (!token || account.value) return
  const user = await withSession(config => apiClient.get<Account>('/api/auth/me', config))
  if (token === sessionToken()) setAccount(user)
}

export function getPendingTrip() {
  const pending = pendingTrip.value
  return pending && account.value?.id === pending.ownerId ? pending : null
}

function requestId() {
  const bytes = crypto.getRandomValues(new Uint8Array(16))
  bytes[6] = (bytes[6] & 0x0f) | 0x40
  bytes[8] = (bytes[8] & 0x3f) | 0x80
  const hex = Array.from(bytes, byte => byte.toString(16).padStart(2, '0')).join('')
  return [hex.slice(0, 8), hex.slice(8, 12), hex.slice(12, 16), hex.slice(16, 20), hex.slice(20)].join('-')
}

export function stageTrip(plan: TripPlan) {
  if (!account.value) throw new Error('请先登录')
  const pending = { ownerId: account.value.id, clientRequestId: requestId(), plan }
  pendingTrip.value = pending
  try {
    sessionStorage.setItem(pendingKey, JSON.stringify(pending))
  } catch {
    // A browser storage limit still allows retry within the open page.
  }
  return pending
}

export async function savePendingTrip(pending: PendingTrip) {
  if (pending !== getPendingTrip()) throw new Error('待保存行程已变化')
  const record = await withSession(config => apiClient.post<TripRecord>(
    '/api/trips', { plan: pending.plan, client_request_id: pending.clientRequestId }, config
  ))
  if (pending === getPendingTrip()) clearPendingTrip()
  return record
}

export function listTrips(signal?: AbortSignal) {
  return withSession(config => apiClient.get<TripSummary[]>('/api/trips', { ...config, signal }))
}

export function getTrip(id: string, signal?: AbortSignal) {
  return withSession(config => apiClient.get<TripRecord>(`/api/trips/${encodeURIComponent(id)}`, { ...config, signal }))
}

export function updateTrip(id: string, plan: TripPlan) {
  return withSession(config => apiClient.put<TripRecord>(`/api/trips/${encodeURIComponent(id)}`, { plan }, config))
}

export function deleteTrip(id: string) {
  return withSession(config => apiClient.delete(`/api/trips/${encodeURIComponent(id)}`, config))
}
