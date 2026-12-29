<template>
  <div class="result-container">
    <div class="result-route-texture" aria-hidden="true">
      <svg viewBox="0 0 1200 760" preserveAspectRatio="none">
        <path d="M-80 170 C180 80 280 260 470 174 S760 56 1270 208" />
        <path d="M-40 630 C240 470 370 690 590 532 S920 420 1260 570" />
      </svg>
    </div>
    <div class="result-city-point result-city-point-one" aria-hidden="true"></div>
    <div class="result-city-point result-city-point-two" aria-hidden="true"></div>
    <!-- 页面头部 -->
    <div class="page-header">
      <a-button class="back-button" size="large" @click="goBack">
        {{ tripId ? '← 返回历史行程' : '← 返回首页' }}
      </a-button>
      <div v-if="tripPlan" class="result-actions" role="group" aria-label="行程操作">
        <a-button v-if="isPending" type="primary" :loading="saving" @click="retrySave">重试保存</a-button>
        <a-popconfirm v-if="isPending" title="确定放弃这份待保存行程？" ok-text="放弃" cancel-text="取消" @confirm="discardPending">
          <a-button :disabled="saving">放弃保存</a-button>
        </a-popconfirm>
        <a-button v-if="!editMode && !isPending" class="edit-action" @click="toggleEditMode" :disabled="deleting">
          <template #icon><EditOutlined aria-hidden="true" /></template>
          编辑行程
        </a-button>
        <a-button v-if="editMode" @click="saveChanges" type="primary" :loading="saving">
          保存修改
        </a-button>
        <a-button v-if="editMode" @click="cancelEdit" type="default" :disabled="saving">
          取消编辑
        </a-button>
        <a-popconfirm v-if="tripId && !editMode" title="确定删除这份行程？" ok-text="删除" cancel-text="取消" @confirm="removeTrip">
          <a-button danger :loading="deleting">
            <template #icon><DeleteOutlined aria-hidden="true" /></template>
            删除行程
          </a-button>
        </a-popconfirm>

        <!-- 导出按钮 -->
        <a-dropdown v-if="!editMode" :trigger="['click']">
          <template #overlay>
            <a-menu>
              <a-menu-item key="image" @click="exportAsImage">
                导出为图片
              </a-menu-item>
              <a-menu-item key="pdf" @click="exportAsPDF">
                导出为PDF
              </a-menu-item>
            </a-menu>
          </template>
          <a-button type="default">
            <template #icon><DownloadOutlined aria-hidden="true" /></template>
            导出行程 <DownOutlined class="export-chevron" aria-hidden="true" />
          </a-button>
        </a-dropdown>
      </div>
    </div>

    <a-alert v-if="isPending && tripPlan" type="warning" show-icon :message="saveError || '这份行程尚未保存，可以查看、导出或重试保存。'" />
    <div v-if="tripPlan" class="content-wrapper" :inert="saving && editMode">
      <!-- 侧边导航 -->
      <div class="side-nav">
        <a-affix :offset-top="80">
          <a-menu mode="inline" :selected-keys="[activeSection]" @click="scrollToSection">
            <a-menu-item key="overview">
              <span>行程概览</span>
            </a-menu-item>
            <a-menu-item key="budget" v-if="tripPlan.budget">
              <span>预算明细</span>
            </a-menu-item>
            <a-menu-item key="map">
              <span>景点地图</span>
            </a-menu-item>
            <a-sub-menu key="days" title="每日行程">
              <a-menu-item v-for="(day, index) in tripPlan.days" :key="`day-${index}`">
                第{{ day.day_index + 1 }}天
              </a-menu-item>
            </a-sub-menu>
            <a-menu-item key="weather" v-if="tripPlan.weather_info && tripPlan.weather_info.length > 0">
              <span>天气信息</span>
            </a-menu-item>
          </a-menu>
        </a-affix>
      </div>

      <!-- 主内容区 -->
      <div class="main-content">
        <!-- 顶部信息区:左侧概览+预算,右侧地图 -->
        <div class="top-info-section">
          <!-- 左侧:行程概览和预算明细 -->
          <div class="left-info">
            <!-- 行程概览 -->
            <a-card id="overview" :title="`${tripPlan.city}旅行计划`" :bordered="false" class="overview-card">
              <div class="overview-content">
                <div class="info-item">
                  <span class="info-label">日期:</span>
                  <span class="info-value">{{ tripPlan.start_date }} 至 {{ tripPlan.end_date }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">💡 建议:</span>
                  <span class="info-value">{{ tripPlan.overall_suggestions }}</span>
                </div>
              </div>
            </a-card>

            <!-- 预算明细 -->
            <a-card id="budget" v-if="tripPlan.budget" title="预算明细" :bordered="false" class="budget-card">
              <div class="budget-grid">
                <div class="budget-item">
                  <div class="budget-label">景点门票</div>
                  <div class="budget-value">¥{{ tripPlan.budget.total_attractions }}</div>
                </div>
                <div class="budget-item">
                  <div class="budget-label">酒店住宿</div>
                  <div class="budget-value">¥{{ tripPlan.budget.total_hotels }}</div>
                </div>
                <div class="budget-item">
                  <div class="budget-label">餐饮费用</div>
                  <div class="budget-value">¥{{ tripPlan.budget.total_meals }}</div>
                </div>
                <div class="budget-item">
                  <div class="budget-label">交通费用</div>
                  <div class="budget-value">¥{{ tripPlan.budget.total_transportation }}</div>
                </div>
              </div>
              <div class="budget-total">
                <span class="total-label">预估总费用</span>
                <span class="total-value">¥{{ tripPlan.budget.total }}</span>
              </div>
            </a-card>
          </div>

          <!-- 右侧:地图 -->
          <div class="right-map">
            <a-card id="map" title="景点地图" :bordered="false" class="map-card">
              <template #extra>
                <a-space>
                  <span>真实路线</span>
                  <a-switch v-model:checked="routesEnabled" checked-children="开" un-checked-children="关" />
                </a-space>
              </template>
              <div class="route-controls">
                <a-select v-model:value="routeMode" :disabled="!routesEnabled" style="width: 100%" aria-label="路线交通方式">
                  <a-select-option value="auto">按行程交通方式（混合按驾车）</a-select-option>
                  <a-select-option value="driving">驾车路线</a-select-option>
                  <a-select-option value="walking">步行路线</a-select-option>
                  <a-select-option value="transit">公交 / 地铁路线</a-select-option>
                </a-select>
                <div class="route-status" role="status" aria-live="polite">{{ routeStatus }}</div>
              </div>
              <div id="amap-container" class="route-map"></div>
            </a-card>
          </div>
        </div>

        <!-- 每日行程:可折叠 -->
        <a-card title="每日行程" :bordered="false" class="days-card">
          <a-collapse v-model:activeKey="activeDays" accordion>
            <a-collapse-panel
              v-for="(day, index) in tripPlan.days"
              :key="index"
              :id="`day-${index}`"
            >
              <template #header>
                <div class="day-header">
                  <span class="day-title">第{{ day.day_index + 1 }}天</span>
                  <span class="day-date">{{ day.date }}</span>
                </div>
              </template>

              <!-- 行程基本信息 -->
              <div class="day-info">
                <div class="info-row">
                  <span class="label">行程描述:</span>
                  <span class="value">{{ day.description }}</span>
                </div>
                <div class="info-row">
                  <span class="label">交通方式:</span>
                  <span class="value">{{ day.transportation }}</span>
                </div>
                <div class="info-row">
                  <span class="label">住宿:</span>
                  <span class="value">{{ day.accommodation }}</span>
                </div>
              </div>

              <!-- 景点安排 -->
              <a-divider orientation="left">
                <span class="itinerary-section-label"><EnvironmentOutlined aria-hidden="true" /> 景点安排</span>
              </a-divider>
              <a-list
                :data-source="day.attractions"
                :grid="{ gutter: 16, column: 2 }"
              >
                <template #renderItem="{ item, index }">
                  <a-list-item>
                    <a-card :title="item.name" size="small" class="attraction-card">
                      <!-- 编辑模式下的操作按钮 -->
                      <template #extra v-if="editMode">
                        <a-space>
                          <a-button
                            size="small"
                            @click="moveAttraction(day.day_index, index, 'up')"
                            :disabled="index === 0"
                          >
                            ↑
                          </a-button>
                          <a-button
                            size="small"
                            @click="moveAttraction(day.day_index, index, 'down')"
                            :disabled="index === day.attractions.length - 1"
                          >
                            ↓
                          </a-button>
                          <a-button
                            size="small"
                            danger
                            @click="deleteAttraction(day.day_index, index)"
                          >
                            🗑️
                          </a-button>
                        </a-space>
                      </template>

                      <!-- 景点图片 -->
                      <div class="attraction-image-wrapper">
                        <img
                          :src="getAttractionImage(item.name)"
                          :alt="item.name"
                          class="attraction-image"
                          @error="handleImageError"
                        />
                        <div class="attraction-badge">
                          <span class="badge-number">{{ index + 1 }}</span>
                        </div>
                        <div v-if="item.ticket_price" class="price-tag">
                          ¥{{ item.ticket_price }}
                        </div>
                      </div>

                      <!-- 编辑模式下可编辑的字段 -->
                      <div v-if="editMode">
                        <p><strong>地址:</strong></p>
                        <a-input v-model:value="item.address" size="small" style="margin-bottom: 8px" />

                        <p><strong>游览时长(分钟):</strong></p>
                        <a-input-number v-model:value="item.visit_duration" :min="10" :max="480" size="small" style="width: 100%; margin-bottom: 8px" />

                        <p><strong>描述:</strong></p>
                        <a-textarea v-model:value="item.description" :rows="2" size="small" style="margin-bottom: 8px" />
                      </div>

                      <!-- 查看模式 -->
                      <div v-else>
                        <p><strong>地址:</strong> {{ item.address }}</p>
                        <p><strong>游览时长:</strong> {{ item.visit_duration }}分钟</p>
                        <p><strong>描述:</strong> {{ item.description }}</p>
                        <p v-if="item.rating"><strong>评分:</strong> {{ item.rating }}⭐</p>
                      </div>
                    </a-card>
                  </a-list-item>
                </template>
              </a-list>

              <!-- 酒店推荐 -->
              <a-divider v-if="day.hotel" orientation="left">
                <span class="itinerary-section-label"><HomeOutlined aria-hidden="true" /> 住宿推荐</span>
              </a-divider>
              <a-card v-if="day.hotel" size="small" class="hotel-card">
                <template #title>
                  <span class="hotel-title">{{ day.hotel.name }}</span>
                </template>
                <a-descriptions :column="2" size="small">
                  <a-descriptions-item label="地址">{{ day.hotel.address }}</a-descriptions-item>
                  <a-descriptions-item label="类型">{{ day.hotel.type }}</a-descriptions-item>
                  <a-descriptions-item label="价格范围">{{ day.hotel.price_range }}</a-descriptions-item>
                  <a-descriptions-item label="评分">{{ day.hotel.rating }}⭐</a-descriptions-item>
                  <a-descriptions-item label="距离" :span="2">{{ day.hotel.distance }}</a-descriptions-item>
                </a-descriptions>
              </a-card>

              <!-- 餐饮安排 -->
              <a-divider orientation="left">🍽️ 餐饮安排</a-divider>
              <a-descriptions :column="1" bordered size="small">
                <a-descriptions-item
                  v-for="meal in day.meals"
                  :key="meal.type"
                  :label="getMealLabel(meal.type)"
                >
                  {{ meal.name }}
                  <span v-if="meal.description"> - {{ meal.description }}</span>
                </a-descriptions-item>
              </a-descriptions>
            </a-collapse-panel>
          </a-collapse>
        </a-card>

        <a-card id="weather" v-if="tripPlan.weather_info && tripPlan.weather_info.length > 0" title="天气信息" style="margin-top: 20px" :bordered="false">
        <a-list
          :data-source="tripPlan.weather_info"
          :grid="{ gutter: 16, column: 3 }"
        >
          <template #renderItem="{ item }">
            <a-list-item>
              <a-card size="small" class="weather-card">
                <div class="weather-date">{{ item.date }}</div>
                <div class="weather-info-row">
                  <span class="weather-icon">☀️</span>
                  <div>
                    <div class="weather-label">白天</div>
                    <div class="weather-value">{{ item.day_weather }} {{ item.day_temp }}°C</div>
                  </div>
                </div>
                <div class="weather-info-row">
                  <span class="weather-icon">🌙</span>
                  <div>
                    <div class="weather-label">夜间</div>
                    <div class="weather-value">{{ item.night_weather }} {{ item.night_temp }}°C</div>
                  </div>
                </div>
                <div class="weather-wind">
                  💨 {{ item.wind_direction }} {{ item.wind_power }}
                </div>
              </a-card>
            </a-list-item>
          </template>
        </a-list>
        </a-card>
      </div>
    </div>

    <a-spin v-else-if="loading" tip="正在加载行程…" style="display: block; margin: 32px auto" />
    <a-empty v-else>
      <template #image>
        <div style="font-size: 80px;">🗺️</div>
      </template>
      <template #description>
        <span>{{ loadError || '暂无旅行计划，请先创建行程' }}</span>
      </template>
      <a-button v-if="tripId && loadError" @click="loadPlan">重试加载</a-button>
      <a-button type="primary" @click="goBack">{{ tripId ? '返回历史行程' : '返回首页' }}</a-button>
    </a-empty>

    <!-- 回到顶部按钮 -->
    <a-back-top :visibility-height="300">
      <div class="back-top-button">
        ↑
      </div>
    </a-back-top>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { message } from 'ant-design-vue'
import { DeleteOutlined, DownloadOutlined, DownOutlined, EditOutlined, EnvironmentOutlined, HomeOutlined } from '@ant-design/icons-vue'
import AMapLoader from '@amap/amap-jsapi-loader'
import html2canvas from 'html2canvas'
import jsPDF from 'jspdf'
import type { TripPlan } from '@/types'
import { createRouteRenderer, type RouteMode, type RouteProgress } from '@/services/mapRoutes'
import { fetchRoadRoute } from '@/services/api'
import { apiError, clearPendingTrip, deleteTrip, getPendingTrip, getTrip, savePendingTrip, updateTrip } from '@/services/session'

const router = useRouter()
const route = useRoute()
const tripId = typeof route.params.id === 'string' ? route.params.id : ''
const isPending = route.name === 'PendingResult'
const loading = ref(Boolean(tripId))
const saving = ref(false)
const deleting = ref(false)
const loadError = ref('')
const saveError = ref('')
const controller = new AbortController()
const tripPlan = ref<TripPlan | null>(null)
const editMode = ref(false)
const originalPlan = ref<TripPlan | null>(null)
const activeSection = ref('overview')
const activeDays = ref<number[]>([0]) // 默认展开第一天
let map: any = null
let routeRenderer: ReturnType<typeof createRouteRenderer> | null = null
let disposed = false
const routesEnabled = ref(false)
const routeMode = ref<RouteMode>('auto')
const routeStatus = ref('开启后按每天的景点顺序查询高德实际路线')

const updateRoutes = () => {
  routeRenderer?.clear()
  if (!routesEnabled.value) {
    routeStatus.value = '路线已关闭，仅显示景点位置'
    return
  }
  if (!routeRenderer || !tripPlan.value) {
    routeStatus.value = '等待地图加载后查询路线'
    return
  }
  void routeRenderer.render(tripPlan.value, routeMode.value, (state: RouteProgress) => {
    if (!state.total) {
      routeStatus.value = '每天至少需要两个景点才能规划路线'
    } else if (state.completed < state.total) {
      routeStatus.value = `正在查询路线 ${state.completed}/${state.total}…`
    } else {
      const summary = `已规划 ${state.total - state.failed}/${state.total} 段，约 ${(state.distance / 1000).toFixed(1)} 公里 / ${Math.ceil(state.duration / 60)} 分钟`
      routeStatus.value = state.failed
        ? `${summary}；${state.failed} 段查询失败，请检查交通方式、高德服务权限或网络`
        : `${summary}（仅交通，不含游览时间）`
    }
  })
}

watch([routesEnabled, routeMode], updateRoutes)
watch(tripPlan, updateRoutes)
onBeforeUnmount(() => {
  disposed = true
  controller.abort()
  routeRenderer?.clear()
  map?.destroy()
})

async function loadPlan() {
  loadError.value = ''
  loading.value = true
  try {
    let plan: TripPlan | null
    if (tripId) plan = (await getTrip(tripId, controller.signal)).plan
    else if (isPending) plan = getPendingTrip()?.plan ?? null
    else plan = JSON.parse(sessionStorage.getItem('tripPlan') ?? 'null')
    if (disposed) return
    tripPlan.value = plan
    if (plan) {
      await nextTick()
      if (!disposed) void initMap()
    }
  } catch (error) {
    if (!disposed) loadError.value = apiError(error, '行程加载失败，请重试')
  } finally {
    loading.value = false
  }
}

onMounted(loadPlan)

const goBack = () => {
  void router.push({ name: tripId ? 'History' : 'Home' })
}

// 滚动到指定区域
const scrollToSection = ({ key }: { key: string }) => {
  activeSection.value = key
  const element = document.getElementById(key)
  if (element) {
    element.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }
}

// 切换编辑模式
const toggleEditMode = () => {
  editMode.value = true
  // 保存原始数据用于取消编辑
  originalPlan.value = JSON.parse(JSON.stringify(tripPlan.value))
  message.info('进入编辑模式')
}

// 保存修改
const saveChanges = async () => {
  if (!tripPlan.value || saving.value) return
  saving.value = true
  try {
    if (tripId) {
      const record = await updateTrip(tripId, tripPlan.value)
      if (disposed) return
      tripPlan.value = record.plan
    } else {
      sessionStorage.setItem('tripPlan', JSON.stringify(tripPlan.value))
    }
    editMode.value = false
    originalPlan.value = null
    message.success('修改已保存')
    await nextTick()
    if (!disposed) void initMap()
  } catch (error) {
    if (!disposed) message.error(apiError(error, '保存失败，编辑内容已保留，请重试'))
  } finally {
    saving.value = false
  }
}

async function retrySave() {
  const pending = getPendingTrip()
  if (!pending || saving.value) return
  saving.value = true
  saveError.value = ''
  try {
    const record = await savePendingTrip(pending)
    if (disposed) return
    message.success('行程已保存')
    await router.replace({ name: 'SavedResult', params: { id: record.id } })
  } catch (error) {
    if (!disposed) saveError.value = apiError(error, '保存失败，请稍后重试')
  } finally {
    saving.value = false
  }
}

function discardPending() {
  if (saving.value) return
  clearPendingTrip()
  void router.replace({ name: 'Home' })
}

async function removeTrip() {
  if (deleting.value) return
  deleting.value = true
  try {
    await deleteTrip(tripId)
    if (disposed) return
    message.success('行程已删除')
    await router.replace({ name: 'History' })
  } catch (error) {
    if (!disposed) message.error(apiError(error, '删除失败，请重试'))
  } finally {
    deleting.value = false
  }
}

// 取消编辑
const cancelEdit = () => {
  if (originalPlan.value) {
    tripPlan.value = JSON.parse(JSON.stringify(originalPlan.value))
  }
  editMode.value = false
  message.info('已取消编辑')
}

// 删除景点
const deleteAttraction = (dayIndex: number, attrIndex: number) => {
  if (!tripPlan.value) return

  const day = tripPlan.value.days[dayIndex]
  if (day.attractions.length <= 1) {
    message.warning('每天至少需要保留一个景点')
    return
  }

  day.attractions.splice(attrIndex, 1)
  message.success('景点已删除')
}

// 移动景点顺序
const moveAttraction = (dayIndex: number, attrIndex: number, direction: 'up' | 'down') => {
  if (!tripPlan.value) return

  const day = tripPlan.value.days[dayIndex]
  const attractions = day.attractions

  if (direction === 'up' && attrIndex > 0) {
    [attractions[attrIndex], attractions[attrIndex - 1]] = [attractions[attrIndex - 1], attractions[attrIndex]]
  } else if (direction === 'down' && attrIndex < attractions.length - 1) {
    [attractions[attrIndex], attractions[attrIndex + 1]] = [attractions[attrIndex + 1], attractions[attrIndex]]
  }
}

const getMealLabel = (type: string): string => {
  const labels: Record<string, string> = {
    breakfast: '早餐',
    lunch: '午餐',
    dinner: '晚餐',
    snack: '小吃'
  }
  return labels[type] || type
}

// 加载所有景点图片(图片由后端代理,无需前端fetch,直接将img指向后端接口)

// 获取景点图片: 直接指向后端代理接口,由后端转发Unsplash图片字节流,
// 避免浏览器直连images.unsplash.com被网络环境拦截导致图片不显示
const getAttractionImage = (name: string): string => {
  const baseUrl = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/$/, '')
  return `${baseUrl}/api/poi/photo?name=${encodeURIComponent(name)}`
}

