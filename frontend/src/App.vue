<template>
  <div id="app">
    <!-- 携程风格顶栏: 白底 + 蓝色Logo -->
    <header class="site-header">
      <div class="header-inner">
        <div class="logo" @click="$router.push('/')">
          <span class="logo-icon" aria-hidden="true"></span>
          <span class="logo-text">TripWeaver</span>
        </div>
        <nav class="header-nav">
          <router-link class="nav-item" to="/">行程规划</router-link>
          <template v-if="account">
            <router-link class="nav-item" :to="{ name: 'History' }">历史行程</router-link>
            <button class="nav-item logout-button" type="button" @click="logout">退出（{{ account.username }}）</button>
          </template>
          <router-link v-else class="nav-item" :to="{ name: 'Login' }">登录 / 注册</router-link>
        </nav>
      </div>
    </header>

    <main class="site-main">
      <router-view :key="$route.path" />
    </main>

    <footer class="site-footer">
      TripWeaver ©2027 · 融合上下文协议的智能旅行规划Agent设计与实现
    </footer>
  </div>
</template>

<script setup lang="ts">
import { watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { account, signOut } from '@/services/session'

const route = useRoute()
const router = useRouter()
let loggingOut = false

async function logout() {
  loggingOut = true
  signOut()
  await router.replace({ name: 'Login' })
  loggingOut = false
}

watch(account, (user) => {
  if (!user && !loggingOut && route.meta.requiresAuth) {
    void router.replace({ name: 'Login', query: { next: route.fullPath } })
  }
})
</script>

<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');

:root {
  --color-primary: #0b84f3;
  --color-primary-deep: #075ec4;
  --color-secondary: #0f9f9a;
  --color-accent: #f47b20;
  --color-ink: #10233f;
  --color-muted: #5f7188;
  --color-background: #f7f9fc;
  --color-card: #ffffff;
  --color-border: #dce7f2;
  --shadow-sm: 0 1px 2px rgba(16, 35, 63, 0.06);
  --shadow-md: 0 14px 35px rgba(16, 35, 63, 0.10);
  --shadow-lg: 0 24px 60px rgba(16, 35, 63, 0.14);
  --radius-sm: 10px;
  --radius-md: 16px;
  --radius-lg: 24px;
}

* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: var(--color-background); }
body { font-family: 'DM Sans', -apple-system, BlinkMacSystemFont, 'PingFang SC', 'Microsoft YaHei', sans-serif; color: var(--color-ink); }
button, input, textarea { font: inherit; }

#app { min-height: 100vh; display: flex; flex-direction: column; background: var(--color-background); }

.site-header {
  position: sticky;
  top: 0;
  z-index: 100;
  background: rgba(255, 255, 255, 0.84);
  border-bottom: 1px solid rgba(220, 231, 242, 0.82);
  backdrop-filter: blur(18px);
}

.header-inner { max-width: 1240px; height: 72px; margin: 0 auto; padding: 0 28px; display: flex; align-items: center; justify-content: space-between; }
.logo { display: inline-flex; align-items: center; gap: 11px; cursor: pointer; user-select: none; }
.logo-icon { width: 34px; height: 34px; position: relative; display: grid; place-items: center; border-radius: 12px; background: linear-gradient(145deg, #0b84f3, #0f9f9a); box-shadow: 0 8px 18px rgba(11, 132, 243, 0.24); }
.logo-icon::before { content: ''; width: 14px; height: 14px; border: 2px solid white; border-radius: 50%; }
.logo-icon::after { content: ''; position: absolute; width: 5px; height: 5px; border-radius: 50%; background: white; }
.logo-text { font-family: 'Space Grotesk', sans-serif; font-size: 20px; font-weight: 700; letter-spacing: -0.04em; color: var(--color-ink); }
.logo-text em { font-style: normal; color: var(--color-primary); }
.header-nav { display: flex; align-items: center; gap: 10px; }
.nav-item {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 44px;
  padding: 8px 14px;
  border: 0;
  border-radius: 12px;
  background: transparent;
  color: var(--color-muted);
  font-family: inherit;
  font-size: 14px;
  font-weight: 600;
  line-height: 1.4;
  text-decoration: none;
  white-space: nowrap;
  cursor: pointer;
  transition: color 180ms ease, background 180ms ease;
}
.nav-item:hover,
.nav-item.router-link-exact-active { color: var(--color-primary-deep); background: #edf6ff; text-decoration: none; }
.logout-button { max-width: 180px; display: block; overflow: hidden; text-overflow: ellipsis; }
.site-main { flex: 1; }
.site-footer { padding: 28px 20px 34px; color: #8292a8; text-align: center; font-size: 12px; }

*:focus-visible { outline: 3px solid rgba(11, 132, 243, 0.36); outline-offset: 2px; }
::-webkit-scrollbar { width: 9px; }
::-webkit-scrollbar-thumb { background: #c8d8e8; border-radius: 999px; }
::-webkit-scrollbar-track { background: transparent; }

@media (max-width: 768px) {
  .header-inner { height: 64px; padding: 0 16px; }
  .logo-text { font-size: 17px; }
  .header-nav { gap: 2px; }
  .nav-item { padding-inline: 9px; font-size: 13px; }
}

@media (max-width: 540px) {
  .header-inner { height: auto; min-height: 64px; flex-wrap: wrap; gap: 4px 12px; padding-block: 8px; }
  .header-nav { max-width: 100%; flex-wrap: wrap; }
  .logout-button { max-width: 142px; }
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { scroll-behavior: auto !important; transition-duration: 0.01ms !important; animation-duration: 0.01ms !important; }
}
</style>
