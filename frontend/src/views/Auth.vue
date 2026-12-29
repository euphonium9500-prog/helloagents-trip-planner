<template>
  <section class="auth-page" aria-labelledby="auth-title">
    <div class="auth-card">
      <figure class="auth-destination">
        <div
          class="destination-carousel"
          tabindex="0"
          aria-label="目的地图片轮播"
          @mouseenter="pauseCarousel"
          @mouseleave="resumeCarousel"
          @focusin="pauseCarousel"
          @focusout="resumeCarousel"
        >
          <div
            v-for="(destination, index) in destinations"
            :key="destination.name"
            class="destination-slide"
            :class="{ active: index === activeDestination }"
            :aria-hidden="index !== activeDestination"
          >
            <img :src="destination.image" :alt="destination.name" width="1000" height="1250" />
            <figcaption>{{ destination.name }}</figcaption>
          </div>
          <button class="carousel-control previous" type="button" aria-label="上一张目的地图片" @click="showPreviousDestination">‹</button>
          <button class="carousel-control next" type="button" aria-label="下一张目的地图片" @click="showNextDestination">›</button>
          <div class="carousel-dots" role="tablist" aria-label="选择目的地图片">
            <button
              v-for="(destination, index) in destinations"
              :key="destination.name + '-dot'"
              class="carousel-dot"
              :class="{ active: index === activeDestination }"
              type="button"
              role="tab"
              :aria-label="destination.name"
              :aria-selected="index === activeDestination"
              @click="showDestination(index)"
            />
          </div>
        </div>
      </figure>
      <div class="auth-panel">
        <h1 id="auth-title">{{ registering ? '注册账号' : '登录' }}</h1>
        <p class="auth-description">
          {{ registering ? '创建账号，开始规划并保存你的旅行。' : '登录后即可规划新旅程，查看已保存的行程。' }}
        </p>
        <a-alert v-if="error" type="error" :message="error" show-icon class="error" />
        <a-form layout="vertical" :model="credentials" size="large" @finish="submit">
          <a-form-item label="用户名" name="username" :rules="[{ required: true, message: '请输入用户名' }]">
            <a-input v-model:value="credentials.username" autocomplete="username" :disabled="busy" :aria-describedby="registering ? 'registration-hint' : undefined" />
          </a-form-item>
          <a-form-item label="密码" name="password" :rules="[{ required: true, message: '请输入密码' }]">
            <a-input-password
              v-model:value="credentials.password" :disabled="busy"
              :autocomplete="registering ? 'new-password' : 'current-password'"
              :aria-describedby="registering ? 'registration-hint' : undefined"
            />
          </a-form-item>
          <p v-if="registering" id="registration-hint" class="registration-hint">用户名使用 3–32 位字母、数字或下划线，密码使用 8–128 位字符。</p>
          <a-button class="auth-submit" type="primary" html-type="submit" :loading="busy" block>
            {{ registering ? '注册' : '登录' }}
          </a-button>
        </a-form>
        <div class="auth-switch">
          <span>{{ registering ? '已有账号？' : '还没有账号？' }}</span>
          <button class="auth-switch-button" type="button" :disabled="busy" @click="toggleMode">
            {{ registering ? '去登录' : '去注册' }}
          </button>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { onMounted, onUnmounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { message } from 'ant-design-vue'
import { apiError, getPendingTrip, registerAccount, signIn } from '@/services/session'

const router = useRouter()
const route = useRoute()
const credentials = reactive({ username: '', password: '' })
const registering = ref(false)
const busy = ref(false)
const error = ref('')
const destinations = [
  { name: '京都 · 日本', image: '/destinations/kyoto.jpg' },
  { name: '圣托里尼 · 希腊', image: '/destinations/santorini.jpg' },
  { name: '巴厘岛 · 印度尼西亚', image: '/destinations/bali.jpg' },
  { name: '阿尔卑斯 · 瑞士', image: '/destinations/alps.jpg' }
]
const activeDestination = ref(0)
let carouselTimer: ReturnType<typeof setInterval> | undefined

function toggleMode() {
  registering.value = !registering.value
  credentials.password = ''
  error.value = ''
}

function showDestination(index: number) {
  activeDestination.value = index
}

function showNextDestination() {
  activeDestination.value = (activeDestination.value + 1) % destinations.length
}

function showPreviousDestination() {
  activeDestination.value = (activeDestination.value - 1 + destinations.length) % destinations.length
}

function pauseCarousel() {
  clearInterval(carouselTimer)
  carouselTimer = undefined
}

function resumeCarousel() {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || carouselTimer) return
  carouselTimer = setInterval(showNextDestination, 5000)
}

onMounted(resumeCarousel)
onUnmounted(pauseCarousel)