// 图片加载失败时的处理
const handleImageError = (event: Event) => {
  const img = event.target as HTMLImageElement
  // 使用灰色占位图
  img.src = 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" width="400" height="300"%3E%3Crect width="400" height="300" fill="%23f0f0f0"/%3E%3Ctext x="50%25" y="50%25" dominant-baseline="middle" text-anchor="middle" font-family="sans-serif" font-size="18" fill="%23999"%3E图片加载失败%3C/text%3E%3C/svg%3E'
}



// 导出为图片
const exportAsImage = async () => {
  try {
    message.loading({ content: '正在生成图片...', key: 'export', duration: 0 })

    const element = document.querySelector('.main-content') as HTMLElement
    if (!element) {
      throw new Error('未找到内容元素')
    }

    // 创建一个独立的容器
    const exportContainer = document.createElement('div')
    exportContainer.style.width = element.offsetWidth + 'px'
    exportContainer.style.backgroundColor = '#f5f7fa'
    exportContainer.style.padding = '20px'

    // 复制所有内容
    exportContainer.innerHTML = element.innerHTML

    // 处理地图截图
    const mapContainer = document.getElementById('amap-container')
    if (mapContainer && map) {
      const mapCanvas = mapContainer.querySelector('canvas')
      if (mapCanvas) {
        const mapSnapshot = mapCanvas.toDataURL('image/png')
        const exportMapContainer = exportContainer.querySelector('#amap-container')
        if (exportMapContainer) {
          exportMapContainer.innerHTML = `<img src="${mapSnapshot}" style="width:100%;height:100%;object-fit:cover;" />`
        }
      }
    }

    // 移除所有ant-card类,替换为纯div
    const cards = exportContainer.querySelectorAll('.ant-card')
    cards.forEach((card) => {
      const cardEl = card as HTMLElement
      try {
        cardEl.className = '' // 移除所有类
        cardEl.style.setProperty('background-color', '#ffffff')
        cardEl.style.setProperty('border-radius', '12px')
        cardEl.style.setProperty('box-shadow', '0 4px 12px rgba(0, 0, 0, 0.1)')
        cardEl.style.setProperty('margin-bottom', '20px')
        cardEl.style.setProperty('overflow', 'hidden')
      } catch (err) {
        console.error('设置卡片样式失败:', err)
      }
    })

    // 处理卡片头部
    const cardHeads = exportContainer.querySelectorAll('.ant-card-head')
    cardHeads.forEach((head) => {
      const headEl = head as HTMLElement
      try {
        headEl.style.setProperty('background-color', '#1E5EFF')
        headEl.style.setProperty('color', '#ffffff')
        headEl.style.setProperty('padding', '16px 24px')
        headEl.style.setProperty('font-size', '18px')
        headEl.style.setProperty('font-weight', '600')
      } catch (err) {
        console.error('设置卡片头部样式失败:', err)
      }
    })

    // 处理卡片内容
    const cardBodies = exportContainer.querySelectorAll('.ant-card-body')
    cardBodies.forEach((body) => {
      const bodyEl = body as HTMLElement
      bodyEl.style.setProperty('background-color', '#ffffff')
      bodyEl.style.setProperty('padding', '24px')
    })

    // 处理酒店卡片头部
    const hotelCards = exportContainer.querySelectorAll('.hotel-card')
    hotelCards.forEach((card) => {
      const head = card.querySelector('.ant-card-head') as HTMLElement
      if (head) {
        head.style.setProperty('background-color', '#2B6DE8')
      }
      (card as HTMLElement).style.setProperty('background-color', '#EDF3FF')
    })

    // 处理天气卡片
    const weatherCards = exportContainer.querySelectorAll('.weather-card')
    weatherCards.forEach((card) => {
      (card as HTMLElement).style.setProperty('background-color', '#EDF3FF')
    })

    // 处理预算总计
    const budgetTotal = exportContainer.querySelector('.budget-total')
    if (budgetTotal) {
      const el = budgetTotal as HTMLElement
      el.style.setProperty('background-color', '#1E5EFF')
      el.style.setProperty('color', '#ffffff')
      el.style.setProperty('padding', '20px')
      el.style.setProperty('border-radius', '12px')
      el.style.setProperty('margin-bottom', '20px')
    }

    // 处理预算项
    const budgetItems = exportContainer.querySelectorAll('.budget-item')
    budgetItems.forEach((item) => {
      const el = item as HTMLElement
      el.style.setProperty('background-color', '#f5f7fa')
      el.style.setProperty('padding', '16px')
      el.style.setProperty('border-radius', '8px')
      el.style.setProperty('margin-bottom', '12px')
    })

    // 添加到body(隐藏)
    exportContainer.style.position = 'absolute'
    exportContainer.style.left = '-9999px'
    document.body.appendChild(exportContainer)

    const canvas = await html2canvas(exportContainer, {
      backgroundColor: '#f5f7fa',
      scale: 2,
      logging: false,
      useCORS: true,
      allowTaint: true
    })

    // 移除容器
    document.body.removeChild(exportContainer)

    // 转换为图片并下载
    const link = document.createElement('a')
    link.download = `旅行计划_${tripPlan.value?.city}_${new Date().getTime()}.png`
    link.href = canvas.toDataURL('image/png')
    link.click()

    message.success({ content: '图片导出成功!', key: 'export' })
  } catch (error: any) {
    console.error('导出图片失败:', error)
    message.error({ content: `导出图片失败: ${error.message}`, key: 'export' })
  }
}

