<template>
  <div class="space-y-6">
    <!-- ==================== 1. 宠物主人端 ==================== -->
    <div v-if="store.isOwner" class="owner-home">
      <section class="home-welcome" aria-labelledby="home-welcome-title">
        <div class="home-welcome-copy">
          <time :datetime="today"><i class="fa-regular fa-sun" aria-hidden="true" />{{ homeDate }}</time>
          <h1 id="home-welcome-title">{{ greeting }}，{{ store.user?.real_name || store.user?.username }}</h1>
          <p>{{ needsFirstPet ? '添加宠物后，体重和护理都记在它自己的日记里。' : '记下今天的体重，看看有没有要做的护理。' }}</p>
          <router-link :to="needsFirstPet ? { path: '/pets', query: { add: '1' } } : '/care'" class="home-primary-link">
            <i :class="needsFirstPet ? 'fa-solid fa-paw' : 'fa-solid fa-book-open'" aria-hidden="true" />
            {{ needsFirstPet ? '添加宠物' : '打开健康日记' }}
          </router-link>
        </div>

        <div class="home-keepsake" :class="{ 'is-empty': !keepsakePets.length }" aria-hidden="true">
          <i class="fa-solid fa-paw keepsake-mark" />
          <div v-for="(pet, index) in keepsakePets" :key="pet.id" class="keepsake" :class="{ 'keepsake-behind': index > 0 }">
            <div class="keepsake-photo" :class="petPalette(pet.species)">
              <img v-if="pet.photo && !brokenPhotos.has(pet.id)" :src="API_BASE + pet.photo" alt="" @error="brokenPhotos.add(pet.id)" />
              <span v-else>{{ petPortrait(pet.species) }}</span>
            </div>
            <span class="keepsake-caption">{{ pet.name }}</span>
          </div>
        </div>
      </section>

      <OutingCard
        id="outing"
        v-if="store.user?.id" :key="store.user.id"
        :pets="ownerPets" :pets-loading="ownerLoading" :owner-id="store.user.id"
      />

      <div class="home-sections">
        <section class="home-panel home-companions" aria-labelledby="home-pets-title">
          <div class="home-panel-heading">
            <h2 id="home-pets-title">我的宠物</h2>
            <router-link to="/pets" class="home-text-link">看全部 <i class="fa-solid fa-arrow-right" aria-hidden="true" /></router-link>
          </div>
          <p v-if="ownerLoading" class="home-empty" role="status">正在找你的宠物…</p>
          <p v-else-if="ownerPetsError" class="home-empty">宠物列表暂时加载失败。<router-link to="/pets" class="home-text-link">到我的宠物重试</router-link></p>
          <p v-else-if="!ownerPets.length" class="home-empty">添加宠物后，它的健康日记就会在这里等你。</p>
          <ul v-else class="companion-list">
            <li v-for="pet in ownerPets.slice(0, 4)" :key="pet.id" class="companion-card">
              <router-link :to="`/pets/${pet.id}`" class="companion-detail" :aria-label="`查看${pet.name}的资料`">
                <span class="companion-photo" :class="petPalette(pet.species)" aria-hidden="true">
                  <img v-if="pet.photo && !brokenPhotos.has(pet.id)" :src="API_BASE + pet.photo" alt="" @error="brokenPhotos.add(pet.id)" />
                  <span v-else>{{ petPortrait(pet.species) }}</span>
                </span>
                <span class="companion-info">
                  <strong>{{ pet.name }}</strong>
                  <span>{{ pet.breed || pet.species }}<template v-if="pet.weight > 0"> · {{ pet.weight }} kg</template></span>
                </span>
              </router-link>
              <router-link :to="{ path: '/care', query: { pet: pet.id } }" class="companion-diary" :aria-label="`打开${pet.name}的健康日记`">
                健康日记 <i class="fa-solid fa-arrow-right" aria-hidden="true" />
              </router-link>
            </li>
          </ul>
        </section>

        <section class="home-panel home-notes" aria-labelledby="home-reminders-title">
          <div class="home-panel-heading">
            <h2 id="home-reminders-title"><i class="fa-regular fa-bell" aria-hidden="true" /> 小提醒</h2>
            <router-link to="/reminder" class="home-text-link">看全部 <i class="fa-solid fa-arrow-right" aria-hidden="true" /></router-link>
          </div>
          <p v-if="remindersLoading" class="home-empty" role="status">正在查看提醒…</p>
          <p v-else-if="remindersError" class="home-empty">提醒暂时加载失败，<router-link to="/reminder" class="home-text-link">去小提醒看看</router-link>。</p>
          <p v-else-if="!homeReminders.length" class="home-empty">没有新的提醒，今天可以松口气。</p>
          <ul v-else class="home-note-list">
            <li v-for="reminder in homeReminders" :key="reminder.id">
              <span class="home-note-dot" aria-hidden="true" />
              <div>
                <strong>{{ reminder.title }}</strong>
                <p>
                  <time :datetime="reminder.remind_date">{{ reminder.remind_date === today ? '今天' : reminder.remind_date }}</time>
                  <span v-if="reminder.pet_name && !reminder.title.includes(reminder.pet_name)"> · {{ reminder.pet_name }}</span>
                </p>
              </div>
            </li>
          </ul>
        </section>
      </div>
    </div>

    <!-- ==================== 2. 兽医端 ==================== -->
    <template v-else-if="store.isDoctor">
      <div
        class="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 rounded-2xl border border-[var(--color-border)] bg-gradient-to-r from-[var(--color-primary-light)]/40 to-[var(--color-secondary-light)]/40 p-5"
      >
        <div>
          <h2 class="text-lg sm:text-xl font-bold">
            {{ store.user?.real_name || store.user?.username }} 医生，欢迎回来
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
import { useRoute } from 'vue-router'
import * as echarts from '../utils/charts'
import { API_BASE, getOverview, getPets, getPetSpecies, getReminders, getTrend, getVaccineType } from '../api'
import { useUserStore } from '../store/user'
import { todayStr } from '../utils/date'
import OutingCard from '../components/OutingCard.vue'

