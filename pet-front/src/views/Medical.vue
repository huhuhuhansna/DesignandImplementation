<template>
  <div class="space-y-4">
    <!-- 选择宠物 + 操作条 -->
    <div class="flex flex-wrap items-center gap-3 rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-4 shadow-sm">
      <div class="flex min-w-0 max-w-full items-center gap-2">
        <i class="fa-solid fa-paw text-[var(--color-primary)]" />
        <span class="shrink-0 text-sm text-[var(--color-text-secondary)]">当前宠物</span>
        <el-select v-model="petId" style="width: 10rem; min-width: 0" size="large" aria-label="当前宠物" placeholder="选择宠物" @change="load">
          <el-option v-for="p in pets" :key="p.id" :label="p.name" :value="p.id" />
        </el-select>
      </div>
      <el-button v-if="store.isDoctor" type="primary" size="large" :disabled="!petId" @click="openAdd">
        <i class="fa-solid fa-plus mr-1" />录入病历
      </el-button>
      <span class="ml-auto text-xs text-[var(--color-text-muted)]">共 {{ list.length }} 条病历</span>
    </div>

    <!-- 空状态 -->
    <el-alert v-if="loadFailed" type="error" title="病历暂时无法加载" :closable="false" />
    <p v-else-if="loading" class="py-8 text-center text-sm" role="status">正在加载病历…</p>
    <el-empty v-else-if="!petId" description="先选一只宠物">
      <template #image><i class="fa-solid fa-stethoscope text-6xl text-[var(--color-primary)]/30" /></template>
    </el-empty>
    <el-empty v-else-if="!list.length" description="还没有病历记录">
      <template #image><i class="fa-solid fa-file-medical text-6xl text-[var(--color-primary)]/30" /></template>
    </el-empty>

    <!-- 卡片列表 -->
    <div v-else class="space-y-3">
      <div
        v-for="m in list"
        :key="m.id"
        class="rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-4 shadow-sm transition-all hover:-translate-y-0.5 hover:shadow-lg"
      >
        <div class="flex flex-wrap items-start justify-between gap-3">
          <div class="flex items-center gap-3">
            <div class="flex h-10 w-10 items-center justify-center rounded-xl bg-[var(--color-secondary-light)] text-[var(--color-secondary-dark)]">
              <i class="fa-solid fa-file-medical" />
            </div>
            <div>
              <h4 class="font-semibold text-[var(--color-text)]">{{ m.diagnosis || '待确认诊断' }}</h4>
              <p class="text-xs text-[var(--color-text-muted)]">
                {{ m.visit_date }} · {{ m.doctor_name || '未记录医生' }}
                <span v-if="m.cost > 0" class="ml-2 text-[var(--color-warning)] font-medium">¥{{ m.cost }}</span>
              </p>
            </div>
          </div>
          <div class="flex flex-wrap gap-2">
            <el-button size="small" type="success" :loading="aiLoadingId === m.id" @click="genSummary(m)">
              <i class="fa-solid fa-wand-magic-sparkles mr-1" />AI 摘要
            </el-button>
            <el-button v-if="canEdit(m)" size="small" @click="openEdit(m)"><i class="fa-solid fa-pen mr-1" />编辑</el-button>
            <el-button v-if="canEdit(m)" size="small" type="danger" text @click="del(m)"><i class="fa-solid fa-trash mr-1" />删除</el-button>
          </div>
        </div>
        <div class="mt-3 grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
          <div class="rounded-lg bg-[var(--color-bg-elevated)] p-3">
            <span class="text-[var(--color-text-muted)]">症状</span>
            <p class="mt-1 text-[var(--color-text)]">{{ m.symptom || '-' }}</p>
          </div>
          <div class="rounded-lg bg-[var(--color-bg-elevated)] p-3">
            <span class="text-[var(--color-text-muted)]">治疗方案</span>
            <p class="mt-1 text-[var(--color-text)]">{{ m.treatment || '-' }}</p>
          </div>
          <div v-if="m.medicine" class="rounded-lg bg-[var(--color-bg-elevated)] p-3 sm:col-span-2">
            <span class="text-[var(--color-text-muted)]">用药</span>
            <p class="mt-1 text-[var(--color-text)]">{{ m.medicine }}</p>
          </div>
        </div>
      </div>
    </div>

    <!-- 录入弹窗 -->
    <el-dialog v-model="dialog" :title="form.id ? '编辑病历' : '录入病历'" width="560px">
      <el-form :model="form" label-position="top">
        <el-form-item label="就诊日期">
          <el-date-picker v-model="form.visit_date" type="date" value-format="YYYY-MM-DD" class="w-full" size="large" />
        </el-form-item>
        <el-form-item label="症状">
          <el-input v-model="form.symptom" type="textarea" :rows="2" maxlength="500" />
        </el-form-item>
        <el-form-item label="诊断">
          <el-input v-model="form.diagnosis" type="textarea" :rows="2" maxlength="500" />
        </el-form-item>
        <el-form-item label="治疗方案">
          <el-input v-model="form.treatment" type="textarea" :rows="2" />
        </el-form-item>
        <div class="grid grid-cols-2 gap-3">
          <el-form-item label="用药">
            <el-input v-model="form.medicine" size="large" maxlength="500" />
          </el-form-item>
          <el-form-item label="费用 (¥)">
            <el-input-number v-model="form.cost" :min="0" :max="99999999.99" :precision="2" class="w-full" size="large" />
          </el-form-item>
        </div>
      </el-form>
      <template #footer>
        <el-button @click="dialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </template>
    </el-dialog>

    <!-- AI 摘要 -->
    <el-dialog v-model="sumDialog" title="AI 病历摘要（仅供参考）" width="560px">
      <div class="whitespace-pre-wrap leading-relaxed text-sm text-[var(--color-text)]">{{ sumText }}</div>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  addMedical, aiSummary, deleteMedical, getMedicals, getPets, updateMedical
} from '../api'
import { useUserStore } from '../store/user'
import { todayStr } from '../utils/date'

