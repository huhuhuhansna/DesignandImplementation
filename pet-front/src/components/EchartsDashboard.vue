<template>
  <div ref="chartRef" class="w-full h-full min-h-[240px]" />
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  option: { type: Object, required: true },
  theme: { type: String, default: '' }
})

const chartRef = ref(null)
let chart = null

function init() {
  if (!chartRef.value) return
  // 根据暗黑模式自动切换
  const isDark = document.body.classList.contains('dark')
  chart = echarts.init(chartRef.value, isDark ? 'dark' : undefined)
  chart.setOption(props.option, true)

  // 监听暗黑模式变化重新渲染
  document.addEventListener('themechange', handleTheme)
}

function handleTheme() {
  if (chart) {
    chart.dispose()
    init()
  }
}

function resize() {
  chart && chart.resize()
}

watch(
  () => props.option,
  (opt) => {
    if (chart) chart.setOption(opt, true)
  },
  { deep: true }
)

onMounted(() => {
  init()
  window.addEventListener('resize', resize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', resize)
  document.removeEventListener('themechange', handleTheme)
  if (chart) {
    chart.dispose()
    chart = null
  }
})

defineExpose({ getChart: () => chart, resize })
</script>
