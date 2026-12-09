import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import Antd from 'ant-design-vue'
import 'ant-design-vue/dist/reset.css'
import App from './App.vue'
import Home from './views/Home.vue'
import Result from './views/Result.vue'
import Auth from './views/Auth.vue'
import History from './views/History.vue'
import { account, restoreSession, sessionToken } from './services/session'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'Home',
      component: Home
    },
    {
      path: '/result',
      name: 'Result',
      component: Result
    },
    { path: '/login', name: 'Login', component: Auth },
    { path: '/trips', name: 'History', component: History, meta: { requiresAuth: true } },
    { path: '/trips/:id', name: 'SavedResult', component: Result, meta: { requiresAuth: true } },
    { path: '/result/pending', name: 'PendingResult', component: Result, meta: { requiresAuth: true } }
  ]
})

router.beforeEach(async (to) => {
  if (sessionToken() && !account.value) {
    try {
      await restoreSession()
    } catch {
      // The login form is still available if the account could not be restored.
    }
  }
  if (to.meta.requiresAuth && !account.value) {
    return { name: 'Login', query: { next: to.fullPath } }
  }
})

const app = createApp(App)

app.use(router)
app.use(Antd)

app.mount('#app')