const route = useRoute()
const store = useUserStore()

const pets = ref([])
const petId = ref(null)
const list = ref([])
const dialog = ref(false)
const sumDialog = ref(false)
const sumText = ref('')
const aiLoadingId = ref(null)
const loading = ref(true)
const loadFailed = ref(false)
const saving = ref(false)
let loadVersion = 0

const form = reactive({
  id: null, pet_id: null, visit_date: '', symptom: '',
  diagnosis: '', treatment: '', medicine: '', cost: 0
})

function canEdit(row) {
  if (store.isAdmin) return true
  if (store.isDoctor) return row.doctor_id === store.user?.id
  return false
}

async function load() {
  const id = petId.value
  const version = ++loadVersion
  loading.value = true
  loadFailed.value = false
  list.value = []
  try {
    const records = id ? await getMedicals(id) : []
    if (version === loadVersion) list.value = records
  } catch {
    if (version === loadVersion) loadFailed.value = true
  } finally {
    if (version === loadVersion) loading.value = false
  }
}

function openAdd() {
  Object.assign(form, {
    id: null, pet_id: petId.value, visit_date: todayStr(),
    symptom: '', diagnosis: '', treatment: '', medicine: '', cost: 0
  })
  dialog.value = true
}
function openEdit(row) {
  Object.assign(form, row); form.pet_id = petId.value; dialog.value = true
}

async function save() {
  if (saving.value) return
  if (!form.visit_date) { ElMessage.warning('就诊日期必填'); return }
  saving.value = true
  try {
    if (form.id) await updateMedical(form.id, form)
    else await addMedical(form)
    ElMessage.success('保存成功')
    dialog.value = false
    await load()
  } finally {
    saving.value = false
  }
}
async function del(row) {
  await ElMessageBox.confirm('确定删除这条病历？', '提示', { type: 'warning' })
  await deleteMedical(row.id); ElMessage.success('已删除'); load()
}

async function genSummary(row) {
  aiLoadingId.value = row.id
  try {
    if (row.ai_summary) {
      sumText.value = row.ai_summary
      sumDialog.value = true
      return
    }
    const res = await aiSummary({ record_id: row.id })
    if (!res.ok) { ElMessage.warning('AI 服务暂时不可用，请检查 Ollama 是否启动'); return }
    sumText.value = res.answer
    sumDialog.value = true
    load()
  } finally {
    aiLoadingId.value = null
  }
}

onMounted(async () => {
  try {
    pets.value = await getPets()
    const requested = Number(route.query.petId)
    petId.value = pets.value.find(pet => pet.id === requested)?.id ?? pets.value[0]?.id ?? null
    await load()
  } catch {
    loadFailed.value = true
    loading.value = false
  }
})
</script>
