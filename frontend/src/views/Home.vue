<template>
  <div class="home-container">
    <!-- 携程式蓝色渐变头图 -->
    <div class="hero">
      <div class="hero-inner">
        <div class="hero-kicker">AI itinerary studio</div>
        <h1 class="hero-title">智能旅行<span>助手</span></h1>
        <p class="hero-subtitle">基于多智能体的个性化旅行规划，让每一次出行都完美无忧</p>
      </div>
      <!-- 装饰光斑 -->
      <div class="hero-glow glow-1"></div>
      <div class="hero-glow glow-2"></div>
      <div class="hero-route-lines" aria-hidden="true">
        <svg viewBox="0 0 960 360" preserveAspectRatio="none">
          <path d="M-40 284 C140 230 182 306 316 230 S518 74 680 164 S846 246 1000 82" />
          <path d="M64 42 C204 118 256 76 390 126 S642 302 892 220" />
        </svg>
      </div>
      <div class="city-point city-point-one" aria-hidden="true"></div>
      <div class="city-point city-point-two" aria-hidden="true"></div>
      <div class="city-point city-point-three" aria-hidden="true"></div>
    </div>

    <!-- 表单卡:上浮与头图衔接,携程搜索卡式样 -->
    <div id="planner" class="form-card">
      <a-alert v-if="hasPendingTrip" type="warning" show-icon message="有一份行程等待保存">
        <template #action>
          <router-link :to="{ name: 'PendingResult' }">查看并重试</router-link>
        </template>
      </a-alert>
      <a-form
        :model="formData"
        :disabled="loading"
        layout="vertical"
        @finish="handleSubmit"
      >
        <!-- 第一步:目的地和日期 -->
        <div class="form-section">
          <div class="section-header">
            <h2 class="section-title">目的地与日期</h2>
          </div>

          <div class="field-grid dates-grid">
            <div>
              <a-form-item name="city" :rules="[{ required: true, message: '请输入目的地城市' }]">
                <template #label>
                  <span class="form-label">目的地城市</span>
                </template>
                <a-input
                  v-model:value="formData.city"
                  placeholder="例如：北京"
                  size="large"
                  class="custom-input"
                />
              </a-form-item>
            </div>
            <div>
              <a-form-item name="start_date" :rules="[{ required: true, message: '请选择开始日期' }]">
                <template #label>
                  <span class="form-label">开始日期</span>
                </template>
                <a-date-picker
                  v-model:value="formData.start_date"
                  size="large"
                  class="custom-input"
                  placeholder="选择开始日期"
                />
              </a-form-item>
            </div>
            <div>
              <a-form-item name="end_date" :rules="[{ required: true, message: '请选择结束日期' }]">
                <template #label>
                  <span class="form-label">结束日期</span>
                </template>
                <a-date-picker
                  v-model:value="formData.end_date"
                  size="large"
                  class="custom-input"
                  placeholder="选择结束日期"
                />
              </a-form-item>
            </div>
            <div>
              <a-form-item>
                <template #label>
                  <span class="form-label">旅行天数</span>
                </template>
                <div class="days-display-compact">
                  <span class="days-value">{{ formData.travel_days }}</span>
                  <span class="days-unit">天</span>
                </div>
              </a-form-item>
            </div>
          </div>
        </div>

        <!-- 第二步:偏好设置 -->
        <div class="form-section">
          <div class="section-header">
            <h2 class="section-title">偏好设置</h2>
          </div>

          <div class="field-grid preferences-grid">
            <div>
              <a-form-item name="transportation">
                <template #label>
                  <span class="form-label">交通方式</span>
                </template>
                <a-select v-model:value="formData.transportation" size="large" class="custom-select">
                  <a-select-option value="公共交通">公共交通</a-select-option>
                  <a-select-option value="自驾">自驾</a-select-option>
                  <a-select-option value="步行">步行</a-select-option>
                  <a-select-option value="混合">混合</a-select-option>
                </a-select>
              </a-form-item>
            </div>
            <div>
              <a-form-item name="accommodation">
                <template #label>
                  <span class="form-label">住宿偏好</span>
                </template>
                <a-select v-model:value="formData.accommodation" size="large" class="custom-select">
                  <a-select-option value="经济型酒店">经济型酒店</a-select-option>
                  <a-select-option value="舒适型酒店">舒适型酒店</a-select-option>
                  <a-select-option value="豪华酒店">豪华酒店</a-select-option>
                  <a-select-option value="民宿">民宿</a-select-option>
                </a-select>
              </a-form-item>
            </div>
            <div class="interest-field">
              <a-form-item name="preferences">
                <template #label>
                  <span id="travel-interests-label" class="form-label">旅行偏好 <span class="field-note">可多选</span></span>
                </template>
                <div class="preference-tags">
                  <a-checkbox-group
                    v-model:value="formData.preferences"
                    class="custom-checkbox-group"
                    role="group"
                    aria-labelledby="travel-interests-label"
                  >
                    <a-checkbox value="历史文化" class="preference-tag">历史文化</a-checkbox>
                    <a-checkbox value="自然风光" class="preference-tag">自然风光</a-checkbox>
                    <a-checkbox value="美食" class="preference-tag">美食</a-checkbox>
                    <a-checkbox value="购物" class="preference-tag">购物</a-checkbox>
                    <a-checkbox value="艺术" class="preference-tag">艺术</a-checkbox>
                    <a-checkbox value="休闲" class="preference-tag">休闲</a-checkbox>
                  </a-checkbox-group>
                </div>
              </a-form-item>
            </div>
          </div>
        </div>

        <!-- 第三步:额外要求 -->
        <div class="form-section">
          <div class="section-header">
            <h2 id="extra-requirements-title" class="section-title">额外要求</h2>
            <span class="field-note">选填</span>
          </div>

          <a-form-item name="free_text_input">
            <a-textarea
              v-model:value="formData.free_text_input"
              aria-labelledby="extra-requirements-title"
              placeholder="例如：想去看升旗、需要无障碍设施、对海鲜过敏"
              :rows="3"
              size="large"
              class="custom-textarea"
            />
          </a-form-item>
        </div>

        <!-- 提交按钮 -->
        <a-form-item class="planner-submit">
          <a-button
            type="primary"
            html-type="submit"
            :loading="loading"
            size="large"
            block
            class="submit-button"
          >
            <template v-if="!loading">
              <span>开始规划我的旅行 <span class="submit-arrow" aria-hidden="true">→</span></span>
            </template>
            <template v-else>
              <span>正在生成中...</span>
            </template>
          </a-button>
        </a-form-item>

        <!-- 后端实际进度，失败时保留现场供用户查看并重试 -->
        <a-form-item v-if="progressVisible">
          <div class="loading-container" :aria-busy="loading">
            <div class="progress-heading">
              <strong>旅行规划进度</strong>
              <span>已用时 {{ elapsedText }}</span>
            </div>
            <a-progress
              :percent="loadingProgress"
              :status="progressError ? 'exception' : loadingProgress === 100 ? 'success' : 'active'"
              :stroke-color="progressError ? '#ff4d4f' : '#1E5EFF'"
              :stroke-width="10"
            />
            <p class="loading-status" role="status" aria-live="polite">
              {{ loadingStatus }}
            </p>
            <p class="progress-hint">进度按实际完成阶段更新；模型生成和工具查询可能耗时较长。</p>
            <ol class="planning-steps" aria-label="规划阶段">
              <li
                v-for="(step, index) in planningSteps"
                :key="step.key"
                :class="stepState(index)"
                :aria-current="stepState(index) === 'current' ? 'step' : undefined"
              >
                <span class="step-indicator" aria-hidden="true">{{ stepState(index) === 'finished' ? '✓' : index + 1 }}</span>
                <span class="step-name">{{ step.label }}</span>
                <small>{{ stepLabel(index) }}</small>
              </li>
            </ol>
            <a-alert v-if="progressWarning" type="warning" :message="progressWarning" show-icon class="progress-alert" />
            <a-alert v-if="progressError" type="error" :message="progressError" show-icon class="progress-alert" />
            <ul class="progress-log" aria-label="最近规划动态">
              <li v-for="entry in progressLog" :key="entry.id">
                <time>{{ entry.time }}</time><span>{{ entry.message }}</span>
              </li>
            </ul>
          </div>
        </a-form-item>
      </a-form>
    </div>

    <section class="inspiration-section" aria-labelledby="destinations-title">
      <div class="section-intro">
        <div>
          <p class="eyebrow">Curated escapes</p>
          <h2 id="destinations-title">下一段旅程，从这里开始</h2>
          <p>把目的地灵感交给我们，把时间留给真正值得记住的瞬间。</p>
        </div>
        <button class="text-action" type="button" @click="scrollToPlanner">查看我的规划</button>
      </div>
      <div class="destination-grid">
        <article
          v-for="destination in destinationCards"
          :key="destination.name"
          class="destination-card"
          :style="{ '--destination-image': `url(${destination.image})`, '--destination-color': destination.color }"
        >
          <div class="destination-image"></div>
          <div class="destination-overlay"></div>
          <div class="destination-content">
            <span class="destination-meta">{{ destination.meta }}</span>
            <h3>{{ destination.name }}</h3>
            <p>{{ destination.description }}</p>
            <button type="button" class="destination-link" @click="prefillDestination(destination.name)">开始规划 <span aria-hidden="true">↗</span></button>
          </div>
        </article>
      </div>
    </section>

    <section class="booking-preview" aria-labelledby="preview-title">
      <div class="preview-copy">
        <p class="eyebrow">One thoughtful plan</p>
        <h2 id="preview-title">像拥有一位熟悉世界的旅行顾问</h2>
        <p>多智能体会把景点、天气、交通和住宿串成一条顺路的旅程。你只需要告诉我们想去哪里，以及想如何度过。</p>
        <div class="preview-points">
          <span><i aria-hidden="true">01</i> 灵感搜索</span>
          <span><i aria-hidden="true">02</i> 路线编排</span>
          <span><i aria-hidden="true">03</i> 实时校验</span>
        </div>
      </div>
      <div class="booking-ticket" aria-label="智能行程预览">
        <div class="ticket-topline"><span>HelloAgents Travel</span><span>AI PREVIEW</span></div>
        <div class="ticket-route"><strong>上海</strong><span class="route-line"><i></i><i></i><i></i></span><strong>京都</strong></div>
        <div class="ticket-details"><span>5 天 4 夜</span><span>文化 · 美食 · 慢游</span><span>已准备好规划</span></div>
        <div class="ticket-days">
          <div><small>DAY 01</small><strong>古城散步</strong><span>清水寺 · 祇园</span></div>
          <div><small>DAY 02</small><strong>山与茶</strong><span>岚山 · 抹茶体验</span></div>
        </div>
        <button type="button" class="ticket-button" @click="scrollToPlanner">生成我的行程</button>
      </div>
    </section>

    <section class="trust-section" aria-labelledby="trust-title">
      <div class="trust-heading">
        <p class="eyebrow">Travel with confidence</p>
        <h2 id="trust-title">每一步，都有人替你想好</h2>
      </div>
      <div class="trust-grid">
        <article><span class="trust-number">500+</span><strong>目的地灵感</strong><p>从城市漫游到自然远行，快速找到适合你的节奏。</p></article>
        <article><span class="trust-number">24/7</span><strong>智能规划支持</strong><p>天气、路线与预算信息一起考虑，减少临场决策。</p></article>
        <article><span class="trust-number">4.9</span><strong>旅程满意度</strong><p>每一份计划都留出呼吸感，让行程更像旅行。</p></article>
      </div>
    </section>

    <section class="testimonials-section" aria-labelledby="testimonials-title">
      <div class="section-intro compact-intro">
        <div>
          <p class="eyebrow">Traveler notes</p>
          <h2 id="testimonials-title">他们已经出发了</h2>
        </div>
        <span class="rating-mark" aria-label="评分 4.9 分">4.9 <b>★★★★★</b></span>
      </div>
      <div class="testimonial-grid">
        <article v-for="testimonial in testimonials" :key="testimonial.name" class="testimonial-card">
          <div class="quote-mark" aria-hidden="true">“</div>
          <p>{{ testimonial.quote }}</p>
          <div class="traveler"><span class="traveler-avatar">{{ testimonial.initial }}</span><div><strong>{{ testimonial.name }}</strong><small>{{ testimonial.location }}</small></div></div>
        </article>
      </div>
    </section>

    <section class="final-cta" aria-labelledby="cta-title">
      <div>
        <p class="eyebrow">Your next chapter</p>
        <h2 id="cta-title">准备好出发了吗？</h2>
        <p>从一个城市开始，让 AI 把想去的地方变成一份真正能走的计划。</p>
      </div>
      <button type="button" class="cta-button" @click="scrollToPlanner">开始规划我的旅行 <span aria-hidden="true">→</span></button>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onUnmounted, ref, reactive, watch } from 'vue'
