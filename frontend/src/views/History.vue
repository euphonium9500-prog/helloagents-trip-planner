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
  max-width: 900px;
  margin: 32px auto;
  padding: 0 16px;
}
</style>
