import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import test from 'node:test'
import ts from 'typescript'

// 使用项目已有的 TypeScript 编译器运行独立流解析器，无需额外测试依赖。
const source = await readFile(new URL('../src/services/tripStream.ts', import.meta.url), 'utf8')
const compiled = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.ES2022 } }).outputText
const { readTripPlanStream } = await import(`data:text/javascript;base64,${Buffer.from(compiled).toString('base64')}`)
const encoder = new TextEncoder()
const progress = { stage: 'attractions', percent: 10, message: '正在搜索北京景点', status: 'running' }
const result = { success: true, message: '完成', data: { city: '北京' } }
const frame = (event, data) => `event: ${event}\r\ndata: ${JSON.stringify(data)}\r\n\r\n`
const stream = text => new ReadableStream({ start(controller) {
  // 单字节分片刻意拆开汉字、CRLF 和事件分隔符。
  for (const byte of encoder.encode(text)) controller.enqueue(new Uint8Array([byte]))
  controller.close()
} })

test('接收跨分片的中文进度、心跳和最终结果', async () => {
  const events = []
  const response = await readTripPlanStream(stream(
    ': heartbeat\r\n\r\n' + frame('progress', progress) + frame('result', result)
  ), value => events.push(value))
  assert.deepEqual(events, [progress])
  assert.deepEqual(response, result)
})

test('结果未返回就断开时必须报错，保留已收到的进度', async () => {
  const events = []
  await assert.rejects(readTripPlanStream(stream(frame('progress', progress)), value => events.push(value)), /连接已中断/)
  assert.deepEqual(events, [progress])
})

test('后端失败事件通知界面后结束请求', async () => {
  const events = []
  const error = { stage: 'error', percent: 30, status: 'error', message: '天气服务不可用' }
  await assert.rejects(readTripPlanStream(stream(frame('error', error)), value => events.push(value)), /天气服务不可用/)
  assert.deepEqual(events, [error])
})

test('一次收到多个事件时，备用方案警告和完成事件按顺序到达', async () => {
  const events = []
  const fallback = { stage: 'fallback', percent: 90, status: 'warning', message: '备用示例行程' }
  const all = frame('progress', progress) + frame('progress', fallback) + frame('result', result)
  const body = new ReadableStream({ start(controller) {
    controller.enqueue(encoder.encode(all))
    controller.close()
  } })
  await readTripPlanStream(body, value => events.push(value))
  assert.deepEqual(events, [progress, fallback])
})

test('成功后主动关闭流，避免仍然持有连接', async () => {
  let cancelled = false
  const body = new ReadableStream({
    start(controller) { controller.enqueue(encoder.encode(frame('result', result))) },
    cancel() { cancelled = true }
  })
  await readTripPlanStream(body, () => {})
  assert.equal(cancelled, true)
  assert.equal(body.locked, false)
})

test('不把缺少结果的完成消息当成成功', async () => {
  await assert.rejects(readTripPlanStream(stream(frame('result', { success: true })), () => {}), /有效的旅行计划/)
})
