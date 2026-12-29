<template>
  <section class="history-page">
    <a-card title="历史行程">
      <template #extra>
        <router-link to="/">规划新行程</router-link>
      </template>
      <a-alert v-if="error" :message="error" type="error" show-icon>
        <template #action>
          <a-button size="small" @click="load">重试</a-button>
        </template>
      </a-alert>
      <a-spin v-else :spinning="loading">
        <a-list :data-source="trips" :locale="{ emptyText: '暂无已保存行程' }" item-layout="horizontal">
          <template #renderItem="{ item }">
            <a-list-item>
              <template #actions>
                <router-link :to="{ name: 'SavedResult', params: { id: item.id } }">查看行程</router-link>
              </template>
              <a-list-item-meta :description="`${item.start_date} 至 ${item.end_date} · 更新于 ${formatTime(item.updated_at)}`">
                <template #title>{{ item.city }}</template>
              </a-list-item-meta>
            </a-list-item>
          </template>
        </a-list>
      </a-spin>
    </a-card>
  </section>
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { apiError, listTrips, type TripSummary } from '@/services/session'

const trips = ref<TripSummary[]>([])
const loading = ref(true)
const error = ref('')
const controller = new AbortController()

function formatTime(value: string) {
  return new Date(value).toLocaleString('zh-CN', { hour12: false })
}

async function load() {
  error.value = ''
  loading.value = true
  try {
    trips.value = await listTrips(controller.signal)
  } catch (cause) {
    if (!controller.signal.aborted) error.value = apiError(cause, '历史行程加载失败，请重试')
  } finally {
    loading.value = false
  }
}

onMounted(load)
onBeforeUnmount(() => controller.abort())
</script>

<style scoped>
.history-page {
  position: relative;
  isolation: isolate;
  overflow: hidden;
  max-width: 900px;
  margin: 32px auto;
  padding: 0 16px;
}

.history-page::before, .history-page::after { content: ''; position: fixed; z-index: -1; width: 340px; height: 340px; border-radius: 50%; pointer-events: none; filter: blur(14px); }
.history-page::before { top: 12%; right: 4%; background: rgba(11, 132, 243, .10); }
.history-page::after { bottom: 8%; left: 5%; background: rgba(15, 159, 154, .08); }
.history-page :deep(.ant-card) { border: 1px solid rgba(255, 255, 255, .78); border-radius: 18px; background: rgba(255, 255, 255, .78); box-shadow: 0 18px 42px rgba(16, 35, 63, .08); -webkit-backdrop-filter: blur(16px); backdrop-filter: blur(16px); }
.history-page :deep(.ant-card-head) { background: rgba(255, 255, 255, .52); border-bottom-color: rgba(220, 231, 242, .78); }
</style>
