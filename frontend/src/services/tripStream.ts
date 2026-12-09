import type { TripPlanningProgress, TripPlanResponse } from '../types/index'

/** 读取 POST 返回的 SSE，兼容跨网络分片的 UTF-8 字符和事件。 */
export async function readTripPlanStream(
  body: ReadableStream<Uint8Array>,
  onProgress: (progress: TripPlanningProgress) => void
): Promise<TripPlanResponse> {
  const reader = body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  try {
    while (true) {
      const { done, value } = await reader.read()
      buffer += done ? decoder.decode() : decoder.decode(value, { stream: true })
      // SSE 的分隔符可能刚好跨两个网络包。
      let separator: RegExpExecArray | null
      while ((separator = /\r?\n\r?\n/.exec(buffer))) {
        const block = buffer.slice(0, separator.index)
        buffer = buffer.slice(separator.index + separator[0].length)
        let event = ''
        const data: string[] = []
        for (const line of block.split(/\r?\n/)) {
          if (line.startsWith('event:')) event = line.slice(6).trim()
          if (line.startsWith('data:')) data.push(line.slice(5).trimStart())
        }
        if (!data.length || !['progress', 'result', 'error'].includes(event)) continue
        const payload = JSON.parse(data.join('\n'))
        if (event === 'progress') onProgress(payload)
        if (event === 'error') {
          onProgress(payload)
          throw new Error(payload.message || '生成旅行计划失败，请重试')
        }
        if (event === 'result') {
          if (!payload.success || !payload.data) {
            throw new Error(payload.message || '未收到有效的旅行计划')
          }
          return payload
        }
      }
      if (done) throw new Error('进度连接已中断，请重新生成旅行计划')
    }
  } finally {
    await reader.cancel().catch(() => {})
    reader.releaseLock()
  }
}