import { useRouter } from 'vue-router'
import { message } from 'ant-design-vue'
import { generateTripPlanStream } from '@/services/api'
import { account, getPendingTrip, savePendingTrip, sessionToken, stageTrip } from '@/services/session'
import type { TripFormData, TripPlanningProgress } from '@/types'
import type { Dayjs } from 'dayjs'

const router = useRouter()
const hasPendingTrip = computed(() => Boolean(getPendingTrip()))
const loading = ref(false)
const loadingProgress = ref(0)
const loadingStatus = ref('')
const progressVisible = ref(false)
const progressError = ref('')
const progressWarning = ref('')
const currentStep = ref(0)
const elapsedSeconds = ref(0)
const elapsedText = computed(() => `${Math.floor(elapsedSeconds.value / 60)}分${elapsedSeconds.value % 60}秒`)
const progressLog = ref<{ id: number; time: string; message: string }[]>([])
const planningSteps = [
  { key: 'initializing', label: '初始化服务' },
  { key: 'attractions', label: '搜索景点' },
  { key: 'weather', label: '查询天气' },
  { key: 'hotels', label: '推荐酒店' },
  { key: 'itinerary', label: '编排行程' },
  { key: 'validating', label: '校验结果' }
]
const destinationCards = [
  { name: '圣托里尼', meta: '希腊 · 爱琴海', description: '白色屋顶、落日与海风交织的岛屿假期。', color: '#1d8cff', image: 'https://images.unsplash.com/photo-1570077188670-e3a8d69ac5ff?auto=format&fit=crop&w=1000&q=84' },
  { name: '巴厘岛', meta: '印度尼西亚 · 热带', description: '在稻田、海滩和古老寺庙之间慢下来。', color: '#f47b20', image: 'https://images.unsplash.com/photo-1537996194471-e657df975ab4?auto=format&fit=crop&w=1000&q=84' },
  { name: '京都', meta: '日本 · 古都', description: '穿过小巷与庭院，遇见四季里的温柔日常。', color: '#0f9f9a', image: 'https://images.unsplash.com/photo-1493976040374-85c8e12f0c0e?auto=format&fit=crop&w=1000&q=84' },
  { name: '阿尔卑斯', meta: '瑞士 · 山野', description: '清晨的雪线，和一条值得慢慢走完的山路。', color: '#7b61ff', image: 'https://images.unsplash.com/photo-1500530855697-b586d89ba3ee?auto=format&fit=crop&w=1000&q=84' }
]
const testimonials = [
  { name: '林晓', location: '上海 · 京都 5 日', initial: '林', quote: '我只写了想吃抹茶、少走路，最后收到的行程比自己做攻略更顺。' },
  { name: '陈默', location: '北京 · 巴厘岛 7 日', initial: '陈', quote: '天气变化时重新规划很快，酒店、路线和每天的节奏都考虑到了。' },
  { name: '周宁', location: '深圳 · 阿尔卑斯 6 日', initial: '周', quote: '第一次自驾长途旅行也没有慌，地图和景点安排让我很有安全感。' }
]
let requestController: AbortController | undefined
let elapsedTimer: ReturnType<typeof setInterval> | undefined
let logId = 0