// 导出为PDF
const exportAsPDF = async () => {
  try {
    message.loading({ content: '正在生成PDF...', key: 'export', duration: 0 })

    const element = document.querySelector('.main-content') as HTMLElement
    if (!element) {
      throw new Error('未找到内容元素')
    }

    // 创建一个独立的容器
    const exportContainer = document.createElement('div')
    exportContainer.style.width = element.offsetWidth + 'px'
    exportContainer.style.backgroundColor = '#f5f7fa'
    exportContainer.style.padding = '20px'

    // 复制所有内容
    exportContainer.innerHTML = element.innerHTML

    // 处理地图截图
    const mapContainer = document.getElementById('amap-container')
    if (mapContainer && map) {
      const mapCanvas = mapContainer.querySelector('canvas')
      if (mapCanvas) {
        const mapSnapshot = mapCanvas.toDataURL('image/png')
        const exportMapContainer = exportContainer.querySelector('#amap-container')
        if (exportMapContainer) {
          exportMapContainer.innerHTML = `<img src="${mapSnapshot}" style="width:100%;height:100%;object-fit:cover;" />`
        }
      }
    }

    // 移除所有ant-card类,替换为纯div
    const cards = exportContainer.querySelectorAll('.ant-card')
    cards.forEach((card) => {
      const cardEl = card as HTMLElement
      try {
        cardEl.className = ''
        cardEl.style.setProperty('background-color', '#ffffff')
        cardEl.style.setProperty('border-radius', '12px')
        cardEl.style.setProperty('box-shadow', '0 4px 12px rgba(0, 0, 0, 0.1)')
        cardEl.style.setProperty('margin-bottom', '20px')
        cardEl.style.setProperty('overflow', 'hidden')
      } catch (err) {
        console.error('设置卡片样式失败:', err)
      }
    })

    // 处理卡片头部
    const cardHeads = exportContainer.querySelectorAll('.ant-card-head')
    cardHeads.forEach((head) => {
      const headEl = head as HTMLElement
      try {
        headEl.style.setProperty('background-color', '#1E5EFF')
        headEl.style.setProperty('color', '#ffffff')
        headEl.style.setProperty('padding', '16px 24px')
        headEl.style.setProperty('font-size', '18px')
        headEl.style.setProperty('font-weight', '600')
      } catch (err) {
        console.error('设置卡片头部样式失败:', err)
      }
    })

    // 处理卡片内容
    const cardBodies = exportContainer.querySelectorAll('.ant-card-body')
    cardBodies.forEach((body) => {
      const bodyEl = body as HTMLElement
      bodyEl.style.setProperty('background-color', '#ffffff')
      bodyEl.style.setProperty('padding', '24px')
    })

    // 处理酒店卡片头部
    const hotelCards = exportContainer.querySelectorAll('.hotel-card')
    hotelCards.forEach((card) => {
      const head = card.querySelector('.ant-card-head') as HTMLElement
      if (head) {
        head.style.setProperty('background-color', '#2B6DE8')
      }
      (card as HTMLElement).style.setProperty('background-color', '#EDF3FF')
    })

    // 处理天气卡片
    const weatherCards = exportContainer.querySelectorAll('.weather-card')
    weatherCards.forEach((card) => {
      (card as HTMLElement).style.setProperty('background-color', '#EDF3FF')
    })

    // 处理预算总计
    const budgetTotal = exportContainer.querySelector('.budget-total')
    if (budgetTotal) {
      const el = budgetTotal as HTMLElement
      el.style.setProperty('background-color', '#1E5EFF')
      el.style.setProperty('color', '#ffffff')
      el.style.setProperty('padding', '20px')
      el.style.setProperty('border-radius', '12px')
      el.style.setProperty('margin-bottom', '20px')
    }

    // 处理预算项
    const budgetItems = exportContainer.querySelectorAll('.budget-item')
    budgetItems.forEach((item) => {
      const el = item as HTMLElement
      el.style.setProperty('background-color', '#f5f7fa')
      el.style.setProperty('padding', '16px')
      el.style.setProperty('border-radius', '8px')
      el.style.setProperty('margin-bottom', '12px')
    })

    // 添加到body(隐藏)
    exportContainer.style.position = 'absolute'
    exportContainer.style.left = '-9999px'
    document.body.appendChild(exportContainer)

    const canvas = await html2canvas(exportContainer, {
      backgroundColor: '#f5f7fa',
      scale: 2,
      logging: false,
      useCORS: true,
      allowTaint: true
    })

    // 移除容器
    document.body.removeChild(exportContainer)

    const imgData = canvas.toDataURL('image/png')
    const pdf = new jsPDF({
      orientation: 'portrait',
      unit: 'mm',
      format: 'a4'
    })

    const imgWidth = 210 // A4宽度(mm)
    const imgHeight = (canvas.height * imgWidth) / canvas.width

    // 如果内容高度超过一页,分页处理
    let heightLeft = imgHeight
    let position = 0

    pdf.addImage(imgData, 'PNG', 0, position, imgWidth, imgHeight)
    heightLeft -= 297 // A4高度

    while (heightLeft > 0) {
      position = heightLeft - imgHeight
      pdf.addPage()
      pdf.addImage(imgData, 'PNG', 0, position, imgWidth, imgHeight)
      heightLeft -= 297
    }

    pdf.save(`旅行计划_${tripPlan.value?.city}_${new Date().getTime()}.pdf`)

    message.success({ content: 'PDF导出成功!', key: 'export' })
  } catch (error: any) {
    console.error('导出PDF失败:', error)
    message.error({ content: `导出PDF失败: ${error.message}`, key: 'export' })
  }
}

