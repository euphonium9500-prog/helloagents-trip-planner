import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import test from 'node:test'
import ts from 'typescript'

const source = await readFile(new URL('../src/services/mapRoutes.ts', import.meta.url), 'utf8')
const compiled = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2020 } }).outputText
const { createRouteRenderer, resolveRouteMode } = await import(`data:text/javascript;base64,${Buffer.from(compiled).toString('base64')}`)
const attraction = (n) => ({ name: `景点${n}`, location: { longitude: 116 + n / 100, latitude: 39.9 } })
const plan = {
  city: '北京', days: [
    { transportation: '公共交通', attractions: [attraction(1), attraction(2), attraction(3)] },
    { transportation: '步行', attractions: [attraction(4), attraction(5)] }
  ]
}

function harness(handler) {
  const calls = [], added = [], removed = []
  const AMap = { Polyline: class { constructor(options) { this.options = options } } }
  const map = { add: line => added.push(line), remove: lines => removed.push(...lines) }
  const fetch = (body, signal) => {
    calls.push({ body, signal })
    return handler(body, signal, calls.length)
  }
  return { renderer: createRouteRenderer(AMap, map, fetch), calls, added, removed }
}
const road = { paths: [[[116, 39], [116.01, 39.01], [116.02, 39]]], distance: 1200, duration: 600 }

test('按每日交通方式请求道路几何，不连接跨日景点', async () => {
  const { renderer, calls, added, removed } = harness(async () => road)
  const progress = []
  await renderer.render(plan, 'auto', value => progress.push(value))
  assert.deepEqual(calls.map(call => call.body.mode), ['transit', 'transit', 'walking'])
  assert.deepEqual(calls.map(call => [call.body.origin.longitude, call.body.destination.longitude]), [[116.01, 116.02], [116.02, 116.03], [116.04, 116.05]])
  assert.deepEqual(added[0].options.path, road.paths[0])
  assert.deepEqual(progress.at(-1), { completed: 3, total: 3, failed: 0, distance: 3600, duration: 1800 })
  renderer.clear()
  assert.equal(removed.length, 3)
})

test('用户选择覆盖行程交通方式，混合默认驾车', () => {
  assert.equal(resolveRouteMode('driving', '公共交通'), 'driving')
  assert.equal(resolveRouteMode('auto', '混合'), 'driving')
  assert.equal(resolveRouteMode('auto', '公共交通'), 'transit')
})

test('关闭时取消请求，迟到结果不能绘制路线或发起后续查询', async () => {
  let finish
  const { renderer, calls, added } = harness(() => new Promise(resolve => { finish = resolve }))
  const progress = []
  const running = renderer.render(plan, 'driving', state => progress.push(state))
  renderer.clear()
  assert.equal(calls[0].signal.aborted, true)
  finish(road)
  await running
  assert.equal(calls.length, 1)
  assert.equal(added.length, 0)
  assert.equal(progress.length, 1)
})

test('快速切换后旧结果不能覆盖新路线进度', async () => {
  let finish
  const { renderer, added } = harness((_body, _signal, n) => n === 1 ? new Promise(resolve => { finish = resolve }) : Promise.resolve(road))
  const old = renderer.render(plan, 'driving', () => {})
  const progress = []
  const singleDay = { ...plan, days: [{ ...plan.days[0], attractions: [attraction(1), attraction(2)] }] }
  const latest = renderer.render(singleDay, 'walking', value => progress.push(value))
  finish({ ...road, distance: 99999 })
  await Promise.all([old, latest])
  assert.equal(progress.at(-1).distance, 1200)
  assert.equal(added.length, 1)
  renderer.clear()
})

test('失败段继续其他段，失败时不绘制景点直线', async () => {
  const { renderer, added } = harness(async (_body, _signal, count) => {
    if (count === 1) throw new Error('高德拒绝请求')
    return road
  })
  const progress = []
  await renderer.render(plan, 'driving', state => progress.push(state))
  assert.equal(progress.at(-1).failed, 1)
  assert.equal(progress.at(-1).distance, 2400)
  assert.equal(added.length, 2)
  renderer.clear()
})

test('空路径视为失败，单景点日不发请求', async () => {
  const { renderer, calls, added } = harness(async () => ({ ...road, paths: [] }))
  const progress = []
  await renderer.render({ ...plan, days: [plan.days[0], { ...plan.days[1], attractions: [attraction(1)] }] }, 'auto', state => progress.push(state))
  assert.equal(calls.length, 2)
  assert.equal(progress.at(-1).failed, 2)
  assert.equal(added.length, 0)
})
