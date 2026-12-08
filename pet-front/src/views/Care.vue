<template>
  <div class="care-page" :class="{ 'owner-diary': store.isOwner }">
    <header class="care-header">
      <div class="pet-heading">
        <span v-if="store.isOwner" class="diary-portrait" aria-hidden="true">
          <img v-if="portraitUrl && !portraitFailed" :src="portraitUrl" alt="" @error="portraitFailed = true" />
          <span v-else>{{ petSticker }}</span>
        </span>
        <span v-else class="care-icon" aria-hidden="true"><i class="fa-solid fa-heart-pulse" /></span>
        <div>
          <template v-if="store.isOwner">
            <time class="diary-date" :datetime="today">{{ coverDate }}</time>
            <h1>{{ selectedPet ? `${selectedPet.name}的健康日记` : '健康日记' }}</h1>
            <button v-if="todayCareCount" type="button" class="diary-today" @click="showTodayCare">
              今天有 {{ todayCareCount }} 项可以打卡 <i class="fa-solid fa-arrow-down" aria-hidden="true" />
            </button>
          </template>
          <template v-else>
            <p class="eyebrow">健康档案 / 成长与诊后管理</p>
            <h1>{{ selectedPet?.name || '选择宠物' }}</h1>
            <p v-if="selectedPet?.species" class="muted">{{ selectedPet.species }}</p>
          </template>
        </div>
      </div>
      <div v-if="pets.length" class="cover-actions">
        <el-select
          v-if="!store.isOwner || pets.length > 1"
          v-model="petId"
          aria-label="切换宠物"
          placeholder="选择宠物"
          class="pet-picker"
          :disabled="saving"
          @change="selectPet"
        >
          <el-option v-for="pet in pets" :key="pet.id" :label="pet.name" :value="pet.id" />
        </el-select>
        <el-button v-if="store.isOwner && overview" type="primary" round :disabled="saving" @click="openWeight">
          <i class="fa-solid fa-plus cover-plus" aria-hidden="true" />记体重
        </el-button>
      </div>
    </header>

    <el-skeleton v-if="loading" :rows="5" animated />
    <el-empty v-else-if="loadError" :description="loadError">
      <el-button @click="pets.length ? loadOverview() : loadPets()">重新加载</el-button>
    </el-empty>
    <el-empty
      v-else-if="!selectedPet"
      :description="store.isOwner ? '先在「我的宠物」添加一只宠物，就能在这里给它记日记。' : store.isDoctor ? '接诊宠物后可查看成长档案和开具护理任务' : '建档后即可记录体重和查看诊后任务'"
    >
      <router-link to="/pets" class="care-link">{{ store.isOwner ? '去我的宠物' : '打开宠物档案' }}</router-link>
    </el-empty>

    <div v-else-if="overview" class="care-grid" :class="{ 'has-care-today': store.isOwner && todayCareCount }">
      <section class="care-panel" aria-labelledby="growth-title">
        <div class="panel-heading">
          <h2 id="growth-title">
            <i :class="store.isOwner ? 'fa-solid fa-seedling' : 'fa-solid fa-chart-line'" aria-hidden="true" />
            {{ store.isOwner ? '体重小记' : '体重成长档案' }}
          </h2>
          <el-button v-if="!store.isOwner" type="primary" :disabled="saving" @click="openWeight">记录体重</el-button>
        </div>
        <dl v-if="!store.isOwner || displayWeight !== '—'" class="weight-summary">
          <div>
            <dt>{{ latestWeight ? (store.isOwner ? '最近一次称重' : '最近测量') : '档案体重' }}</dt>
            <dd>
              {{ displayWeight }}<span v-if="displayWeight !== '—'"> kg</span>
              <time v-if="latestWeight" :datetime="latestWeight.measured_date">{{ latestWeight.measured_date }}</time>
            </dd>
          </div>
          <div v-if="weightChange !== null">
            <dt>较上次</dt>
            <dd>{{ weightChange > 0 ? '+' : '' }}{{ weightChange.toFixed(2) }}<span> kg</span></dd>
          </div>
          <div v-if="!store.isOwner || weights.length">
            <dt>测量次数</dt>
            <dd>{{ weights.length }}<span> 次</span></dd>
          </div>
        </dl>

        <template v-if="weights.length">
          <div ref="chartEl" class="weight-chart" role="img" aria-label="按测量日期展示的体重曲线" />
          <h3 class="section-label">{{ store.isOwner ? '称重记录' : '测量记录' }}</h3>
          <ul class="weight-list">
            <li v-for="entry in recentWeights" :key="entry.id">
              <div>
                <time :datetime="entry.measured_date">{{ entry.measured_date }}</time>
                <p v-if="entry.note" class="muted entry-note">{{ entry.note }}</p>
              </div>
              <strong>{{ formatWeight(entry.weight) }} kg</strong>
            </li>
          </ul>
          <el-button
            v-if="weights.length > 5"
            link type="primary"
            :aria-expanded="showAllWeights"
            @click="showAllWeights = !showAllWeights"
          >{{ showAllWeights ? '只看最近 5 条' : `查看全部 ${weights.length} 条` }}</el-button>
        </template>
        <div v-else class="panel-empty">
          <i v-if="store.isOwner" class="fa-solid fa-book-open empty-icon" aria-hidden="true" />
          <p>{{ store.isOwner ? '还没有称重记录' : '暂无测量记录' }}</p>
          <span class="muted">{{ store.isOwner ? '用「记体重」写下第一次称重。' : '记录带测量日期的体重后，曲线会显示在这里。' }}</span>
        </div>
      </section>

      <section ref="routinePanel" class="care-panel routine-panel" aria-labelledby="tasks-title" tabindex="-1">
        <div class="panel-heading">
          <h2 id="tasks-title">
            <i :class="store.isOwner ? 'fa-solid fa-heart' : 'fa-solid fa-notes-medical'" aria-hidden="true" />
            {{ store.isOwner ? '照护安排' : '用药与复诊' }}
          </h2>
          <el-button
            v-if="canCreateTask"
            type="primary"
            :disabled="saving"
            @click="openTask"
          >开具任务</el-button>
        </div>
        <el-tabs v-model="taskFilter" class="task-tabs">
          <el-tab-pane :label="`${store.isOwner ? '当前' : '待处理'} (${activeTasks.length})`" name="active" />
          <el-tab-pane :label="`${store.isOwner ? '往期' : '已归档'} (${reviewedTasks.length})`" name="reviewed" />
        </el-tabs>
        <div v-if="!visibleTasks.length" class="panel-empty">
          <i v-if="store.isOwner" class="fa-solid fa-mug-hot empty-icon" aria-hidden="true" />
          <p>{{ taskEmptyText }}</p>
        </div>
        <div v-else class="task-list">
          <article v-for="task in visibleTasks" :key="task.id" class="task-card">
            <div class="task-title">
              <div>
                <span class="task-kind">{{ task.kind === 'medicine' ? '用药' : '复诊' }}</span>
                <h3>{{ task.title }}</h3>
              </div>
              <el-tag :type="taskStatus(task).type" effect="light" round>{{ taskStatus(task).label }}</el-tag>
            </div>
            <p class="muted task-date">{{ task.start_date }}<span v-if="task.end_date !== task.start_date"> 至 {{ task.end_date }}</span></p>
            <p class="task-instructions">{{ task.instruction }}</p>
            <div class="progress-label">
              <span>{{ task.kind === 'medicine' ? '每日打卡' : '复诊反馈' }}</span>
              <span>{{ task.checkins.length }} / {{ task.expected }}{{ task.kind === 'medicine' ? ' 天' : ' 次' }}</span>
            </div>
            <el-progress :percentage="Math.round(task.checkins.length / task.expected * 100)" :show-text="false" />
            <details v-if="task.checkins.length" class="task-details">
              <summary>{{ store.isOwner ? '我的反馈' : '查看反馈' }}（{{ task.checkins.length }}）</summary>
              <ul>
                <li v-for="entry in [...task.checkins].reverse()" :key="entry.id">
                  <time :datetime="entry.check_date">{{ entry.check_date }}</time>
                  <span>{{ entry.note || '已打卡' }}</span>
                </li>
              </ul>
            </details>
            <div v-if="task.review_note" class="review-note">
              <strong>{{ store.isOwner ? '照护回顾' : '审核记录' }}</strong>
              <time v-if="task.reviewed_at" class="muted" :datetime="task.reviewed_at">{{ reviewDate.format(new Date(task.reviewed_at)) }}</time>
              <p>{{ task.review_note }}</p>
            </div>
            <div v-if="task.can_checkin || task.can_review" class="task-actions">
              <el-button
                v-if="task.can_checkin"
                type="primary"
                :round="store.isOwner"
                :disabled="saving"
                @click="openFeedback(task, false)"
              >{{ task.kind === 'medicine' ? '今日打卡' : '提交复诊反馈' }}</el-button>
              <el-button
                v-if="task.can_review"
                :disabled="saving"
                @click="openFeedback(task, true)"
              >审核并归档</el-button>
            </div>
            <p v-else-if="task.status === 'active' && checkedToday(task)" class="muted task-actions">今日已提交反馈</p>
          </article>
        </div>
      </section>
    </div>

    <el-dialog v-model="weightDialog" :title="store.isOwner ? `给${selectedPet?.name || '宠物'}记体重` : '记录体重'" width="min(440px, 92vw)">
      <el-form label-position="top" @submit.prevent="saveWeight">
        <el-form-item label="测量日期" required>
          <el-date-picker v-model="weightForm.measured_date" value-format="YYYY-MM-DD" :disabled-date="invalidWeightDate" />
        </el-form-item>
        <el-form-item label="体重 (kg)" required>
          <el-input-number v-model="weightForm.weight" :min="0.01" :max="200" :precision="2" :step="0.1" />
        </el-form-item>
        <el-form-item label="备注（选填）">
          <el-input v-model="weightForm.note" type="textarea" maxlength="500" rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button :disabled="saving" @click="weightDialog = false">取消</el-button>
        <el-button type="primary" :round="store.isOwner" :loading="saving" @click="saveWeight">{{ store.isOwner ? '记好啦' : '保存体重' }}</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="taskDialog" title="开具护理任务" width="min(520px, 92vw)">
      <el-form label-position="top" @submit.prevent="saveTask">
        <el-form-item label="任务类型">
          <el-radio-group v-model="taskForm.kind">
            <el-radio value="medicine">用药</el-radio>
            <el-radio value="followup">复诊</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="任务名称" required>
          <el-input v-model="taskForm.title" maxlength="100" />
        </el-form-item>
        <el-form-item :label="taskForm.kind === 'medicine' ? '用药医嘱' : '复诊事项'" required>
          <el-input
            v-model="taskForm.instruction"
            :placeholder="taskForm.kind === 'medicine' ? '填写看诊后确定的剂量、频次和注意事项' : '填写复诊安排和需携带的材料'"
            type="textarea" maxlength="500" rows="3"
          />
        </el-form-item>
        <div class="form-dates">
          <el-form-item :label="taskForm.kind === 'medicine' ? '开始日期' : '复诊日期'" required>
            <el-date-picker
              v-model="taskForm.start_date"
              value-format="YYYY-MM-DD"
              :disabled-date="taskForm.kind === 'followup' ? isPast : undefined"
            />
          </el-form-item>
          <el-form-item v-if="taskForm.kind === 'medicine'" label="结束日期" required>
            <el-date-picker v-model="taskForm.end_date" value-format="YYYY-MM-DD" :disabled-date="invalidTaskEndDate" />
          </el-form-item>
        </div>
      </el-form>
      <template #footer>
        <el-button :disabled="saving" @click="taskDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveTask">保存任务</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="feedbackDialog" :title="feedbackTitle" width="min(490px, 92vw)">
      <el-form label-position="top" @submit.prevent="saveFeedback">
        <p v-if="feedbackTask" class="feedback-task">{{ feedbackTask.title }}</p>
        <el-form-item :label="isReview ? '审核说明' : '反馈备注（选填）'" :required="isReview">
          <el-input
            v-model="feedbackNote" type="textarea" maxlength="500" rows="4" show-word-limit
            :placeholder="isReview ? '填写执行情况、复诊结果或跟进建议' : '可记录执行情况或想告诉医生的问题'"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button :disabled="saving" @click="feedbackDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveFeedback">{{ isReview ? '确认归档' : '确认提交' }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import * as echarts from '../utils/charts'
import { ElMessage } from 'element-plus'
import { API_BASE, addWeightRecord, checkInCareTask, createCareTask, getCareOverview, getCarePets, reviewCareTask } from '../api'
import { useUiStore, useUserStore } from '../store/user'
import { todayStr } from '../utils/date'

const route = useRoute()
const store = useUserStore()
const ui = useUiStore()
const pets = ref([])
const petId = ref(null)
const overview = ref(null)
const loading = ref(true)
const saving = ref(false)
const loadError = ref('')
const selectedPet = computed(() => pets.value.find(pet => pet.id === petId.value))
const today = computed(() => overview.value?.today || todayStr())
const portraitUrl = computed(() => selectedPet.value?.photo ? API_BASE + selectedPet.value.photo : '')
const portraitFailed = ref(false)
const petStickers = { 猫: '🐱', 狗: '🐶', 兔: '🐰', 鸟: '🐦', 仓鼠: '🐹', 龟: '🐢', 鱼: '🐠' }
const petSticker = computed(() => petStickers[selectedPet.value?.species] || '🐾')
const diaryDate = new Intl.DateTimeFormat('zh-CN', {
  timeZone: 'Asia/Shanghai',
  month: 'long',
  day: 'numeric',
  weekday: 'long'
})
const coverDate = computed(() => diaryDate.format(new Date(`${today.value}T00:00:00+08:00`)))
watch(portraitUrl, () => { portraitFailed.value = false })
const reviewDate = new Intl.DateTimeFormat('zh-CN', {
  timeZone: 'Asia/Shanghai',
  dateStyle: 'medium',
  timeStyle: 'short'
})

const weights = computed(() => overview.value?.weights ?? [])
const latestWeight = computed(() => weights.value.at(-1))
const displayWeight = computed(() => {
  const value = latestWeight.value?.weight ?? selectedPet.value?.weight
  return Number(value) > 0 ? formatWeight(value) : '—'
})
const weightChange = computed(() => {
  if (weights.value.length < 2) return null
  return Math.round((Number(latestWeight.value.weight) - Number(weights.value.at(-2).weight)) * 100) / 100
})
const showAllWeights = ref(false)
const recentWeights = computed(() => {
  const newest = [...weights.value].reverse()
  return showAllWeights.value ? newest : newest.slice(0, 5)
})
const chartEl = ref(null)
let chart
let resizeObserver

function formatWeight(value) {
  return Number(value).toFixed(2)
}

function renderChart() {
  if (!chart || !chartEl.value) return
  const palette = getComputedStyle(chartEl.value)
  const color = name => palette.getPropertyValue(name).trim()
  chart.setOption({
    animation: !window.matchMedia('(prefers-reduced-motion: reduce)').matches,
    animationDuration: 300,
    textStyle: { color: color('--color-text-secondary') },
    tooltip: { trigger: 'axis' },
    grid: { top: 30, bottom: 10, left: 10, right: 15, containLabel: true },
    xAxis: {
      type: 'time',
      axisLabel: { formatter: '{MM}-{dd}', hideOverlap: true },
      axisLine: { lineStyle: { color: color('--color-border') } }
    },
    yAxis: {
      type: 'value',
      name: 'kg',
      minInterval: 0.01,
      scale: true,
      splitLine: { lineStyle: { color: color('--color-border') } }
    },
    series: [{
      name: '体重',
      type: 'line',
      symbolSize: 7,
      data: weights.value.map(entry => [entry.measured_date, Number(entry.weight)]),
      itemStyle: { color: color('--color-secondary-dark') },
      areaStyle: { opacity: 0.14 }
    }]
  })
}

watch(chartEl, element => {
  if (!element) {
    disposeChart()
    return
  }
  chart = echarts.init(element)
  renderChart()
  resizeObserver = new ResizeObserver(() => chart?.resize())
  resizeObserver.observe(element)
}, { flush: 'post' })
watch([weights, () => ui.isDark], renderChart, { flush: 'post' })

function disposeChart() {
  resizeObserver?.disconnect()
  chart?.dispose()
  resizeObserver = null
  chart = null
}

const tasks = computed(() => overview.value?.tasks ?? [])
const activeTasks = computed(() => {
  const active = tasks.value.filter(task => task.status === 'active')
  if (store.isOwner) active.sort((left, right) => Number(right.can_checkin) - Number(left.can_checkin))
  return active
})
const todayCareCount = computed(() => activeTasks.value.filter(task => task.can_checkin).length)
const reviewedTasks = computed(() => tasks.value.filter(task => task.status === 'reviewed').reverse())
const taskFilter = ref('active')
const visibleTasks = computed(() => taskFilter.value === 'active' ? activeTasks.value : reviewedTasks.value)
const routinePanel = ref(null)
const taskEmptyText = computed(() => {
  if (store.isOwner) return taskFilter.value === 'active' ? '暂时没有用药或复诊安排' : '照护结束后会留在这里'
  return taskFilter.value === 'active' ? '暂无待处理任务' : '暂无归档任务'
})
const canCreateTask = computed(() => store.isDoctor)

function showTodayCare() {
  taskFilter.value = 'active'
  routinePanel.value?.scrollIntoView({ block: 'start' })
  routinePanel.value?.focus({ preventScroll: true })
}

function checkedToday(task) {
  return task.checkins.some(entry => entry.check_date === today.value)
}

function taskStatus(task) {
  if (task.status === 'reviewed') return { type: 'success', label: store.isOwner ? '已结束' : '已归档' }
  if (task.checkins.length >= task.expected) return { type: 'success', label: store.isOwner ? '已完成打卡' : '待审核' }
  if (task.overdue) return { type: 'danger', label: store.isOwner ? '已过计划日期' : '逾期' }
  if (task.start_date > today.value) return { type: 'info', label: '未开始' }
  return { type: 'warning', label: '进行中' }
}

let requestId = 0

async function loadPets() {
  const currentRequest = ++requestId
  loading.value = true
  loadError.value = ''
  try {
    const list = await getCarePets()
    if (currentRequest !== requestId) return
    pets.value = list

    const requested = Number(route.query.pet)
    const target = list.find(pet => pet.id === requested) || list[0]
    petId.value = target?.id ?? null
    if (target) {
      const loaded = await loadOverview()
      if (loaded && store.isOwner && requested === target.id && route.query.entry === 'weight') openWeight()
    }
  } catch {
    if (currentRequest === requestId) loadError.value = '宠物列表加载失败'
  } finally {
    if (currentRequest === requestId) loading.value = false
  }
}

async function loadOverview() {
  const pet = petId.value
  if (!pet) return
  const currentRequest = ++requestId
  loading.value = !overview.value
  loadError.value = ''
  try {
    const result = await getCareOverview(pet)
    if (currentRequest !== requestId) return false
    overview.value = result
    return true
  } catch {
    if (currentRequest === requestId) {
      overview.value = null
      loadError.value = '成长与诊后数据加载失败'
    }
  } finally {
    if (currentRequest === requestId) loading.value = false
  }
}

function selectPet() {
  overview.value = null
  showAllWeights.value = false
  taskFilter.value = 'active'
  loadOverview()
}

async function submit(operation, onSuccess) {
  if (saving.value) return
  saving.value = true
  try {
    const result = await operation()
    onSuccess()
    ElMessage.success(result.msg)
    await loadOverview()
  } catch {
    // 请求拦截器已显示错误。保留表单内容供用户修改或重试。
  } finally {
    saving.value = false
  }
}

const weightForm = ref({})
const weightDialog = ref(false)

function openWeight() {
  weightForm.value = { measured_date: today.value, weight: undefined, note: '' }
  weightDialog.value = true
}

function invalidWeightDate(date) {
  const selected = dateString(date)
  const birthday = selectedPet.value?.birthday
  return selected > today.value || Boolean(birthday && selected < birthday)
}

function dateString(date) {
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${date.getFullYear()}-${month}-${day}`
}

function saveWeight() {
  const { measured_date, weight, note } = weightForm.value
  if (!measured_date || !(weight >= 0.01 && weight <= 200)) {
    ElMessage.warning('请选择测量日期并填写有效体重')
    return
  }
  submit(
    () => addWeightRecord(petId.value, { measured_date, weight, note: note.trim() }),
    () => { weightDialog.value = false }
  )
}

const taskForm = ref({})
const taskDialog = ref(false)

function openTask() {
  taskForm.value = { kind: 'medicine', title: '', instruction: '', start_date: today.value, end_date: today.value }
  taskDialog.value = true
}

function isPast(date) {
  return dateString(date) < today.value
}

function invalidTaskEndDate(date) {
  return isPast(date) || dateString(date) < taskForm.value.start_date
}

function saveTask() {
  const { kind, title, instruction, start_date } = taskForm.value
  const end_date = kind === 'followup' ? start_date : taskForm.value.end_date
  if (!title.trim() || !instruction.trim() || !start_date || !end_date) {
    ElMessage.warning('请填写任务名称、医嘱和日期')
    return
  }
  if (end_date < start_date) {
    ElMessage.warning('结束日期不能早于开始日期')
    return
  }
  if (end_date < today.value) {
    ElMessage.warning('任务结束日期不能早于今天')
    return
  }
  submit(
    () => createCareTask(petId.value, { kind, title: title.trim(), instruction: instruction.trim(), start_date, end_date }),
    () => {
      taskDialog.value = false
      taskFilter.value = 'active'
    }
  )
}

const feedbackTask = ref(null)
const isReview = ref(false)
const feedbackNote = ref('')
const feedbackDialog = ref(false)
const feedbackTitle = computed(() => {
  if (isReview.value) return '审核并归档'
  return feedbackTask.value?.kind === 'followup' ? '提交复诊反馈' : '今日用药打卡'
})

function openFeedback(task, review) {
  feedbackTask.value = task
  isReview.value = review
  feedbackNote.value = ''
  feedbackDialog.value = true
}

function saveFeedback() {
  const note = feedbackNote.value.trim()
  if (isReview.value && !note) {
    ElMessage.warning('请填写审核说明')
    return
  }
  const id = feedbackTask.value.id
  const action = isReview.value ? reviewCareTask : checkInCareTask
  submit(() => action(id, { note }), () => { feedbackDialog.value = false })
}

onMounted(loadPets)
onBeforeUnmount(() => {
  requestId += 1
  disposeChart()
})
</script>

<style scoped>
.care-page {
  display: grid;
  container-type: inline-size;
  gap: 20px;
  width: 100%;
  max-width: 1380px;
  margin-inline: auto;
  color: var(--color-text);
}
.care-header, .care-panel {
  min-width: 0;
  border: 1px solid var(--color-border);
  border-radius: 18px;
  background: var(--color-bg-card);
  box-shadow: 0 2px 8px rgb(40 29 15 / 4%);
}
.care-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 20px 24px;
  background: linear-gradient(100deg, color-mix(in srgb, var(--color-primary-light) 22%, var(--color-bg-card)), var(--color-bg-card) 60%);
}
.pet-heading, .panel-heading, .panel-heading h2 {
  display: flex;
  align-items: center;
  gap: 12px;
}
.care-icon {
  display: grid;
  flex: 0 0 48px;
  place-items: center;
  height: 48px;
  background: var(--color-primary-light);
  color: #98531c;
  border-radius: 15px;
  font-size: 21px;
}
.eyebrow, .muted {
  color: var(--color-text-secondary);
  font-size: 13px;
}
.care-header h1 {
  margin-block: 2px;
  font-size: clamp(22px, 3vw, 29px);
  font-weight: 700;
  overflow-wrap: anywhere;
}
.pet-picker {
  width: 190px;
  max-width: 100%;
}
.cover-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 10px;
}
.care-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  align-items: start;
  gap: 20px;
}
.care-panel {
  padding: clamp(16px, 2vw, 25px);
}
.panel-heading {
  justify-content: space-between;
  flex-wrap: wrap;
  margin-bottom: 15px;
}
.panel-heading h2 {
  font-size: 17px;
  font-weight: 700;
}
.panel-heading h2 i, .care-link {
  color: var(--color-primary-dark);
}
.care-link:hover {
  text-decoration: underline;
}
.weight-summary {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(90px, 1fr));
  gap: 12px;
  padding: 14px;
  background: var(--color-bg);
  border-radius: 13px;
}
.weight-summary dt {
  color: var(--color-text-secondary);
  font-size: 12px;
}
.weight-summary dd {
  font-size: clamp(21px, 2vw, 27px);
  font-variant-numeric: tabular-nums;
  font-weight: 700;
}
.weight-summary dd span {
  color: var(--color-text-secondary);
  font-size: 13px;
  font-weight: 500;
}
.weight-summary dd time {
  display: block;
  color: var(--color-text-secondary);
  font-size: 12px;
  font-weight: 400;
}
.weight-chart {
  height: 230px;
  width: 100%;
  margin-block: 8px;
}
.section-label {
  margin: 8px 0 4px;
  font-weight: 600;
}
.weight-list li {
  display: flex;
  justify-content: space-between;
  align-items: start;
  gap: 10px;
  padding-block: 10px;
  border-top: 1px solid var(--color-border);
  font-size: 14px;
}
.weight-list strong {
  white-space: nowrap;
}
.entry-note {
  margin-top: 3px;
  overflow-wrap: anywhere;
}
.panel-empty {
  padding: 30px 5px;
  text-align: center;
  color: var(--color-text-secondary);
}
.task-list {
  display: grid;
  gap: 12px;
}
.task-card {
  padding: 14px;
  border: 1px solid var(--color-border);
  border-radius: 12px;
}
.task-title, .progress-label {
  display: flex;
  justify-content: space-between;
  align-items: start;
  gap: 8px;
}
.task-title h3 {
  font-size: 15px;
  font-weight: 700;
  overflow-wrap: anywhere;
}
.task-kind {
  color: var(--color-text-secondary);
  font-size: 12px;
}
.task-date {
  margin-top: 4px;
}
.task-instructions, .review-note p, .task-details span {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.task-instructions {
  margin: 9px 0 13px;
  font-size: 14px;
}
.progress-label {
  margin-bottom: 5px;
  color: var(--color-text-secondary);
  font-size: 12px;
}
.task-details, .task-actions, .review-note {
  margin-top: 11px;
  font-size: 13px;
}
.task-details summary {
  cursor: pointer;
  color: var(--color-text-secondary);
}
.task-details li {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: 8px;
  margin-top: 6px;
}
.task-details time {
  color: var(--color-text-secondary);
}
.review-note {
  padding: 9px;
  border-radius: 8px;
  background: var(--color-bg);
}
.review-note time {
  margin-inline-start: 8px;
}
.form-dates {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 12px;
}
.form-dates :deep(.el-date-editor) {
  max-width: 100%;
}
.feedback-task {
  margin: 0 0 12px;
  font-weight: 600;
  overflow-wrap: anywhere;
}
.owner-diary {
  max-width: 1140px;
  gap: 24px;
  --diary-peach: color-mix(in srgb, var(--color-primary) 17%, var(--color-bg-card));
  --diary-mint: color-mix(in srgb, var(--color-secondary) 16%, var(--color-bg-card));
}
.owner-diary .care-header {
  padding: clamp(20px, 4vw, 42px);
  border-radius: 26px;
  background:
    radial-gradient(ellipse at 93% 12%, var(--diary-mint), transparent 66%),
    linear-gradient(110deg, var(--diary-peach), var(--color-bg-card) 76%);
}
.owner-diary .pet-heading {
  gap: clamp(14px, 3vw, 25px);
  min-width: 0;
}
.diary-portrait {
  display: grid;
  place-items: center;
  flex: 0 0 auto;
  width: clamp(64px, 9vw, 104px);
  aspect-ratio: 1;
  overflow: hidden;
  border: 4px solid var(--color-bg-card);
  border-radius: 44% 46% 42% 46%;
  background: var(--diary-mint);
  box-shadow: 0 5px 15px rgb(55 39 22 / 9%);
  transform: rotate(-4deg);
  font-size: clamp(26px, 4vw, 50px);
}
.diary-portrait img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transform: rotate(4deg) scale(1.1);
}
.diary-date {
  display: block;
  color: var(--color-text-secondary);
  font-size: 13px;
}
.owner-diary .care-header h1 {
  margin-block: 5px;
  font-size: clamp(23px, 3.7vw, 40px);
  line-height: 1.2;
}
.diary-today {
  color: var(--color-text);
  cursor: pointer;
  font-size: 13px;
  text-decoration: underline;
  text-underline-offset: 3px;
}
.diary-today i { margin-inline-start: 4px; }
.owner-diary .cover-actions {
  flex-shrink: 0;
}
.owner-diary .cover-plus {
  margin-inline-end: 6px;
}
.owner-diary .pet-picker {
  width: 158px;
}
.owner-diary .pet-picker :deep(.el-select__wrapper) {
  min-height: 38px;
  border-radius: 999px;
  background: var(--color-bg-card);
  box-shadow: 0 0 0 1px var(--color-border) inset;
}
.owner-diary .pet-picker :deep(.el-select__wrapper.is-focused) {
  box-shadow: 0 0 0 2px var(--color-primary-dark) inset;
}
.owner-diary :deep(.el-button--primary.is-round) {
  min-height: 38px;
  --el-button-text-color: #39281d;
  --el-button-hover-text-color: #39281d;
  --el-button-active-text-color: #39281d;
  --el-button-bg-color: #ffc98b;
  --el-button-border-color: #ffc98b;
  --el-button-hover-bg-color: #ffdbab;
  --el-button-hover-border-color: #ffdbab;
  --el-button-active-bg-color: #f8ba78;
  --el-button-active-border-color: #f8ba78;
  font-weight: 700;
}
.owner-diary .care-grid {
  grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
  gap: 24px;
}
.owner-diary .care-panel {
  border-radius: 24px;
}
.owner-diary .routine-panel {
  scroll-margin-top: 94px;
}
.owner-diary .has-care-today .routine-panel {
  border-color: color-mix(in srgb, var(--color-secondary-dark) 41%, var(--color-border));
}
.owner-diary .panel-heading h2 {
  font-size: 20px;
}
.owner-diary .weight-summary {
  padding: 17px;
  border-radius: 17px;
  background: var(--diary-mint);
}
.owner-diary .section-label {
  font-size: 15px;
}
.owner-diary .weight-list li {
  position: relative;
  padding-inline-start: 19px;
  border-top-style: dashed;
}
.owner-diary .weight-list li::before {
  position: absolute;
  top: 17px;
  left: 2px;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--color-secondary-dark);
  content: '';
}
.owner-diary .panel-empty {
  padding: 24px 12px;
}
.owner-diary .panel-empty .empty-icon {
  display: inline-grid;
  width: 42px;
  height: 42px;
  margin-bottom: 8px;
  place-items: center;
  border-radius: 14px;
  background: var(--diary-peach);
  color: var(--color-text-secondary);
}
.owner-diary .task-tabs :deep(.el-tabs__nav-wrap::after),
.owner-diary .task-tabs :deep(.el-tabs__active-bar) {
  display: none;
}
.owner-diary .task-tabs :deep(.el-tabs__nav) {
  display: flex;
  gap: 4px;
  padding: 4px;
  border-radius: 999px;
  background: var(--color-bg);
}
.owner-diary .task-tabs :deep(.el-tabs__item) {
  min-height: 32px;
  height: auto;
  padding: 4px 13px;
  border-radius: 999px;
  color: var(--color-text-secondary);
  line-height: 1.3;
}
.owner-diary .task-tabs :deep(.el-tabs__item.is-active) {
  background: var(--diary-mint);
  color: var(--color-text);
  font-weight: 700;
}
.owner-diary .task-card {
  padding: 17px;
  border-radius: 17px;
  background: color-mix(in srgb, var(--color-bg) 55%, var(--color-bg-card));
}
.owner-diary .task-kind {
  display: inline-block;
  margin-bottom: 4px;
  padding: 2px 8px;
  border-radius: 999px;
  background: var(--diary-peach);
}
@container (max-width: 800px) {
  .care-grid { grid-template-columns: 1fr; }
  .owner-diary .care-grid { grid-template-columns: 1fr; }
  .owner-diary .care-header { flex-wrap: wrap; padding: 20px; }
  .owner-diary .cover-actions { justify-content: flex-start; }
}
@container (max-width: 520px) {
  .care-header { flex-wrap: wrap; padding: 15px; }
  .pet-picker { width: 100%; }
  .cover-actions { justify-content: flex-start; width: 100%; }
  .weight-summary { grid-template-columns: repeat(auto-fit, minmax(75px, 1fr)); }
}
</style>
