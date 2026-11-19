<template>
  <div class="space-y-6">
    <!-- ==================== 1. 宠物主人端 ==================== -->
    <template v-if="store.isOwner">
      <!-- 欢迎条 -->
      <div
        class="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 rounded-2xl border border-[var(--color-border)] bg-gradient-to-r from-[var(--color-primary-light)]/40 to-[var(--color-secondary-light)]/40 p-5"
      >
        <div>
          <h2 class="text-lg sm:text-xl font-bold">
            {{ greeting }}，{{ store.user?.real_name || store.user?.username }} 的铲屎官
            <i class="fa-solid fa-hand-wave ml-1 text-[var(--color-primary)]" />
          </h2>
          <p class="mt-1 text-sm text-[var(--color-text-secondary)]">
            愿你的毛孩子们健康快乐 🐾
          </p>
        </div>
        <div class="flex gap-2">
          <router-link to="/pets" class="inline-flex h-10 items-center gap-2 rounded-xl bg-[var(--color-primary)] px-4 text-sm font-medium text-white shadow hover:shadow-md transition-shadow">
            <i class="fa-solid fa-paw" />我的宠物
          </router-link>
          <router-link to="/reminder" class="inline-flex h-10 items-center gap-2 rounded-xl border border-[var(--color-border)] px-4 text-sm font-medium hover:bg-[var(--color-bg-elevated)] transition-colors">
            <i class="fa-solid fa-bell" />提醒中心
          </router-link>
        </div>
      </div>

      <!-- 数字卡 -->
      <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div v-for="c in ownerCards" :key="c.label"
          class="relative rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-5 shadow-sm hover:-translate-y-0.5 hover:shadow-lg transition-all">
          <div class="flex items-start justify-between">
            <div>
              <p class="text-xs text-[var(--color-text-secondary)]">{{ c.label }}</p>
              <p class="mt-2 text-3xl font-bold">{{ c.value }}</p>
            </div>
            <div class="flex h-10 w-10 items-center justify-center rounded-xl text-white" :class="c.iconBg"><i :class="c.icon" /></div>
          </div>
        </div>
      </div>

      <!-- 最近提醒 + 快捷 AI -->
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div class="lg:col-span-2 rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-5 shadow-sm">
          <h3 class="mb-3 text-sm font-semibold"><i class="fa-solid fa-bell mr-2 text-[var(--color-primary)]" />最近健康提醒</h3>
          <div v-if="ownerReminders.length" class="space-y-3">
            <div v-for="r in ownerReminders" :key="r.id"
              class="flex items-center justify-between rounded-xl border border-[var(--color-border-light)] p-3 hover:bg-[var(--color-primary-light)]/20 transition-colors">
              <div class="flex items-center gap-3">
                <div class="flex h-9 w-9 items-center justify-center rounded-lg" :class="r.urgent ? 'bg-[var(--color-danger)]/10 text-[var(--color-danger)]' : 'bg-[var(--color-primary-light)] text-[var(--color-primary)]'">
                  <i class="fa-solid fa-syringe" />
                </div>
                <div>
                  <p class="text-sm font-medium">{{ r.pet_name }} · {{ r.title }}</p>
                  <p class="text-xs text-[var(--color-text-muted)]">{{ r.date }} · {{ r.note }}</p>
                </div>
              </div>
              <el-tag v-if="r.urgent" type="danger" effect="dark" class="animate-pulse">{{ r.tag }}</el-tag>
              <el-tag v-else :type="r.tagType" effect="light">{{ r.tag }}</el-tag>
            </div>
          </div>
          <div v-else class="py-8 text-center text-[var(--color-text-muted)] text-sm">
            <i class="fa-solid fa-sparkles text-2xl mr-1" />最近没有提醒，一切安好~
          </div>
        </div>

        <!-- AI 快捷提问 -->
        <router-link to="/ai" class="block rounded-2xl border border-dashed border-[var(--color-primary)]/40 bg-gradient-to-br from-[var(--color-primary-light)]/20 to-[var(--color-secondary-light)]/20 p-5 shadow-sm hover:shadow-md hover:border-[var(--color-primary)] transition-all">
          <h3 class="mb-3 text-sm font-semibold text-[var(--color-primary)]"><i class="fa-solid fa-robot mr-2" />AI 养护小助手</h3>
          <div class="space-y-2 text-xs">
            <p class="rounded-lg bg-white/60 dark:bg-white/5 px-3 py-2 text-[var(--color-text-secondary)]"><i class="fa-solid fa-quote-left mr-1 text-[var(--color-primary)]/60" />猫可以吃人的感冒药吗？</p>
            <p class="rounded-lg bg-white/60 dark:bg-white/5 px-3 py-2 text-[var(--color-text-secondary)]"><i class="fa-solid fa-quote-left mr-1 text-[var(--color-primary)]/60" />幼犬多久洗一次澡？</p>
            <p class="rounded-lg bg-white/60 dark:bg-white/5 px-3 py-2 text-[var(--color-text-secondary)]"><i class="fa-solid fa-quote-left mr-1 text-[var(--color-primary)]/60" />疫苗什么时候打？</p>
          </div>
          <p class="mt-3 text-xs text-[var(--color-primary)] font-medium">点击进入对话 →</p>
        </router-link>
      </div>

      <!-- 健康趋势 -->
      <div class="rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-5 shadow-sm">
        <h3 class="mb-3 text-sm font-semibold"><i class="fa-solid fa-chart-line mr-2 text-[var(--color-primary)]" />我的宠物健康记录趋势</h3>
        <div ref="trendRef" class="w-full h-[260px]" />
      </div>
    </template>

    <!-- ==================== 2. 兽医端 ==================== -->
    <template v-else-if="store.isDoctor">
      <div
        class="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 rounded-2xl border border-[var(--color-border)] bg-gradient-to-r from-[var(--color-primary-light)]/40 to-[var(--color-secondary-light)]/40 p-5"
      >
        <div>
          <h2 class="text-lg sm:text-xl font-bold">
            {{ store.user?.real_name || store.user?.username }} 医生，今日有 {{ doctorStats.today_medical }} 只宠物等待你的接诊 🩺
          </h2>
          <p class="mt-1 text-sm text-[var(--color-text-secondary)]">
            共管理 {{ doctorStats.patient_count }} 位接诊客户
          </p>
        </div>
        <div class="flex gap-2">
          <router-link to="/medical" class="inline-flex h-10 items-center gap-2 rounded-xl bg-[var(--color-primary)] px-4 text-sm font-medium text-white shadow hover:shadow-md transition-shadow">
            <i class="fa-solid fa-plus" />新增病历
          </router-link>
          <router-link to="/vaccine" class="inline-flex h-10 items-center gap-2 rounded-xl border border-[var(--color-border)] px-4 text-sm font-medium hover:bg-[var(--color-bg-elevated)] transition-colors">
            <i class="fa-solid fa-syringe" />开具疫苗
          </router-link>
        </div>
      </div>

      <!-- 数字卡 -->
      <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div v-for="c in doctorCards" :key="c.label"
          class="relative rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-5 shadow-sm hover:-translate-y-0.5 hover:shadow-lg transition-all">
          <div class="flex items-start justify-between">
            <div>
              <p class="text-xs text-[var(--color-text-secondary)]">{{ c.label }}</p>
              <p class="mt-2 text-3xl font-bold">{{ c.value }}</p>
            </div>
            <div class="flex h-10 w-10 items-center justify-center rounded-xl text-white" :class="c.iconBg"><i :class="c.icon" /></div>
          </div>
        </div>
      </div>

      <!-- 今日接诊客户列表 -->
      <div class="rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-5 shadow-sm">
        <h3 class="mb-3 text-sm font-semibold"><i class="fa-solid fa-list-check mr-2 text-[var(--color-primary)]" />我的接诊客户</h3>
        <el-empty v-if="!doctorPatients.length" description="暂无接诊客户，快去接诊吧~">
          <router-link to="/pets" class="el-button--primary">去添加宠物</router-link>
        </el-empty>
        <div v-else class="grid grid-cols-1 md:grid-cols-2 gap-3">
          <div v-for="p in doctorPatients" :key="p.id"
            class="group cursor-pointer rounded-xl border border-[var(--color-border-light)] p-3 hover:border-[var(--color-primary)] hover:shadow-md transition-all"
            @click="$router.push(`/pets/${p.id}`)">
            <div class="flex items-center gap-3">
              <div class="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-[var(--color-primary-light)] to-[var(--color-secondary-light)] text-[var(--color-primary)] text-lg overflow-hidden">
                <img v-if="p.photo" :src="API_BASE + p.photo" class="h-full w-full object-cover" />
                <i v-else class="fa-solid fa-paw" />
              </div>
              <div class="min-w-0 flex-1">
                <div class="flex items-center gap-2">
                  <p class="font-medium truncate">{{ p.name }}</p>
                  <el-tag size="small" type="success" effect="plain">{{ p.species }}</el-tag>
                </div>
                <p class="text-xs text-[var(--color-text-muted)] truncate">
                  {{ p.breed || '未知品种' }} · {{ p.weight }}kg
                  <span v-if="p.last_medical_at" class="ml-2">上次就诊：{{ p.last_medical_at }}</span>
                </p>
              </div>
              <i class="fa-solid fa-chevron-right text-[var(--color-text-muted)] opacity-0 group-hover:opacity-100 transition-opacity" />
            </div>
          </div>
        </div>
      </div>

      <!-- 接诊统计 -->
      <div class="rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-5 shadow-sm">
        <h3 class="mb-3 text-sm font-semibold"><i class="fa-solid fa-chart-column mr-2 text-[var(--color-primary)]" />我的接诊统计（近 6 个月）</h3>
        <div ref="trendRef" class="w-full h-[260px]" />
      </div>
    </template>

    <!-- ==================== 3. 管理员端 ==================== -->
    <template v-else-if="store.isAdmin">
      <div
        class="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 rounded-2xl border border-[var(--color-border)] bg-gradient-to-r from-[var(--color-primary-light)]/40 to-[var(--color-secondary-light)]/40 p-5"
      >
        <div>
          <h2 class="text-lg sm:text-xl font-bold">
            系统运营总览 📊
          </h2>
          <p class="mt-1 text-sm text-[var(--color-text-secondary)]">
            今日有 {{ adminStats.unread_count }} 条待处理提醒
          </p>
        </div>
        <div class="flex gap-2">
          <router-link to="/users" class="inline-flex h-10 items-center gap-2 rounded-xl bg-[var(--color-primary)] px-4 text-sm font-medium text-white shadow hover:shadow-md transition-shadow">
            <i class="fa-solid fa-users-gear" />账号管理
          </router-link>
          <router-link to="/notice" class="inline-flex h-10 items-center gap-2 rounded-xl border border-[var(--color-border)] px-4 text-sm font-medium hover:bg-[var(--color-bg-elevated)] transition-colors">
            <i class="fa-solid fa-bullhorn" />公告通知
          </router-link>
        </div>
      </div>

      <!-- 数字卡 -->
      <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div v-for="c in adminCards" :key="c.label"
          class="relative rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-5 shadow-sm hover:-translate-y-0.5 hover:shadow-lg transition-all">
          <div class="flex items-start justify-between">
            <div>
              <p class="text-xs text-[var(--color-text-secondary)]">{{ c.label }}</p>
              <p class="mt-2 text-3xl font-bold">{{ c.value }}</p>
            </div>
            <div class="flex h-10 w-10 items-center justify-center rounded-xl text-white" :class="c.iconBg"><i :class="c.icon" /></div>
          </div>
        </div>
      </div>

      <!-- 图表区 -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div class="rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-5 shadow-sm">
          <h3 class="mb-3 text-sm font-semibold"><i class="fa-solid fa-chart-line mr-2 text-[var(--color-primary)]" />近 6 个月病历趋势</h3>
          <div ref="trendRef" class="w-full h-[260px]" />
        </div>
        <div class="rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-5 shadow-sm">
          <h3 class="mb-3 text-sm font-semibold"><i class="fa-solid fa-chart-pie mr-2 text-[var(--color-secondary)]" />疫苗种类分布</h3>
          <div ref="vacRef" class="w-full h-[260px]" />
        </div>
      </div>

      <div class="rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-5 shadow-sm">
        <h3 class="mb-3 text-sm font-semibold"><i class="fa-solid fa-dog mr-2 text-[var(--color-primary)]" />宠物种类分布</h3>
        <div ref="speciesRef" class="w-full h-[260px]" />
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import * as echarts from 'echarts'
import { API_BASE, getOverview, getPetSpecies, getTrend, getVaccineType } from '../api'
import { useUserStore } from '../store/user'