async function submit() {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    if (registering.value) {
      await registerAccount(credentials)
      toggleMode()
      message.success('注册成功，请登录')
      return
    }
    await signIn(credentials)
    credentials.password = ''
    const next = route.query.next
    if (typeof next === 'string' && /^\/(?![/\\])/.test(next)) {
      const destination = router.resolve(next)
      if (destination.meta.requiresAuth && (destination.name !== 'PendingResult' || getPendingTrip())) {
        await router.replace(destination.fullPath)
        return
      }
    }
    await router.replace(getPendingTrip() ? { name: 'PendingResult' } : { name: 'Home' })
  } catch (cause) {
    error.value = apiError(cause, '无法连接账号服务，请稍后重试')
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
.auth-page {
  position: relative;
  isolation: isolate;
  overflow: hidden;
  display: grid;
  place-items: center;
  min-height: max(600px, calc(100dvh - 150px));
  padding: clamp(24px, 6vw, 72px) 20px;
  background:
    radial-gradient(ellipse at 8% 20%, #d8efff, transparent 55%),
    radial-gradient(ellipse at 92% 16%, #f3e7ff, transparent 52%),
    radial-gradient(ellipse at 85% 90%, #ffe7d1, transparent 54%);
}

.auth-page::before, .auth-page::after { content: ''; position: absolute; z-index: -1; border-radius: 50%; pointer-events: none; filter: blur(14px); }
.auth-page::before { width: 460px; height: 460px; top: -170px; left: -110px; background: rgba(11, 132, 243, .12); }
.auth-page::after { width: 380px; height: 380px; right: -100px; bottom: -150px; background: rgba(244, 123, 32, .12); }

.auth-card {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1.16fr);
  width: min(100%, 900px);
  padding: 8px;
  border: 1px solid #fff;
  border-radius: var(--radius-lg);
  background: rgba(255, 255, 255, .74);
  -webkit-backdrop-filter: blur(18px);
  backdrop-filter: blur(18px);
  box-shadow: var(--shadow-lg);
}

.auth-destination {
  position: relative;
  min-height: 440px;
  margin: 0;
  overflow: hidden;
  border-radius: var(--radius-md);
  background: linear-gradient(150deg, #23749a, #174868 62%, #152a3b);
}

.destination-carousel,
.destination-slide {
  position: absolute;
  inset: 0;
}

.destination-slide {
  opacity: 0;
  visibility: hidden;
  transition: opacity 600ms ease, visibility 600ms ease;
}

.destination-slide.active {
  opacity: 1;
  visibility: visible;
}

.destination-slide img {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center;
}

.destination-slide figcaption {
  position: absolute;
  inset: auto 0 0;
  padding: 48px 24px 22px;
  background: linear-gradient(transparent, rgba(9, 24, 40, .84));
  color: #fff;
  font-size: 15px;
  font-weight: 600;
}

.carousel-control {
  position: absolute;
  z-index: 3;
  top: 50%;
  display: grid;
  width: 36px;
  height: 36px;
  place-items: center;
  border: 1px solid rgba(255, 255, 255, .48);
  border-radius: 50%;
  background: rgba(9, 24, 40, .28);
  color: #fff;
  cursor: pointer;
  font-size: 25px;
  line-height: 1;
  opacity: 0;
  transform: translateY(-50%);
  transition: opacity 180ms ease, background 180ms ease;
}

.destination-carousel:hover .carousel-control,
.destination-carousel:focus-within .carousel-control { opacity: 1; }
.carousel-control:hover { background: rgba(9, 24, 40, .62); }
.carousel-control.previous { left: 14px; }
.carousel-control.next { right: 14px; }
.carousel-dots {
  position: absolute;
  z-index: 3;
  right: 20px;
  bottom: 22px;
  display: flex;
  gap: 6px;
}
.carousel-dot {
  width: 7px;
  height: 7px;
  padding: 0;
  border: 0;
  border-radius: 999px;
  background: rgba(255, 255, 255, .52);
  cursor: pointer;
  transition: width 180ms ease, background 180ms ease;
}
.carousel-dot.active { width: 20px; background: #fff; }

.auth-panel {
  align-self: center;
  min-width: 0;
  padding: clamp(24px, 5vw, 56px);
}

.auth-panel h1 {
  margin: 0;
  color: var(--color-ink);
  font-size: clamp(30px, 5vw, 42px);
  font-weight: 700;
  line-height: 1.15;
}

.auth-description {
  margin: 12px 0 28px;
  color: var(--color-muted);
  font-size: 15px;
  line-height: 1.65;
}

.auth-panel :deep(.ant-form),
.auth-panel :deep(.ant-input),
.auth-panel :deep(.ant-btn) {
  font-family: inherit;
}

.auth-panel :deep(.ant-form-item-label > label) {
  color: var(--color-ink);
  font-weight: 600;
}

.auth-panel :deep(.ant-form-item-control-input-content > .ant-input),
.auth-panel :deep(.ant-input-affix-wrapper) {
  min-height: 48px;
  border-radius: 12px;
  background: rgba(255, 255, 255, .84);
}

.auth-panel :deep(.ant-input-affix-wrapper .ant-input) {
  font-size: 16px;
}

.registration-hint {
  margin: -8px 0 18px;
  color: var(--color-muted);
  font-size: 13px;
  line-height: 1.65;
}

.auth-panel .auth-submit {
  min-height: 48px;
  border: 0;
  border-radius: 12px;
  background: #fed2a9;
  color: #542600;
  font-size: 16px;
  font-weight: 700;
  box-shadow: none;
}

.auth-panel .auth-submit:not(:disabled):hover {
  background: #ffc18c;
  color: #542600;
}

.auth-switch {
  display: flex;
  justify-content: center;
  align-items: center;
  flex-wrap: wrap;
  gap: 2px 4px;
  margin-top: 14px;
  color: var(--color-muted);
  font-size: 14px;
}

.auth-switch-button {
  min-height: 44px;
  padding: 0 8px;
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: var(--color-primary-deep);
  font-weight: 700;
  cursor: pointer;
}

.auth-switch-button:hover:enabled { background: #edf6ff; }
.auth-switch-button:disabled { opacity: .6; cursor: default; }

.error {
  margin-bottom: 16px;
  border-radius: 12px;
  overflow-wrap: anywhere;
}

@media (max-width: 620px) {
  .auth-page { min-height: auto; padding: 32px 16px; }
  .auth-card { grid-template-columns: minmax(0, 1fr); max-width: 440px; }
  .auth-destination { min-height: 140px; }
  .auth-destination figcaption { padding: 30px 16px 12px; }
}

@media (prefers-reduced-motion: reduce) {
  .destination-slide, .carousel-control, .carousel-dot { transition: none; }
}
</style>
