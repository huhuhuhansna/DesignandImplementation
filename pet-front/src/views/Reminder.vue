<template>
  <div class="space-y-4">
    <!-- 顶部操作条 -->
    <div class="flex flex-wrap items-center gap-3 rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-4 shadow-sm">
      <div class="flex rounded-xl bg-[var(--color-bg-elevated)] p-1">
        <button
          v-for="opt in tabs"
          :key="opt.value"
          :class="[
            'flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium transition-all',
            status === opt.value ? 'bg-[var(--color-primary)] text-white shadow' : 'text-[var(--color-text-secondary)] hover:text-[var(--color-text)]'
          ]"
          @click="status = opt.value; load()"
        >
          <i :class="opt.icon" />{{ opt.label }}
        </button>
      </div>
      <button
        v-if="unreadCount > 0"
        class="inline-flex items-center gap-2 rounded-xl border border-[var(--color-border)] px-3 py-2 text-sm hover:bg-[var(--color-bg-elevated)] transition-colors"
        @click="doReadAll"
      >
        <i class="fa-solid fa-check-double" />{{ store.isAdmin ? '全站标为已读' : '全部已读' }}
      </button>
      <el-button type="primary" size="large" class="ml-auto" @click="openAdd">
        <i class="fa-solid fa-plus mr-1" />新建提醒
      </el-button>
    </div>

    <!-- 空状态 -->
    <el-alert v-if="loadFailed" type="error" title="提醒暂时无法加载" :closable="false" />
    <p v-else-if="loading" class="py-8 text-center text-sm" role="status">正在加载提醒…</p>
    <el-empty v-else-if="!list.length" :description="emptyDesc">
      <template #image><i class="fa-solid fa-bell text-6xl text-[var(--color-primary)]/30" /></template>
    </el-empty>

    <!-- 提醒列表 -->
    <div v-else class="space-y-3">
      <div
        v-for="r in list"
        :key="r.id"
        :class="[
          'relative rounded-2xl border bg-[var(--color-bg-card)] p-4 shadow-sm transition-all hover:-translate-y-0.5 hover:shadow-lg',
          !r.status ? 'border-[var(--color-warning)]/50 ring-1 ring-[var(--color-warning)]/20' : 'border-[var(--color-border)]'
        ]"
      >
        <div class="flex flex-wrap items-start justify-between gap-3">
          <div class="flex items-start gap-3">
            <div
              :class="[
                'flex h-10 w-10 shrink-0 items-center justify-center rounded-xl',
                r.status ? 'bg-[var(--color-secondary-light)] text-[var(--color-secondary-dark)]' : 'bg-[var(--color-warning)]/15 text-[var(--color-warning)]'
              ]"
            >
              <i :class="typeIcon(r.type)" />
            </div>
            <div>
              <div class="flex items-center gap-2">
                <h4 class="font-semibold text-[var(--color-text)]">{{ r.title }}</h4>
                <el-tag :type="typeTag(r.type)" size="small" effect="light">
                  {{ typeName(r.type) }}
                </el-tag>
                <span v-if="!r.status" class="rounded-full bg-[var(--color-danger)]/10 px-2 py-0.5 text-[10px] text-[var(--color-danger)] animate-pulse">
                  未读
                </span>
              </div>
              <p class="mt-1 text-sm text-[var(--color-text-secondary)]">{{ r.content }}</p>
              <div class="mt-2 flex flex-wrap gap-3 text-xs text-[var(--color-text-muted)]">
                <span><i class="fa-solid fa-calendar mr-1" />{{ r.remind_date }}</span>
                <span v-if="r.pet_name"><i class="fa-solid fa-paw mr-1" />{{ r.pet_name }}</span>
                <span><i class="fa-solid mr-1" :class="r.source === 'auto' ? 'fa-robot' : 'fa-user-pen'" />{{ r.source === 'auto' ? '系统自动' : '手动创建' }}</span>
              </div>
            </div>
          </div>

          <div class="flex gap-2">
            <el-button v-if="!r.status" size="small" type="success" @click="doRead(r)">
              <i class="fa-solid fa-check mr-1" />标记完成
            </el-button>
            <el-button size="small" type="danger" text @click="del(r)">
              <i class="fa-solid fa-trash mr-1" />删除
            </el-button>
          </div>
        </div>
      </div>
    </div>

    <!-- 新建提醒弹窗 -->
    <el-dialog v-model="dialog" title="新建提醒" width="480px">
      <el-form :model="form" label-position="top">
        <p v-if="!store.isOwner" class="mb-3 text-sm text-[var(--color-text-secondary)]">提醒会显示在宠物主人的「小提醒」里。</p>
        <el-form-item label="宠物">
          <el-select v-model="form.pet_id" class="w-full" size="large" placeholder="选择宠物">
            <el-option v-for="p in pets" :key="p.id" :label="p.name" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="form.type" class="w-full" size="large">
            <el-option label="疫苗" value="vaccine" />
            <el-option label="体检" value="checkup" />
            <el-option label="驱虫" value="deworm" />
            <el-option label="其他" value="other" />
          </el-select>
        </el-form-item>
        <el-form-item label="标题">
          <el-input v-model.trim="form.title" size="large" maxlength="100" placeholder="例如：该做年度体检了" />
        </el-form-item>
        <el-form-item label="内容">
          <el-input v-model="form.content" type="textarea" :rows="3" maxlength="500" />
        </el-form-item>
        <el-form-item label="提醒日期">
          <el-date-picker v-model="form.remind_date" type="date" value-format="YYYY-MM-DD" class="w-full" size="large" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  addReminder, deleteReminder, getReminderPets, getReminders, readAll, readReminder
} from '../api'
import { todayStr } from '../utils/date'
import { useUserStore } from '../store/user'