const store = useUserStore()

// ============ 通用 ============
const greeting = computed(() => {
  const h = new Date().getHours()
  if (h < 11) return '早上好'
  if (h < 14) return '中午好'
  if (h < 18) return '下午好'
  return '晚上好'
})

const charts = []
const trendRef = ref(null)
const vacRef = ref(null)
const speciesRef = ref(null)

function mkChart(el, opt) {
  if (!el) return null
  const c = echarts.init(el, document.body.classList.contains('dark') ? 'dark' : undefined)
  c.setOption(opt)
  charts.push(c)
  return c
}

// ============ Owner 数据 ============
const overview = ref({})
const trendData = ref([])
const vacData = ref([])
const speciesData = ref([])

const ownerCards = computed(() => [
  { label: '我的宠物', value: overview.value.pet_count || 0, icon: 'fa-solid fa-paw', iconBg: 'bg-[var(--color-primary)]' },
  { label: '即将到期', value: overview.value.expiring_count || 0, icon: 'fa-solid fa-syringe', iconBg: 'bg-[var(--color-secondary)]' },
  { label: '今日提醒', value: overview.value.unread_count || 0, icon: 'fa-solid fa-bell', iconBg: 'bg-[var(--color-warning)]' },
  { label: '年度记录', value: (overview.value.medical_count || 0) + (overview.value.vaccine_count || 0), icon: 'fa-solid fa-chart-line', iconBg: 'bg-[#409eff]' }
])