const stepState = (index: number) => {
  if (index < currentStep.value || (loadingProgress.value === 100 && !progressWarning.value)) return 'finished'
  if (index === currentStep.value) return progressError.value || progressWarning.value ? 'interrupted' : 'current'
  return 'pending'
}
const stepLabel = (index: number) => {
  const state = stepState(index)
  if (state === 'finished') return '已完成'
  if (state === 'interrupted') return progressError.value ? '未完成' : '转备用方案'
  return state === 'current' ? '进行中' : '等待中'
}
const appendLog = (text: string) => {
  progressLog.value = [...progressLog.value, {
    id: ++logId,
    time: new Date().toLocaleTimeString('zh-CN', { hour12: false }),
    message: text
  }].slice(-8)
}
const updateProgress = (progress: TripPlanningProgress) => {
  loadingProgress.value = progress.percent
  loadingStatus.value = progress.message
  const index = planningSteps.findIndex(step => step.key === progress.stage)
  if (index >= 0) currentStep.value = index
  if (progress.status === 'warning') progressWarning.value = progress.message
  if (progress.status === 'error') progressError.value = progress.message
  appendLog(progress.message)
}
const scrollToPlanner = () => {
  document.getElementById('planner')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}
const prefillDestination = (city: string) => {
  formData.city = city
  scrollToPlanner()
}