const store = useUserStore()
const route = useRoute()

// ============ 通用 ============
const greeting = computed(() => {
  const h = new Date().getHours()
  if (h < 11) return '早上好'
  if (h < 14) return '中午好'
  if (h < 18) return '下午好'
  return '晚上好'
})
const today = todayStr()
const homeDate = new Intl.DateTimeFormat('zh-CN', { month: 'long', day: 'numeric', weekday: 'long' }).format(new Date())

const charts = []
const trendRef = ref(null)
const vacRef = ref(null)
const speciesRef = ref(null)

function mkChart(el, opt) {
  if (!el) return null
  const c = echarts.init(el, document.body.classList.contains('dark') ? 'dark' : undefined)
  c.setOption({ ...opt, animation: !window.matchMedia('(prefers-reduced-motion: reduce)').matches })
  charts.push(c)
  return c
}

const overview = ref({})
const trendData = ref([])
const vacData = ref([])
const speciesData = ref([])

// ============ Owner 数据 ============
const ownerPets = ref([])
const ownerLoading = ref(true)
const ownerPetsError = ref(false)
const brokenPhotos = ref(new Set())
const needsFirstPet = computed(() => !ownerLoading.value && !ownerPetsError.value && !ownerPets.value.length)
const keepsakePets = computed(() => ownerPets.value.slice(0, 2))
const homeReminders = ref([])
const remindersLoading = ref(true)
const remindersError = ref(false)

const petPortrait = species => ({ 猫: '🐱', 狗: '🐶', 兔: '🐰', 鸟: '🐦' })[species] || '🐾'
const petPalette = species => ({ 猫: 'portrait-peach', 狗: 'portrait-honey', 兔: 'portrait-sage', 鸟: 'portrait-sky' })[species] || 'portrait-sage'

async function loadOwnerHome() {
  const petRequest = getPets()
    .then(pets => { ownerPets.value = pets })
    .catch(() => { ownerPetsError.value = true })
    .finally(() => { ownerLoading.value = false })
  const reminderRequest = getReminders({ status: 0 })
    .then(reminders => {
      // 先显示已到日期的提醒，其次展示日期最近的未来提醒。
      const due = reminders.filter(reminder => reminder.remind_date <= today)
      const upcoming = reminders.filter(reminder => reminder.remind_date > today).reverse()
      homeReminders.value = [...due, ...upcoming].slice(0, 3)
    })
    .catch(() => { remindersError.value = true })
    .finally(() => { remindersLoading.value = false })
  await Promise.all([petRequest, reminderRequest])
}