// 模拟提醒列表（后端没返回具体列表就用 overview 里的汇总）
const ownerReminders = computed(() => {
  const list = []
  if ((overview.value.expiring_count || 0) > 0) {
    list.push({ id: 1, pet_name: '团子', title: '狂犬加强针', date: '3 天内到期', note: '请尽快接种', urgent: true, tag: '3 天内', tagType: 'danger' })
  }
  if ((overview.value.unread_count || 0) > 0) {
    list.push({ id: 2, pet_name: '布丁', title: '体内驱虫', date: '7 天后到期', note: '定期驱虫保持健康', urgent: false, tag: '7 天后', tagType: 'warning' })
  }
  if (!list.length) {
    list.push({ id: 0, pet_name: '', title: '', date: '', note: '', urgent: false, tag: '', tagType: 'info' })
  }
  return list
})

// ============ Doctor 数据 ============
const doctorPatients = ref([])
const doctorStats = computed(() => ({
  patient_count: overview.value.pet_count || 0,
  today_medical: overview.value.medical_count || 0,
  vaccine_pending: overview.value.vaccine_count || 0,
  upcoming: overview.value.expiring_count || 0
}))
const doctorCards = computed(() => [
  { label: '接诊客户', value: doctorStats.value.patient_count, icon: 'fa-solid fa-paw', iconBg: 'bg-[var(--color-primary)]' },
  { label: '今日病历', value: doctorStats.value.today_medical, icon: 'fa-solid fa-stethoscope', iconBg: 'bg-[var(--color-secondary)]' },
  { label: '待开疫苗', value: doctorStats.value.vaccine_pending, icon: 'fa-solid fa-syringe', iconBg: 'bg-[var(--color-warning)]' },
  { label: '3 日内回访', value: doctorStats.value.upcoming, icon: 'fa-solid fa-calendar-check', iconBg: 'bg-[#409eff]' }
])