onUnmounted(() => {
  requestController?.abort()
  clearInterval(elapsedTimer)
})

type TripFormState = Omit<TripFormData, 'start_date' | 'end_date'> & {
  start_date: Dayjs | null
  end_date: Dayjs | null
}

const formData = reactive<TripFormState>({
  city: '',
  start_date: null,
  end_date: null,
  travel_days: 1,
  transportation: '公共交通',
  accommodation: '经济型酒店',
  preferences: [],
  free_text_input: ''
})

// 监听日期变化,自动计算旅行天数
watch([() => formData.start_date, () => formData.end_date], ([start, end]) => {
  if (start && end) {
    const days = end.diff(start, 'day') + 1
    if (days > 0 && days <= 30) {
      formData.travel_days = days
    } else if (days > 30) {
      message.warning('旅行天数不能超过30天')
      formData.end_date = null
    } else {
      message.warning('结束日期不能早于开始日期')
      formData.end_date = null
    }
  }
})

const handleSubmit = async () => {
  if (loading.value) return
  const token = sessionToken()
  if (!account.value || !token) {
    message.info('登录后即可规划并自动保存行程')
    await router.push({ name: 'Login' })
    return
  }
  if (hasPendingTrip.value) {
    await router.push({ name: 'PendingResult' })
    return
  }
  if (!formData.start_date || !formData.end_date) {
    message.error('请选择日期')
    return
  }

  loading.value = true
  progressVisible.value = true
  progressError.value = ''
  progressWarning.value = ''
  currentStep.value = 0
  progressLog.value = []
  elapsedSeconds.value = 0
  loadingProgress.value = 0
  loadingStatus.value = '正在连接旅行规划服务...'
  const startedAt = Date.now()
  elapsedTimer = setInterval(() => {
    elapsedSeconds.value = Math.floor((Date.now() - startedAt) / 1000)
  }, 1000)
  const controller = new AbortController()
  requestController = controller

  try {
    const requestData: TripFormData = {
      city: formData.city,
      start_date: formData.start_date.format('YYYY-MM-DD'),
      end_date: formData.end_date.format('YYYY-MM-DD'),
      travel_days: formData.travel_days,
      transportation: formData.transportation,
      accommodation: formData.accommodation,
      preferences: formData.preferences,
      free_text_input: formData.free_text_input
    }

    const response = await generateTripPlanStream(requestData, updateProgress, controller.signal)
    if (controller.signal.aborted || token !== sessionToken()) return

    if (response.success && response.data) {
      const plan = response.data
      if (typeof plan.city !== 'string' || !plan.city.trim() ||
          typeof plan.start_date !== 'string' || typeof plan.end_date !== 'string' ||
          !Array.isArray(plan.days) || !plan.days.length) {
        throw new Error('未收到有效的旅行计划，请重新生成')
      }
      const pending = stageTrip(plan)
      if (progressWarning.value) message.warning(response.message, 8)
      loadingStatus.value = '正在保存行程...'
      let record
      try {
        record = await savePendingTrip(pending)
      } catch {
        if (!controller.signal.aborted) {
          await router.push({ name: 'PendingResult' })
        }
        return
      }
      if (!controller.signal.aborted && token === sessionToken()) {
        message.success('行程已自动保存')
        await router.push({ name: 'SavedResult', params: { id: record.id } })
      }
    } else {
      throw new Error(response.message || '生成失败')
    }
  } catch (error: unknown) {
    if (controller.signal.aborted) return
    progressError.value = error instanceof Error ? error.message : '生成旅行计划失败，请稍后重试'
    loadingStatus.value = progressError.value
    if (progressLog.value[progressLog.value.length - 1]?.message !== progressError.value) appendLog(progressError.value)
    message.error(progressError.value)
  } finally {
    clearInterval(elapsedTimer)
    loading.value = false
    requestController = undefined
  }
}
</script>