// 初始化地图
const initMap = async () => {
  try {
    routeRenderer?.clear()
    routeRenderer = null
    map?.destroy()
    map = null
    const AMap = await AMapLoader.load({
      key: import.meta.env.VITE_AMAP_WEB_JS_KEY,  // 高德地图Web端(JS API) Key
      version: '2.0',
      plugins: ['AMap.Marker', 'AMap.InfoWindow', 'AMap.Polyline']
    })
    if (disposed) return

    // 创建地图实例
    map = new AMap.Map('amap-container', {
      zoom: 12,
      center: [116.397128, 39.916527], // 默认中心点(北京)
      viewMode: '3D'
    })

    routeRenderer = createRouteRenderer(AMap, map, fetchRoadRoute)
    // 添加景点标记
    addAttractionMarkers(AMap)
    updateRoutes()

    message.success('地图加载成功')
  } catch (error) {
    console.error('地图加载失败:', error)
    message.error('地图加载失败')
  }
}

// 添加景点标记
const addAttractionMarkers = (AMap: any) => {
  if (!tripPlan.value) return

  const markers: any[] = []
  const allAttractions: any[] = []

  // 收集所有景点
  tripPlan.value.days.forEach((day, dayIndex) => {
    day.attractions.forEach((attraction, attrIndex) => {
      if (attraction.location && attraction.location.longitude && attraction.location.latitude) {
        allAttractions.push({
          ...attraction,
          dayIndex,
          attrIndex
        })
      }
    })
  })

  // 创建标记
  allAttractions.forEach((attraction, index) => {
    const marker = new AMap.Marker({
      position: [attraction.location.longitude, attraction.location.latitude],
      title: attraction.name,
      label: {
        content: `<div style="background: #1E5EFF; color: white; padding: 4px 8px; border-radius: 4px; font-size: 12px;">${index + 1}</div>`,
        offset: new AMap.Pixel(0, -30)
      }
    })

    // 创建信息窗口
    const infoWindow = new AMap.InfoWindow({
      content: `
        <div style="padding: 10px;">
          <h4 style="margin: 0 0 8px 0;">${attraction.name}</h4>
          <p style="margin: 4px 0;"><strong>地址:</strong> ${attraction.address}</p>
          <p style="margin: 4px 0;"><strong>游览时长:</strong> ${attraction.visit_duration}分钟</p>
          <p style="margin: 4px 0;"><strong>描述:</strong> ${attraction.description}</p>
          <p style="margin: 4px 0; color: #1E5EFF;"><strong>第${attraction.dayIndex + 1}天 景点${attraction.attrIndex + 1}</strong></p>
        </div>
      `,
      offset: new AMap.Pixel(0, -30)
    })

    // 点击标记显示信息窗口
    marker.on('click', () => {
      infoWindow.open(map, marker.getPosition())
    })

    markers.push(marker)
  })

  // 添加标记到地图
  map.add(markers)

  // 自动调整视野以包含所有标记
  if (allAttractions.length > 0) {
    map.setFitView(markers)
  }

}
</script>