// ============ Doctor 数据 ============
const doctorPatients = ref([])
const doctorStats = computed(() => ({
  patient_count: overview.value.assigned_pet_count || 0,
  medical_count: overview.value.assigned_medical_count || 0,
  vaccine_count: overview.value.assigned_vaccine_count || 0,
  unread_count: overview.value.unread_count || 0
}))
const doctorCards = computed(() => [
  { label: '接诊客户', value: doctorStats.value.patient_count, icon: 'fa-solid fa-paw', iconBg: 'bg-[var(--color-primary)]' },
  { label: '病历数', value: doctorStats.value.medical_count, icon: 'fa-solid fa-stethoscope', iconBg: 'bg-[var(--color-secondary)]' },
  { label: '疫苗记录', value: doctorStats.value.vaccine_count, icon: 'fa-solid fa-syringe', iconBg: 'bg-[var(--color-warning)]' },
  { label: '未读提醒', value: doctorStats.value.unread_count, icon: 'fa-solid fa-calendar-check', iconBg: 'bg-[#409eff]' }
])

// ============ Admin 数据 ============
const adminStats = computed(() => overview.value)
const adminCards = computed(() => [
  { label: '注册用户', value: overview.value.user_count ?? 0, icon: 'fa-solid fa-users', iconBg: 'bg-[var(--color-primary)]' },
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
      type: 'pie', center: ['50%', '41%'], radius: ['39%', '63%'],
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
  if (store.isOwner) {
    await loadOwnerHome()
    if (route.query.section === 'outing') {
      await nextTick()
      document.getElementById('outing')?.scrollIntoView({ block: 'start' })
    }
    return
  }
  try {
    overview.value = await getOverview()
    trendData.value = await getTrend().catch(() => [])
    vacData.value = await getVaccineType().catch(() => [])
    speciesData.value = await getPetSpecies().catch(() => [])

    // Doctor 额外加载接诊客户列表（用 pet 列表，doctor_id 已在后端过滤）
    if (store.isDoctor) {
      try {
        doctorPatients.value = (await getPets()).filter(pet => pet.doctor_id === store.user?.id)
      } catch { /* 静默 */ }
    }

    await nextTick()

    // 按角色决定画哪些图
    if (store.isDoctor) {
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

<style scoped>
.owner-home {
  --home-ink: #26463a;
  --home-paper: #fffdf7;
  --home-sage: #edf3e9;
  --home-note: #fbf3e1;
  --home-link: #3c6554;
  --home-muted: #52675c;
  display: grid;
  gap: 16px;
  container-type: inline-size;
  max-width: 1136px;
  margin-inline: auto;
}

:global(.dark) .owner-home {
  --home-ink: #e6eedf;
  --home-paper: #282c25;
  --home-sage: #24382e;
  --home-note: #352f25;
  --home-link: #abd4b9;
  --home-muted: #c0cfba;
}

.home-welcome {
  position: relative;
  isolation: isolate;
  display: grid;
  grid-template-columns: minmax(0, 1.2fr) minmax(270px, .8fr);
  align-items: center;
  gap: 12px;
  min-height: 320px;
  overflow: hidden;
  padding: clamp(24px, 5vw, 56px);
  background: var(--home-sage);
  color: var(--home-ink);
  border-radius: 32px;
}

.home-welcome-copy time {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  color: var(--home-muted);
  font-size: .85rem;
}

.home-welcome-copy h1 {
  margin: 12px 0 10px;
  font-family: ui-serif, Georgia, 'Noto Serif CJK SC', 'Songti SC', SimSun, serif;
  font-size: clamp(2rem, 4.4vw, 3.65rem);
  font-weight: 800;
  line-height: 1.16;
  overflow-wrap: anywhere;
}

.home-welcome-copy p {
  line-height: 1.7;
  color: var(--home-muted);
}

.home-primary-link {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  min-height: 44px;
  margin-top: 23px;
  padding: 10px 18px;
  background: #315746;
  border-radius: 999px;
  color: #fffef8;
  font-size: .9rem;
  font-weight: 650;
  transition: background-color .18s;
}

.home-primary-link:hover {
  background: #244637;
}

.home-keepsake {
  position: relative;
  display: flex;
  justify-content: center;
  gap: 5px;
  padding: 8px 0;
  min-width: 0;
}

.keepsake-mark {
  position: absolute;
  z-index: -1;
  right: -6%;
  bottom: -20%;
  font-size: clamp(5.5rem, 17vw, 12rem);
  color: var(--home-link);
  opacity: .07;
  transform: rotate(12deg);
}

.home-keepsake.is-empty .keepsake-mark {
  position: static;
  opacity: .18;
}

.keepsake {
  display: flex;
  flex-direction: column;
  gap: 10px;
  width: clamp(114px, 16vw, 166px);
  padding: 10px 10px 12px;
  transform: rotate(-7deg);
  color: #324938;
  background: #fffdf6;
  border-radius: 12px;
  box-shadow: 0 12px 22px #243e2424;
}

.keepsake-behind {
  align-self: flex-start;
  margin-top: 20px;
  margin-left: -3%;
  transform: rotate(9deg);
}

.keepsake-caption {
  overflow: hidden;
  font-weight: 700;
  font-size: .9rem;
  text-align: center;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.keepsake-photo,
.companion-photo {
  position: relative;
  display: grid;
  overflow: hidden;
  place-items: center;
  background: var(--portrait-bg, #e2eadc);
}

.keepsake-photo {
  aspect-ratio: 1;
  min-width: 0;
  border-radius: 8px;
  font-size: clamp(2.45rem, 5.6vw, 4.4rem);
}

.keepsake-photo img,
.companion-photo img {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.portrait-peach { --portrait-bg: #f6ded2; }
.portrait-honey { --portrait-bg: #f5e4b9; }
.portrait-sage { --portrait-bg: #dcead6; }
.portrait-sky { --portrait-bg: #dfe8f2; }

.home-sections {
  display: grid;
  grid-template-columns: minmax(0, 1.45fr) minmax(0, 1fr);
  align-items: start;
  gap: 22px;
}

.home-panel {
  min-width: 0;
  padding: clamp(18px, 3vw, 28px);
  background: var(--home-paper);
  border: 1px solid var(--color-border);
  border-radius: 25px;
}

.home-notes {
  background: var(--home-note);
}

.home-panel-heading {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 14px;
}

.home-panel-heading h2 {
  color: var(--home-ink);
  font-size: clamp(1.14rem, 2.3vw, 1.4rem);
  font-weight: 770;
}

.home-panel-heading h2 i {
  font-size: .8em;
}

.home-text-link,
.companion-diary {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  flex: none;
  min-height: 33px;
  font-size: .82rem;
  font-weight: 650;
  color: var(--home-link);
}

.home-text-link:hover,
.companion-diary:hover {
  text-decoration: underline;
  text-underline-offset: 3px;
}

.home-empty {
  padding-block: 12px;
  color: var(--home-muted);
  font-size: .9rem;
  line-height: 1.7;
}

.companion-card,
.home-note-list li {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-block: 10px;
  border-top: 1px solid var(--color-border);
}

.companion-detail {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.companion-detail:hover strong {
  text-decoration: underline;
  text-underline-offset: 3px;
}

.companion-photo {
  flex: 0 0 49px;
  height: 49px;
  border-radius: 18px;
  font-size: 1.55rem;
}

.companion-info {
  display: grid;
  min-width: 0;
  gap: 3px;
}

.companion-info strong,
.home-note-list strong {
  color: var(--home-ink);
  font-weight: 700;
  overflow-wrap: anywhere;
}

.companion-info span,
.home-note-list p {
  color: var(--home-muted);
  font-size: .8rem;
}

.home-note-list li {
  justify-content: start;
  align-items: baseline;
}

.home-note-dot {
  flex: 0 0 7px;
  height: 7px;
  border-radius: 50%;
  background: #ba7851;
}

.home-note-list p { margin-top: 3px; }

.owner-home a:focus-visible {
  outline: 2px solid var(--home-link);
  outline-offset: 4px;
}

@container (max-width: 670px) {
  .home-welcome { min-height: 198px; grid-template-columns: minmax(0, 1fr) minmax(95px, .46fr); border-radius: 23px; padding: 19px; }
  .home-welcome-copy h1 { font-size: clamp(1.55rem, 6.5cqw, 2rem); }
  .home-welcome-copy p { font-size: .84rem; }
  .home-primary-link { margin-top: 16px; }
  .keepsake-behind { display: none; }
  .home-sections { grid-template-columns: 1fr; gap: 16px; }
}

@container (max-width: 310px) {
  .home-welcome { grid-template-columns: 1fr; }
  .home-keepsake { display: none; }
  .companion-diary i { display: none; }
}

@media (prefers-reduced-motion: reduce) {
  .home-primary-link { transition: none; }
}
</style>