<style scoped>
.home-container { min-height: calc(100vh - 72px); padding-bottom: 80px; background: #f7f9fc; overflow: hidden; }
.hero { position: relative; padding: 76px 24px 132px; background: radial-gradient(circle at 16% 20%, rgba(255,255,255,.82), transparent 28%), radial-gradient(circle at 84% 10%, rgba(246,194,255,.58), transparent 33%), linear-gradient(120deg, #dff2ff 0%, #edf3ff 44%, #fff0f6 100%); overflow: hidden; }
.hero::before, .hero::after { content: ''; position: absolute; border-radius: 999px; filter: blur(2px); pointer-events: none; }
.hero::before { width: 360px; height: 360px; left: -120px; bottom: -210px; background: rgba(15,159,154,.18); }
.hero::after { width: 420px; height: 420px; right: -170px; top: -220px; background: rgba(244,123,32,.14); }
.hero-inner { position: relative; z-index: 1; max-width: 880px; margin: 0 auto; text-align: center; animation: rise-in .55s ease both; }
.hero-kicker { display: inline-flex; align-items: center; gap: 8px; margin-bottom: 18px; padding: 8px 13px; border: 1px solid rgba(11,132,243,.16); border-radius: 999px; background: rgba(255,255,255,.66); color: var(--color-primary-deep); font-size: 12px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; }
.hero-kicker::before { content: ''; width: 7px; height: 7px; border-radius: 50%; background: var(--color-accent); box-shadow: 0 0 0 5px rgba(244,123,32,.13); }
.hero-title { margin: 0; color: var(--color-ink); font-family: 'Space Grotesk', sans-serif; font-size: clamp(42px, 6vw, 72px); line-height: 1.02; letter-spacing: -.06em; }
.hero-title span { color: var(--color-primary); }
.hero-subtitle { max-width: 620px; margin: 20px auto 0; color: #51657d; font-size: 17px; line-height: 1.7; }
.hero-glow { position: absolute; border-radius: 50%; pointer-events: none; }
.glow-1 { width: 280px; height: 280px; top: 16px; left: 10%; background: rgba(11,132,243,.12); filter: blur(50px); }
.glow-2 { width: 260px; height: 260px; right: 12%; bottom: -120px; background: rgba(244,123,32,.12); filter: blur(45px); }
.hero-route-lines { position: absolute; inset: 0; z-index: 0; opacity: .42; pointer-events: none; }
.hero-route-lines svg { width: 100%; height: 100%; }
.hero-route-lines path { fill: none; stroke: rgba(11, 132, 243, .28); stroke-width: 1.5; stroke-dasharray: 5 10; }
.city-point { position: absolute; z-index: 1; width: 10px; height: 10px; border: 2px solid rgba(255, 255, 255, .92); border-radius: 50%; background: var(--color-accent); box-shadow: 0 0 0 6px rgba(244, 123, 32, .14), 0 6px 18px rgba(16, 35, 63, .12); pointer-events: none; }
.city-point-one { top: 25%; left: 28%; }
.city-point-two { top: 49%; left: 62%; background: var(--color-secondary); box-shadow: 0 0 0 6px rgba(15, 159, 154, .14), 0 6px 18px rgba(16, 35, 63, .12); }
.city-point-three { top: 67%; right: 18%; }
.form-card {
  position: relative;
  z-index: 2;
  width: min(1120px, calc(100% - 48px));
  margin: -76px auto 0;
  padding: clamp(22px, 4vw, 44px);
  scroll-margin-top: 88px;
  border: 1px solid rgba(255, 255, 255, .74);
  border-radius: var(--radius-lg);
  background: rgba(255, 255, 255, .76);
  -webkit-backdrop-filter: blur(18px);
  backdrop-filter: blur(18px);
  box-shadow: var(--shadow-lg);
  animation: rise-in .65s .08s ease both;
  font-family: 'DM Sans', 'PingFang SC', 'Microsoft YaHei', sans-serif;
}

.form-card :deep(.ant-form),
.form-card :deep(.ant-form label),
.form-card :deep(.ant-input),
.form-card :deep(.ant-picker-input input),
.form-card :deep(.ant-select),
.form-card :deep(.ant-btn) {
  font-family: inherit;
}

.form-section + .form-section {
  margin-top: 24px;
  padding-top: 24px;
  border-top: 1px solid var(--color-border);
}

.section-header {
  display: flex;
  align-items: baseline;
  gap: 10px;
  margin-bottom: 16px;
}

.section-title {
  margin: 0;
  color: var(--color-ink);
  font-size: clamp(19px, 2.4vw, 22px);
  font-weight: 700;
  line-height: 1.4;
}

.form-label {
  color: #344a64;
  font-size: 14px;
  font-weight: 600;
}

.field-note {
  margin-inline-start: 4px;
  color: var(--color-muted);
  font-size: 13px;
  font-weight: 400;
}

.field-grid {
  display: grid;
  gap: 16px;
}

.field-grid > div { min-width: 0; }
.dates-grid { grid-template-columns: minmax(0, 1.35fr) repeat(2, minmax(0, 1fr)) minmax(0, .65fr); }
.preferences-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.interest-field { grid-column: 1 / -1; }
.form-section :deep(.ant-form-item) { margin-bottom: 0; }
.form-section :deep(.ant-form-item-label) { padding-bottom: 6px; }

.form-card .custom-input,
.form-card .custom-textarea,
.form-card .custom-select :deep(.ant-select-selector) {
  border-radius: 12px;
  font-size: 16px;
}

.form-card .custom-input,
.form-card .custom-select,
.days-display-compact {
  width: 100%;
  min-height: 46px;
}

.form-card .custom-select :deep(.ant-select-selector) { min-height: 46px; align-items: center; }
.form-card .custom-textarea { padding: 12px; line-height: 1.6; resize: vertical; }
.form-card :deep(input::placeholder),
.form-card :deep(textarea::placeholder) { color: #62748a; }

.days-display-compact {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  border-radius: 12px;
  background: #edf8f7;
  color: #216764;
}

.days-value { font-family: 'Space Grotesk', sans-serif; font-size: 22px; font-weight: 700; }
.days-unit { font-size: 13px; font-weight: 600; }
.custom-checkbox-group { display: flex; flex-wrap: wrap; gap: 8px; }
.custom-checkbox-group :deep(.ant-checkbox-wrapper) {
  display: inline-flex;
  align-items: center;
  min-height: 44px;
  margin-inline-start: 0;
  padding: 6px 12px;
  border: 1px solid var(--color-border);
  border-radius: 999px;
  color: #344a64;
  font-size: 14px;
  transition: border-color 180ms ease, background 180ms ease;
}

.custom-checkbox-group :deep(.ant-checkbox-wrapper:not(.ant-checkbox-wrapper-disabled):hover),
.custom-checkbox-group :deep(.ant-checkbox-wrapper-checked) {
  border-color: #88b9e6;
  background: #edf6ff;
}

.custom-checkbox-group :deep(.ant-checkbox-wrapper:focus-within) {
  outline: 2px solid var(--color-primary-deep);
  outline-offset: 2px;
}

.planner-submit { margin: 24px 0 0; }
.planner-submit + :deep(.ant-form-item) { margin-top: 20px; }
.form-card .submit-button {
  height: 52px;
  border: 0;
  border-radius: 12px;
  background: #fed2a9;
  color: #542600;
  font-size: 16px;
  font-weight: 700;
  transition: background 180ms ease, box-shadow 180ms ease;
}

.form-card .submit-button:not(:disabled):hover {
  background: #ffc18c;
  color: #542600;
  box-shadow: 0 6px 16px rgba(166, 80, 21, .14);
}

.submit-arrow { margin-inline-start: 8px; }
.loading-container { padding: 22px; border: 1px solid rgba(185, 227, 223, .86); border-radius: var(--radius-md); background: rgba(241, 255, 253, .72); -webkit-backdrop-filter: blur(14px); backdrop-filter: blur(14px); }
.progress-heading {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 4px 16px;
  margin-bottom: 6px;
  color: var(--color-ink);
  font-size: 16px;
}
.progress-heading span { color: var(--color-muted); font-size: 13px; font-variant-numeric: tabular-nums; }
.loading-status { color: #087b78; font-weight: 700; }
.progress-hint { color: var(--color-muted); }
.planning-steps {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 8px;
  margin: 16px 0;
  padding: 0;
  list-style: none;
}
.planning-steps li {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 10px 4px;
  border: 1px solid #dce7f2;
  border-radius: 12px;
  background: #fff;
  color: var(--color-muted);
  text-align: center;
}
.step-indicator {
  display: grid;
  place-items: center;
  width: 26px;
  height: 26px;
  margin-bottom: 2px;
  border-radius: 50%;
  background: #edf2f8;
  font-size: 13px;
  font-weight: 700;
}
.step-name { font-weight: 600; }
.planning-steps small { font-size: 12px; }
.planning-steps .current { border-color: #98c6f4; background: #edf6ff; color: var(--color-primary-deep); }
.current .step-indicator { background: var(--color-primary-deep); color: #fff; }
.planning-steps .finished { color: #216764; }
.finished .step-indicator { background: #e0f5ed; }
.planning-steps .interrupted { border-color: #f1c99f; background: #fff8ee; color: #874914; }
.interrupted .step-indicator { background: #fce9d5; }
.progress-alert { margin-top: 12px; border-radius: 12px; }
.progress-log {
  display: grid;
  gap: 6px;
  margin: 16px 0 0;
  padding: 12px 0 0;
  border-top: 1px solid #d6e9f5;
  color: var(--color-muted);
  font-size: 13px;
  list-style: none;
}
.progress-log li { display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: 10px; }
.progress-log time { font-variant-numeric: tabular-nums; }
@keyframes rise-in { from { opacity: 0; transform: translateY(16px); } to { opacity: 1; transform: translateY(0); } }
@media (max-width: 768px) {
  .hero { padding: 54px 16px 112px; }
  .hero-title { font-size: 42px; }
  .hero-subtitle { font-size: 15px; }
  .form-card { width: calc(100% - 32px); margin-top: -66px; border-radius: 20px; }
  .dates-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .dates-grid > :first-child { grid-column: 1 / -1; }
  .planning-steps { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}

@media (max-width: 420px) {
  .form-card { padding: 20px 16px; }
  .dates-grid { grid-template-columns: minmax(0, 1fr); }
  .preferences-grid { gap: 12px; }
  .loading-container { padding: 14px; }
  .planning-steps { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (prefers-reduced-motion: reduce) { .hero-inner, .form-card { animation: none; } }

.inspiration-section, .booking-preview, .trust-section, .testimonials-section, .final-cta { max-width: 1120px; margin: 0 auto; }
.inspiration-section { padding: 112px 0 72px; }
.section-intro { display: flex; align-items: end; justify-content: space-between; gap: 24px; margin-bottom: 26px; }
.section-intro h2, .preview-copy h2, .trust-heading h2, .final-cta h2 { margin: 6px 0 0; color: var(--color-ink); font-family: 'Space Grotesk', sans-serif; font-size: clamp(28px, 3.4vw, 44px); line-height: 1.08; letter-spacing: -.05em; }
.section-intro p:not(.eyebrow), .preview-copy > p:not(.eyebrow), .final-cta p:not(.eyebrow) { max-width: 520px; margin: 12px 0 0; color: #60748b; line-height: 1.7; }
.eyebrow { margin: 0; color: var(--color-secondary); font-size: 12px; font-weight: 800; letter-spacing: .14em; text-transform: uppercase; }
.text-action { min-height: 44px; padding: 10px 15px; border: 1px solid #cfe0ef; border-radius: 12px; background: #fff; color: var(--color-primary-deep); cursor: pointer; font-weight: 700; transition: background 180ms ease, border-color 180ms ease, transform 180ms ease; }
.text-action:hover { border-color: #8cc8f8; background: #f4faff; transform: translateY(-1px); }
.destination-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px; }
.destination-card { position: relative; min-height: 360px; overflow: hidden; border-radius: 20px; background: var(--destination-color); box-shadow: 0 14px 32px rgba(16,35,63,.12); }
.destination-image, .destination-overlay { position: absolute; inset: 0; }
.destination-image { background-image: var(--destination-image); background-position: center; background-size: cover; transition: transform 500ms cubic-bezier(.2,.8,.2,1); }
.destination-overlay { background: linear-gradient(180deg, rgba(8,21,38,.05) 20%, rgba(8,21,38,.82) 100%); }
.destination-card:hover .destination-image { transform: scale(1.06); }
.destination-content { position: absolute; right: 20px; bottom: 20px; left: 20px; color: #fff; }
.destination-meta { color: rgba(255,255,255,.78); font-size: 12px; font-weight: 700; letter-spacing: .05em; }
.destination-content h3 { margin: 8px 0 7px; font-family: 'Space Grotesk', sans-serif; font-size: 28px; letter-spacing: -.04em; }
.destination-content p { margin: 0 0 16px; color: rgba(255,255,255,.82); font-size: 13px; line-height: 1.55; }
.destination-link { padding: 0; border: 0; background: transparent; color: #fff; cursor: pointer; font-weight: 700; }
.destination-link span { display: inline-block; margin-left: 6px; transition: transform 180ms ease; }
.destination-link:hover span { transform: translate(3px, -3px); }
.booking-preview { display: grid; grid-template-columns: minmax(0, .9fr) minmax(360px, .8fr); align-items: center; gap: 72px; padding: 74px 0; }
.preview-copy { padding-left: 16px; }
.preview-points { display: flex; flex-wrap: wrap; gap: 16px; margin-top: 28px; color: #38516c; font-size: 13px; font-weight: 700; }
.preview-points span { display: inline-flex; align-items: center; gap: 8px; }
.preview-points i { display: grid; width: 28px; height: 28px; place-items: center; border-radius: 9px; background: #eaf5ff; color: var(--color-primary); font-style: normal; font-size: 10px; }
.booking-ticket { position: relative; overflow: hidden; padding: 25px; border-radius: 24px; background: linear-gradient(145deg, #122945, #0f6f7b); color: #fff; box-shadow: 0 24px 44px rgba(15,111,123,.22); }
.booking-ticket::after { content: ''; position: absolute; width: 220px; height: 220px; right: -80px; bottom: -110px; border-radius: 50%; background: rgba(244,123,32,.35); filter: blur(5px); }
.ticket-topline, .ticket-details { display: flex; justify-content: space-between; gap: 12px; color: rgba(255,255,255,.68); font-size: 11px; letter-spacing: .08em; text-transform: uppercase; }
.ticket-route { display: flex; align-items: center; gap: 18px; margin: 36px 0 18px; font-family: 'Space Grotesk', sans-serif; font-size: 33px; letter-spacing: -.05em; }
.route-line { display: inline-flex; flex: 1; align-items: center; gap: 5px; }
.route-line::before, .route-line::after { content: ''; flex: 1; height: 1px; background: rgba(255,255,255,.46); }
.route-line i { width: 4px; height: 4px; border-radius: 50%; background: #f9af63; }
.ticket-details { padding-bottom: 22px; border-bottom: 1px dashed rgba(255,255,255,.3); color: rgba(255,255,255,.78); letter-spacing: 0; text-transform: none; }
.ticket-days { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin: 21px 0; }
.ticket-days div { padding: 14px; border: 1px solid rgba(255,255,255,.14); border-radius: 14px; background: rgba(255,255,255,.08); }
.ticket-days small, .ticket-days span { display: block; color: rgba(255,255,255,.62); font-size: 11px; }
.ticket-days strong { display: block; margin: 8px 0 4px; font-size: 15px; }
.ticket-button { position: relative; z-index: 1; width: 100%; min-height: 46px; border: 0; border-radius: 12px; background: #f47b20; color: #fff; cursor: pointer; font-weight: 800; transition: filter 180ms ease, transform 180ms ease; }
.ticket-button:hover, .cta-button:hover { filter: brightness(1.06); transform: translateY(-2px); }
.trust-section { padding: 64px 0; border-top: 1px solid #e1ebf4; }
.trust-heading { margin-bottom: 28px; }
.trust-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }
.trust-grid article { padding: 25px; border: 1px solid #e1ebf4; border-radius: 18px; background: rgba(255,255,255,.74); }
.trust-number { display: block; margin-bottom: 18px; color: var(--color-primary); font-family: 'Space Grotesk', sans-serif; font-size: 35px; font-weight: 700; letter-spacing: -.05em; }
.trust-grid strong { font-size: 16px; }
.trust-grid p { margin: 9px 0 0; color: #60748b; font-size: 13px; line-height: 1.65; }
.testimonials-section { padding: 70px 0 80px; }
.compact-intro { align-items: center; }
.rating-mark { color: #d47513; font-family: 'Space Grotesk', sans-serif; font-size: 22px; font-weight: 700; white-space: nowrap; }
.rating-mark b { display: block; margin-top: 4px; color: #f4a340; font-size: 12px; letter-spacing: 2px; }
.testimonial-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }
.testimonial-card { min-height: 250px; padding: 24px; border: 1px solid #e1ebf4; border-radius: 18px; background: #fff; box-shadow: 0 8px 22px rgba(16,35,63,.05); }
.quote-mark { height: 24px; color: var(--color-accent); font-family: Georgia, serif; font-size: 42px; line-height: .8; }
.testimonial-card > p { min-height: 76px; margin: 13px 0 24px; color: #425a73; font-size: 14px; line-height: 1.7; }
.traveler { display: flex; align-items: center; gap: 10px; }
.traveler-avatar { display: grid; width: 38px; height: 38px; place-items: center; border-radius: 50%; background: linear-gradient(145deg, #d8f0ff, #ffd8c2); color: var(--color-primary-deep); font-weight: 800; }
.traveler strong, .traveler small { display: block; }
.traveler small { margin-top: 3px; color: #8193a6; font-size: 11px; }
.final-cta { display: flex; align-items: center; justify-content: space-between; gap: 28px; margin-bottom: 64px; padding: 44px 48px; border-radius: 24px; background: linear-gradient(115deg, #dff2ff, #fceeff 52%, #fff0d8); }
.final-cta p:not(.eyebrow) { margin-bottom: 0; }
.cta-button { flex-shrink: 0; min-height: 52px; padding: 14px 20px; border: 0; border-radius: 14px; background: var(--color-accent); color: #fff; cursor: pointer; font-weight: 800; box-shadow: 0 10px 20px rgba(244,123,32,.2); transition: filter 180ms ease, transform 180ms ease; }
@media (max-width: 1180px) { .inspiration-section, .booking-preview, .trust-section, .testimonials-section, .final-cta { margin-right: 24px; margin-left: 24px; } }
@media (max-width: 900px) { .destination-grid { grid-template-columns: repeat(2, 1fr); } .booking-preview { grid-template-columns: 1fr; gap: 36px; } }
@media (max-width: 640px) { .inspiration-section { padding-top: 80px; } .section-intro, .compact-intro, .final-cta { align-items: flex-start; flex-direction: column; } .destination-grid, .trust-grid, .testimonial-grid { grid-template-columns: 1fr; } .destination-card { min-height: 300px; } .booking-preview { padding: 54px 0; } .preview-copy { padding-left: 0; } .booking-ticket { min-width: 0; padding: 20px; } .ticket-route { gap: 10px; font-size: 27px; } .ticket-days { gap: 8px; } .final-cta { margin-bottom: 40px; padding: 30px 24px; } }
@media (prefers-reduced-motion: reduce) { .destination-image, .text-action, .ticket-button, .cta-button, .destination-link span { transition: none; } }
</style>