<style scoped>
.route-controls {
  padding: 12px;
  flex-shrink: 0;
}

.route-map {
  width: 100%;
  flex: 1;
  min-height: 320px;
}

.route-status {
  margin-top: 6px;
  color: #666;
  font-size: 12px;
}

.result-container {
  min-height: 100vh;
  background: #f5f6f7;
  padding: 40px 20px;
}

.page-header {
  max-width: 1200px;
  margin: 0 auto 30px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  animation: fadeInDown 0.6s ease-out;
}

.back-button {
  border-radius: 8px;
  font-weight: 600;
  border-color: #1E5EFF;
  color: #1E5EFF;
}

.back-button:hover {
  background: #EDF3FF !important;
  border-color: #1E5EFF !important;
  color: #1E5EFF !important;
}

/* 携程蓝主按钮 */
.page-header :deep(.ant-btn-primary) {
  background: #1E5EFF;
  border: none;
  border-radius: 8px;
  font-weight: 600;
}

.page-header :deep(.ant-btn-primary:hover) {
  background: #2B6DE8 !important;
}

/* 内容布局 */
.content-wrapper {
  max-width: 1400px;
  margin: 0 auto;
  display: flex;
  gap: 24px;
}

.side-nav {
  width: 240px;
  flex-shrink: 0;
}