const store = useUserStore()
const list = ref([])
const pets = ref([])
const status = ref(-1)
const dialog = ref(false)
const unreadCount = ref(0)
const loading = ref(true)
const loadFailed = ref(false)
const saving = ref(false)
let loadVersion = 0

const tabs = [
  { label: '全部', value: -1, icon: 'fa-solid fa-list' },
  { label: '未读', value: 0, icon: 'fa-solid fa-bell' },
  { label: '已读', value: 1, icon: 'fa-solid fa-circle-check' }
]

const form = reactive({
  pet_id: null, type: 'checkup', title: '', content: '', remind_date: todayStr()
})

const emptyDesc = computed(() => {
  const m = { '-1': '暂无提醒', 0: '没有未读提醒', 1: '还没有已读提醒' }
  return m[String(status.value)] || '暂无提醒'
})

const typeName = t => ({ vaccine: '疫苗', checkup: '体检', deworm: '驱虫', other: '其他' })[t] || t
const typeIcon = t => ({ vaccine: 'fa-solid fa-syringe', checkup: 'fa-solid fa-stethoscope', deworm: 'fa-solid fa-bug', other: 'fa-solid fa-bell' })[t] || 'fa-solid fa-bell'
const typeTag = t => ({ vaccine: 'warning', checkup: 'success', deworm: 'danger', other: 'info' })[t]

async function load() {
  const version = ++loadVersion
  const filter = status.value
  loading.value = true
  loadFailed.value = false
  try {
    const rows = await getReminders()
    if (version !== loadVersion) return
    list.value = filter < 0 ? rows : rows.filter(row => row.status === filter)
    unreadCount.value = rows.filter(row => row.status === 0).length
  } catch {
    if (version === loadVersion) loadFailed.value = true
  } finally {
    if (version === loadVersion) loading.value = false
  }
}

function openAdd() {
  if (!pets.value.length) { ElMessage.warning('没有可选的宠物'); return }
  Object.assign(form, {
    pet_id: pets.value[0].id, type: 'checkup',
    title: '', content: '', remind_date: todayStr()
  })
  dialog.value = true
}

async function save() {
  if (saving.value) return
  if (!form.pet_id) { ElMessage.warning('先选宠物'); return }
  if (!form.title) { ElMessage.warning('标题不能为空'); return }
  if (!form.remind_date) { ElMessage.warning('提醒日期不能为空'); return }
  saving.value = true
  try {
    await addReminder(form)
    ElMessage.success('添加成功')
    dialog.value = false
    await refreshReminders()
  } finally {
    saving.value = false
  }
}

async function refreshReminders() {
  window.dispatchEvent(new Event('pet-reminder:changed'))
  await load()
}

async function doRead(row) {
  await readReminder(row.id)
  await refreshReminders()
}

async function doReadAll() {
  if (store.isAdmin) {
    try {
      await ElMessageBox.confirm('这会把所有宠物主人的未读提醒一并标为已读。', '全站标为已读', { type: 'warning' })
    } catch {
      return
    }
  }
  await readAll()
  ElMessage.success('已全部标记为已读')
  await refreshReminders()
}

async function del(row) {
  await deleteReminder(row.id)
  ElMessage.success('已删除')
  await refreshReminders()
}

onMounted(() => {
  getReminderPets().then(rows => { pets.value = rows }).catch(() => {})
  load()
})
</script>