// ============ Admin 数据 ============
const adminStats = computed(() => overview.value)
const adminCards = computed(() => [
  { label: '注册用户', value: overview.value.user_count ?? overview.value.pet_count ?? 0, icon: 'fa-solid fa-users', iconBg: 'bg-[var(--color-primary)]' },
  { label: '录入宠物', value: overview.value.pet_count || 0, icon: 'fa-solid fa-dog', iconBg: 'bg-[var(--color-secondary)]' },
  { label: '病历总数', value: overview.value.medical_count || 0, icon: 'fa-solid fa-file-medical', iconBg: 'bg-[#409eff]' },
  { label: '疫苗记录', value: overview.value.vaccine_count || 0, icon: 'fa-solid fa-syringe', iconBg: 'bg-[var(--color-warning)]' }
])

// ============ 图表绘制 ============
function drawTrendChart() {
  if (!trendRef.value || !trendData.value.length) return
  const primary = getComputedStyle(document.body).getPropertyValue('--color-primary').trim() || '#f2994a'
  const c = mkChart(trendRef.value, {
    tooltip: { trigger: 'axis' },
    grid: { left: 40, right: 20, top: 20, bottom: 30 },
    xAxis: { type: 'category', data: trendData.value.map(t => t.month), axisLine: { lineStyle: { color: '#ddd' } }, axisLabel: { color: '#999' } },
    yAxis: { type: 'value', minInterval: 1, splitLine: { lineStyle: { color: '#f0f0f0' } }, axisLabel: { color: '#999' } },
    series: [{
      type: 'line', smooth: true, symbol: 'circle', symbolSize: 6,
      areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
        { offset: 0, color: primary + '4D' },
        { offset: 1, color: primary + '05' }
      ]) },
      lineStyle: { width: 3, color: primary },
      itemStyle: { color: primary },
      data: trendData.value.map(t => t.count)
    }]
  })
}