.side-nav :deep(.ant-menu) {
  border-radius: 12px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
  background: white;
}

.side-nav :deep(.ant-menu-item) {
  margin: 4px 8px;
  border-radius: 8px;
  transition: all 0.3s ease;
}

.side-nav :deep(.ant-menu-item-selected) {
  background: linear-gradient(135deg, #3D7EFF 0%, #1E5EFF 100%);
  color: white;
}

.side-nav :deep(.ant-menu-item:hover) {
  background: rgba(30, 94, 255, 0.08);
}

.main-content {
  flex: 1;
  min-width: 0;
}

/* 景点图片样式 */
.attraction-image-wrapper {
  position: relative;
  margin-bottom: 12px;
  border-radius: 8px;
  overflow: hidden;
}

.attraction-image {
  width: 100%;
  height: 200px;
  object-fit: cover;
  transition: transform 0.3s ease;
}

.attraction-image-wrapper:hover .attraction-image {
  transform: scale(1.05);
}

.attraction-badge {
  position: absolute;
  top: 12px;
  left: 12px;
  background: linear-gradient(135deg, #3D7EFF 0%, #1E5EFF 100%);
  color: white;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: bold;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
}

.badge-number {
  font-size: 18px;
}

.price-tag {
  position: absolute;
  top: 12px;
  right: 12px;
  background: rgba(255, 68, 0, 0.92);
  color: white;
  padding: 4px 12px;
  border-radius: 12px;
  font-weight: bold;
  font-size: 14px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
}

/* 天气卡片样式 */
.weather-card {
  background: linear-gradient(135deg, #EDF3FF 0%, #DCE9FF 100%);
  border: none !important;
  transition: all 0.3s ease;
}

.weather-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 16px rgba(0, 0, 0, 0.15);
}

.weather-date {
  font-size: 16px;
  font-weight: bold;
  color: #2B6DE8;
  margin-bottom: 12px;
  text-align: center;
}

.weather-info-row {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
}

.weather-icon {
  font-size: 24px;
}

.weather-label {
  font-size: 12px;
  color: #666;
}

.weather-value {
  font-size: 16px;
  font-weight: 600;
  color: #2B6DE8;
}

.weather-wind {
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px solid rgba(43, 109, 232, 0.2);
  text-align: center;
  color: #2B6DE8;
  font-size: 14px;
}

/* 回到顶部按钮 */
.back-top-button {
  width: 50px;
  height: 50px;
  background: linear-gradient(135deg, #3D7EFF 0%, #1E5EFF 100%);
  color: white;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  font-weight: bold;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
  cursor: pointer;
  transition: all 0.3s ease;
}

.back-top-button:hover {
  transform: scale(1.1);
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.4);
}

/* 酒店卡片样式 */
.hotel-card {
  background: linear-gradient(135deg, #EDF3FF 0%, #DCE9FF 100%);
  border: none !important;
}

.hotel-card :deep(.ant-card-head) {
  background: linear-gradient(135deg, #2B6DE8 0%, #1E5EFF 100%);
}

.hotel-title {
  color: white !important;
  font-weight: 600;
}

/* 顶部信息区布局 */
.top-info-section {
  display: flex;
  gap: 20px;
  margin-bottom: 20px;
}

.left-info {
  flex: 0 0 400px;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.right-map {
  flex: 1;
}

/* 行程概览卡片 */
.overview-card {
  height: fit-content;
}

.overview-content {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.info-label {
  font-size: 14px;
  font-weight: 600;
  color: #666;
}

.info-value {
  font-size: 15px;
  color: #333;
  line-height: 1.6;
}

/* 预算卡片 */
.budget-card {
  height: fit-content;
}

.budget-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
  margin-bottom: 16px;
}

.budget-item {
  text-align: center;
  padding: 12px;
  background: linear-gradient(135deg, #f5f7fa 0%, #ffffff 100%);
  border-radius: 8px;
  border: 1px solid #e8e8e8;
}

.budget-label {
  font-size: 13px;
  color: #666;
  margin-bottom: 8px;
}

.budget-value {
  font-size: 20px;
  font-weight: 700;
  color: #1E5EFF;
}

.budget-total {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px;
  background: linear-gradient(135deg, #3D7EFF 0%, #1E5EFF 100%);
  border-radius: 8px;
  color: white;
}

.total-label {
  font-size: 16px;
  font-weight: 600;
}

.total-value {
  font-size: 28px;
  font-weight: 700;
}

/* 地图卡片 */
.map-card {
  height: 100%;
  min-height: 500px;
}

.map-card :deep(.ant-card-body) {
  height: calc(100% - 57px);
  padding: 0;
  display: flex;
  flex-direction: column;
}

/* 每日行程卡片 */
.days-card {
  margin-top: 20px;
}

.day-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.day-title {
  font-size: 18px;
  font-weight: 600;
  color: #333;
}

.day-date {
  font-size: 14px;
  color: #999;
}

.day-info {
  margin-bottom: 20px;
  padding: 16px;
  background: linear-gradient(135deg, #f5f7fa 0%, #ffffff 100%);
  border-radius: 8px;
  border: 1px solid #e8e8e8;
}

.info-row {
  display: flex;
  gap: 12px;
  margin-bottom: 8px;
}

.info-row:last-child {
  margin-bottom: 0;
}

.info-row .label {
  font-weight: 600;
  color: #666;
  min-width: 100px;
}

.info-row .value {
  color: #333;
  flex: 1;
}

/* 卡片样式优化 */
:deep(.ant-card) {
  border-radius: 12px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
  margin-bottom: 20px;
  transition: all 0.3s ease;
  animation: fadeInUp 0.6s ease-out;
}

:deep(.ant-card:hover) {
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
}

:deep(.ant-card-head) {
  background: linear-gradient(135deg, #3D7EFF 0%, #1E5EFF 100%);
  color: white !important;
  border-radius: 12px 12px 0 0;
  font-weight: 600;
}

:deep(.ant-card-head-title) {
  color: white !important;
  font-size: 18px;
}

:deep(.ant-card-head-title span) {
  color: white !important;
}

/* Collapse样式 */
:deep(.ant-collapse) {
  border: none;
  background: transparent;
}

:deep(.ant-collapse-item) {
  margin-bottom: 16px;
  border: 1px solid #e8e8e8;
  border-radius: 12px;
  overflow: hidden;
}

:deep(.ant-collapse-header) {
  background: linear-gradient(135deg, #f5f7fa 0%, #ffffff 100%);
  padding: 16px 20px !important;
  font-weight: 600;
}

:deep(.ant-collapse-content) {
  border-top: 1px solid #e8e8e8;
}

:deep(.ant-collapse-content-box) {
  padding: 20px;
}

/* 统计卡片样式 */
:deep(.ant-statistic-title) {
  font-size: 14px;
  color: #666;
  margin-bottom: 8px;
}

:deep(.ant-statistic-content) {
  font-size: 24px;
  font-weight: 600;
  color: #1E5EFF;
}

/* 景点卡片样式 */
:deep(.ant-list-item) {
  transition: all 0.3s ease;
}

:deep(.ant-list-item:hover) {
  transform: scale(1.02);
}

/* 动画 */
@keyframes fadeInDown {
  from {
    opacity: 0;
    transform: translateY(-20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* 响应式设计 */
@media (max-width: 768px) {
  .result-container {
    padding: 20px 10px;
  }

  .page-header {
    flex-direction: column;
    gap: 16px;
  }
}
</style>

<style scoped>
.result-container { position: relative; isolation: isolate; overflow: hidden; background: linear-gradient(145deg, #f3f8fd 0%, #f8fbfd 48%, #f4fbfa 100%); padding: 32px 20px 64px; }
.result-container::before, .result-container::after { content: ''; position: absolute; z-index: -1; border-radius: 50%; pointer-events: none; filter: blur(8px); }
.result-container::before { width: 420px; height: 420px; top: -180px; right: -120px; background: rgba(11, 132, 243, .12); }
.result-container::after { width: 360px; height: 360px; bottom: -170px; left: -130px; background: rgba(15, 159, 154, .10); }
.result-container > :not(.result-route-texture):not(.result-city-point) { position: relative; z-index: 1; }
.result-route-texture { position: absolute; inset: 0; z-index: 0; opacity: .26; pointer-events: none; }
.result-route-texture svg { width: 100%; height: 100%; }
.result-route-texture path { fill: none; stroke: rgba(11, 132, 243, .24); stroke-width: 1.4; stroke-dasharray: 4 11; }
.result-city-point { position: absolute; z-index: 0; width: 10px; height: 10px; border: 2px solid rgba(255, 255, 255, .96); border-radius: 50%; background: var(--color-accent); box-shadow: 0 0 0 6px rgba(244, 123, 32, .12); pointer-events: none; }
.result-city-point-one { top: 22%; right: 14%; }
.result-city-point-two { top: 71%; left: 12%; background: var(--color-secondary); box-shadow: 0 0 0 6px rgba(15, 159, 154, .12); }
.page-header { max-width: 1240px; margin-bottom: 24px; gap: 12px; }
.result-actions { display: flex; align-items: center; justify-content: center; flex-wrap: wrap; gap: 8px; }
.result-actions :deep(.ant-btn) {
  min-height: 44px;
  padding-inline: 14px;
  border-radius: 12px;
  font-family: inherit;
  font-size: 14px;
  font-weight: 600;
}
.result-actions :deep(.ant-btn-default:not(.ant-btn-dangerous):not(:disabled)) {
  border-color: #cfe0ef;
  color: #35506d;
}
.result-actions :deep(.ant-btn-default:not(.ant-btn-dangerous):not(:disabled):hover) {
  border-color: #8cc8f8;
  background: #f4faff;
  color: var(--color-primary-deep);
}
.result-actions :deep(.edit-action:not(:disabled)) { background: #edf6ff; }
.result-actions :deep(.ant-btn-dangerous:not(:disabled)) {
  border-color: #efc9c9;
  background: #fff5f5;
  color: #a62a32;
}
.result-actions :deep(.ant-btn-dangerous:not(:disabled):hover) {
  border-color: #dd969a;
  background: #ffebeb;
  color: #8f1925;
}
.result-actions .export-chevron { margin-inline-start: 4px; font-size: 10px; }
.itinerary-section-label { display: inline-flex; align-items: center; gap: 6px; vertical-align: middle; }
.back-button { border-color: #cfe0ef; color: #35506d; border-radius: 12px; background: #fff; }
.back-button:hover { border-color: #8cc8f8 !important; color: #0b84f3 !important; background: #f4faff !important; }
.content-wrapper { max-width: 1240px; gap: 20px; }
.side-nav :deep(.ant-menu) { border: 1px solid #e1ebf4; border-radius: 16px; box-shadow: 0 8px 24px rgba(16,35,63,.06); }
.side-nav :deep(.ant-menu-item-selected) { background: #eaf5ff; color: #075ec4; }
.side-nav :deep(.ant-menu-item:hover) { background: #f4faff; }
:deep(.ant-card) { border: 1px solid rgba(255, 255, 255, .78); border-radius: 16px; background: rgba(255, 255, 255, .78); box-shadow: 0 10px 26px rgba(16,35,63,.07); -webkit-backdrop-filter: blur(16px); backdrop-filter: blur(16px); }
:deep(.ant-card-head) { border-bottom: 1px solid rgba(220, 231, 242, .78); background: rgba(255, 255, 255, .58); color: #10233f !important; border-radius: 16px 16px 0 0; }
:deep(.ant-card-head-title), :deep(.ant-card-head-title span) { color: #10233f !important; font-family: 'Space Grotesk', 'DM Sans', sans-serif; }
.weather-card, .hotel-card { background: rgba(242, 251, 255, .72); }
.weather-card :deep(.ant-card-head), .hotel-card :deep(.ant-card-head) { background: rgba(255, 255, 255, .48); }
.budget-total { background: linear-gradient(110deg, #0b84f3, #0f9f9a); }
.budget-value, :deep(.ant-statistic-content) { color: #0b84f3; }
.attraction-badge { background: #0b84f3; }
.price-tag { background: #f47b20; }
.route-map { border-radius: 0 0 16px 16px; overflow: hidden; }
.day-info { background: #f8fbfd; border-color: #e1ebf4; }
.day-title { color: #10233f; }
.day-date, .info-label { color: #61758b; }
.day-info .value, .info-value { color: #304862; }
:deep(.ant-collapse-item) { border-color: #e1ebf4; border-radius: 14px; }
:deep(.ant-collapse-header) { background: #f8fbfd; }
.back-top-button { background: linear-gradient(135deg, #0b84f3, #0f9f9a); }
</style>

