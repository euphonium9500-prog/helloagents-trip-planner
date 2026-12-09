<template>
  <section class="auth-page">
    <a-card :title="registering ? '注册账号' : '登录'">
      <a-alert v-if="error" type="error" :message="error" show-icon class="error" />
      <a-form layout="vertical" :model="credentials" @finish="submit">
        <a-form-item label="用户名" name="username" :rules="[{ required: true, message: '请输入用户名' }]">
          <a-input v-model:value="credentials.username" autocomplete="username" :disabled="busy" />
        </a-form-item>
        <a-form-item label="密码" name="password" :rules="[{ required: true, message: '请输入密码' }]">
          <a-input-password
            v-model:value="credentials.password" :disabled="busy"
            :autocomplete="registering ? 'new-password' : 'current-password'"
          />
        </a-form-item>
        <p v-if="registering">用户名使用 3–32 位字母、数字或下划线，密码使用 8–128 位字符。</p>
        <a-button type="primary" html-type="submit" :loading="busy" block>
          {{ registering ? '注册' : '登录' }}
        </a-button>
      </a-form>
      <a-button type="link" :disabled="busy" @click="toggleMode">
        {{ registering ? '已有账号，去登录' : '没有账号，去注册' }}
      </a-button>
    </a-card>
  </section>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { message } from 'ant-design-vue'
import { apiError, getPendingTrip, registerAccount, signIn } from '@/services/session'

const router = useRouter()
const route = useRoute()
const credentials = reactive({ username: '', password: '' })
const registering = ref(false)
const busy = ref(false)
const error = ref('')

function toggleMode() {
  registering.value = !registering.value
  credentials.password = ''
  error.value = ''
}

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
  width: min(100% - 32px, 420px);
  margin: 48px auto;
}
.auth-page p {
  color: var(--ctrip-sub);
}
.error {
  margin-bottom: 16px;
}
</style>