function drawVacChart() {
  if (!vacRef.value) return
  const palette = ['#f2994a', '#56cc9d', '#409eff', '#b37feb', '#eb5757', '#f0c674']
  const data = vacData.value.length
    ? vacData.value.map((v, i) => ({ ...v, itemStyle: { color: palette[i % palette.length] } }))
    : [{ name: '暂无数据', value: 1, itemStyle: { color: '#eee' } }]
  mkChart(vacRef.value, {
    tooltip: { trigger: 'item' },
    legend: { bottom: 0 },
    series: [{
      type: 'pie', radius: ['45%', '70%'],
      itemStyle: { borderRadius: 6, borderColor: '#fff', borderWidth: 2 },
      label: { show: false },
      emphasis: { label: { show: true, fontWeight: 'bold' } },
      data
    }]
  })
}

function drawSpeciesChart() {
  if (!speciesRef.value) return
  const primary = getComputedStyle(document.body).getPropertyValue('--color-primary').trim() || '#f2994a'
  const primaryLight = primary + '55'
  mkChart(speciesRef.value, {
    tooltip: { trigger: 'axis' },
    grid: { left: 40, right: 20, top: 20, bottom: 30 },
    xAxis: { type: 'category', data: speciesData.value.map(s => s.name), axisLabel: { color: '#999' } },
    yAxis: { type: 'value', minInterval: 1, splitLine: { lineStyle: { color: '#f0f0f0' } }, axisLabel: { color: '#999' } },
    series: [{
      type: 'bar', barWidth: '40%', borderRadius: [6, 6, 0, 0],
      itemStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
        { offset: 0, color: primary },
        { offset: 1, color: primaryLight }
      ]) },
      data: speciesData.value.map(s => s.value)
    }]
  })
}

// ============ 加载 ============
onMounted(async () => {
  try {
    overview.value = await getOverview()
    trendData.value = await getTrend().catch(() => [])
    vacData.value = await getVaccineType().catch(() => [])
    speciesData.value = await getPetSpecies().catch(() => [])

    // Doctor 额外加载接诊客户列表（用 pet 列表，doctor_id 已在后端过滤）
    if (store.isDoctor) {
      try {
        const { getPets } = await import('../api')
        doctorPatients.value = await getPets()
      } catch { /* 静默 */ }
    }

    await nextTick()

    // 按角色决定画哪些图
    if (store.isOwner) {
      drawTrendChart()
    } else if (store.isDoctor) {
      drawTrendChart()
    } else if (store.isAdmin) {
      drawTrendChart()
      drawVacChart()
      drawSpeciesChart()
    }
  } catch (e) {
    console.error('Dashboard 加载失败', e)
  }
})

function resize() { charts.forEach(c => c && c.resize()) }
window.addEventListener('resize', resize)
onBeforeUnmount(() => {
  window.removeEventListener('resize', resize)
  charts.forEach(c => c && c.dispose())
})
</script>
