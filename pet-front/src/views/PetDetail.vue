<template>
  <div v-if="pet" class="space-y-5">
    <!-- 返回 + 头部 -->
    <div class="flex items-center gap-3">
      <button
        class="flex h-10 w-10 items-center justify-center rounded-xl border border-[var(--color-border)] hover:bg-[var(--color-bg-elevated)] transition-colors"
        @click="$router.back()"
      >
        <i class="fa-solid fa-arrow-left" />
      </button>
      <h2 class="text-lg font-bold">宠物档案详情</h2>
    </div>

    <!-- 宠物头部资料卡 -->
    <div class="rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-5 shadow-sm">
      <div class="flex flex-col sm:flex-row items-start sm:items-center gap-5">
        <!-- 头像 -->
        <div class="relative flex h-24 w-24 shrink-0 items-center justify-center overflow-hidden rounded-2xl bg-gradient-to-br from-[var(--color-primary-light)] to-[var(--color-secondary-light)]">
          <img
            v-if="pet.photo"
            :src="API_BASE + pet.photo"
            class="h-full w-full object-cover"
          />
          <i v-else class="fa-solid fa-paw text-3xl text-[var(--color-primary)]" />
          <el-upload
            v-if="!store.isDoctor"
            class="absolute bottom-0 right-0"
            :show-file-list="false"
            :http-request="doUpload"
            accept="image/*"
          >
            <button
              class="flex h-7 w-7 items-center justify-center rounded-full bg-[var(--color-primary)] text-white shadow-md hover:bg-[var(--color-primary-dark)]"
              title="上传照片"
            >
              <i class="fa-solid fa-camera text-xs" />
            </button>
          </el-upload>
        </div>

        <!-- 主信息 -->
        <div class="flex-1 min-w-0">
          <div class="flex items-center gap-2 mb-2">
            <h3 class="text-xl font-bold">{{ pet.name }}</h3>
            <span class="rounded-full bg-[var(--color-primary-light)] px-2 py-0.5 text-xs text-[var(--color-primary-dark)]">
              {{ pet.species }}
            </span>
            <span v-if="pet.sex" class="rounded-full bg-[var(--color-secondary-light)] px-2 py-0.5 text-xs text-[var(--color-secondary-dark)]">
              {{ pet.sex }}
            </span>
          </div>
          <p class="text-sm text-[var(--color-text-secondary)]">
            {{ pet.breed || '未登记品种' }} · {{ ageText }}
          </p>
          <div class="mt-3 grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3 text-xs">
            <div class="info-chip"><i class="fa-solid fa-weight-hanging" />{{ pet.weight }} kg</div>
            <div class="info-chip"><i class="fa-solid fa-cake-candles" />{{ pet.birthday || '未登记生日' }}</div>
            <div class="info-chip"><i class="fa-solid fa-user-doctor" />{{ pet.doctor_name || '未分配医生' }}</div>
            <div class="info-chip col-span-2 sm:col-span-2 lg:col-span-2">
              <i class="fa-solid fa-user" />主人：{{ pet.owner_name || '-' }}
            </div>
          </div>
        </div>
      </div>
      <p v-if="pet.remark" class="mt-4 rounded-xl bg-[var(--color-bg-elevated)] p-3 text-sm text-[var(--color-text-secondary)]">
        <i class="fa-solid fa-comment-dots mr-1 text-[var(--color-primary)]" />{{ pet.remark }}
      </p>
    </div>

    <!-- Tab 切换：疫苗 / 病历 -->
    <div class="flex rounded-xl bg-[var(--color-bg-elevated)] p-1 w-fit overflow-x-auto">
      <button
        :class="[
          'flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition-all',
          activeTab === 'vaccine' ? 'bg-[var(--color-primary)] text-white shadow' : 'text-[var(--color-text-secondary)] hover:text-[var(--color-text)]'
        ]"
        @click="activeTab = 'vaccine'"
      >
        <i class="fa-solid fa-syringe" />疫苗登记
        <span class="rounded-full bg-white/30 px-1.5 text-[10px]">{{ vaccines.length }}</span>
      </button>
      <button
        :class="[
          'flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition-all',
          activeTab === 'medical' ? 'bg-[var(--color-primary)] text-white shadow' : 'text-[var(--color-text-secondary)] hover:text-[var(--color-text)]'
        ]"
        @click="activeTab = 'medical'"
      >
        <i class="fa-solid fa-stethoscope" />病历记录
        <span class="rounded-full bg-white/30 px-1.5 text-[10px]">{{ medicals.length }}</span>
      </button>
    </div>

    <!-- 疫苗 Tab -->
    <div v-show="activeTab === 'vaccine'" class="space-y-3">
      <div class="flex justify-end">
        <el-button type="primary" size="large" @click="openVac(null)">
          <i class="fa-solid fa-plus mr-1" />登记疫苗
        </el-button>
      </div>
      <div v-if="vaccines.length" class="grid grid-cols-1 md:grid-cols-2 gap-3">
        <div
          v-for="v in vaccines"
          :key="v.id"
          class="rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-4 shadow-sm hover:shadow-md transition-shadow"
        >
          <div class="flex items-start justify-between">
            <div>
              <h4 class="font-semibold">{{ v.vaccine_name }}</h4>
              <p class="mt-1 text-xs text-[var(--color-text-muted)]">{{ v.hospital || '未登记医院' }}</p>
            </div>
            <el-tag v-if="v.next_date" :type="vacTagType(v.next_date)" effect="light">
              {{ dueText(v.next_date) }}
            </el-tag>
          </div>
          <div class="mt-3 flex gap-4 text-xs text-[var(--color-text-secondary)]">
            <span><i class="fa-solid fa-calendar mr-1" />接种：{{ v.vaccinate_date }}</span>
            <span v-if="v.batch_no"><i class="fa-solid fa-barcode mr-1" />批号：{{ v.batch_no }}</span>
          </div>
          <div class="mt-3 flex gap-2">
            <el-button size="small" text @click="openVac(v)"><i class="fa-solid fa-pen" /> 编辑</el-button>
            <el-button size="small" text type="danger" @click="delVac(v)"><i class="fa-solid fa-trash" /> 删除</el-button>
          </div>
        </div>
      </div>
      <el-empty v-else description="暂无疫苗记录" />
    </div>

    <!-- 病历 Tab -->
    <div v-show="activeTab === 'medical'" class="space-y-3">
      <div class="flex justify-end">
        <el-button v-if="!store.isOwner" type="primary" size="large" @click="openMed(null)">
          <i class="fa-solid fa-plus mr-1" />录入病历
        </el-button>
      </div>
      <div v-if="medicals.length" class="space-y-3">
        <div
          v-for="m in medicals"
          :key="m.id"
          class="rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-4 shadow-sm hover:shadow-md transition-shadow"
        >
          <div class="flex flex-wrap items-start justify-between gap-2">
            <div class="flex items-center gap-2">
              <div class="flex h-9 w-9 items-center justify-center rounded-xl bg-[var(--color-secondary-light)] text-[var(--color-secondary-dark)]">
                <i class="fa-solid fa-file-medical" />
              </div>
              <div>
                <h4 class="font-semibold">{{ m.diagnosis || '待确认' }}</h4>
                <p class="text-xs text-[var(--color-text-muted)]">
                  {{ m.visit_date }} · {{ m.doctor_name || '未记录医生' }}
                  <span v-if="m.cost" class="ml-2 text-[var(--color-warning)]">¥{{ m.cost }}</span>
                </p>
              </div>
            </div>
            <div class="flex gap-2">
              <el-button size="small" type="success" :loading="aiLoadingId === m.id" @click="genSummary(m)">
                <i class="fa-solid fa-wand-magic-sparkles mr-1" />AI 摘要
              </el-button>
              <el-button v-if="canEditMed(m)" size="small" @click="openMed(m)">编辑</el-button>
              <el-button v-if="canEditMed(m)" size="small" type="danger" @click="delMed(m)">删除</el-button>
            </div>
          </div>
          <div class="mt-3 grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
            <p class="rounded-lg bg-[var(--color-bg-elevated)] p-2">
              <span class="text-[var(--color-text-muted)]">症状：</span>{{ m.symptom || '-' }}
            </p>
            <p class="rounded-lg bg-[var(--color-bg-elevated)] p-2">
              <span class="text-[var(--color-text-muted)]">治疗：</span>{{ m.treatment || '-' }}
            </p>
          </div>
        </div>
      </div>
      <el-empty v-else description="暂无病历记录" />
    </div>

    <!-- 疫苗弹窗 -->
    <el-dialog v-model="vacDialog" :title="vacForm.id ? '编辑疫苗' : '登记疫苗'" width="480px">
      <el-form :model="vacForm" label-position="top">
        <el-form-item label="疫苗名称">
          <el-input v-model="vacForm.vaccine_name" placeholder="如：三联、狂犬" size="large">
            <template #prefix><i class="fa-solid fa-syringe text-[var(--color-primary)]" /></template>
          </el-input>
        </el-form-item>
        <div class="grid grid-cols-2 gap-3">
          <el-form-item label="接种日期">
            <el-date-picker v-model="vacForm.vaccinate_date" type="date" value-format="YYYY-MM-DD" class="w-full" size="large" />
          </el-form-item>
          <el-form-item label="下次接种">
            <el-date-picker v-model="vacForm.next_date" type="date" value-format="YYYY-MM-DD" class="w-full" size="large" />
          </el-form-item>
        </div>
        <div class="grid grid-cols-2 gap-3">
          <el-form-item label="医院">
            <el-input v-model="vacForm.hospital" size="large" />
          </el-form-item>
          <el-form-item label="批号">
            <el-input v-model="vacForm.batch_no" size="large" />
          </el-form-item>
        </div>
        <el-form-item label="备注">
          <el-input v-model="vacForm.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="vacDialog = false">取消</el-button>
        <el-button type="primary" @click="saveVac">保存</el-button>
      </template>
    </el-dialog>

    <!-- 病历弹窗 -->
    <el-dialog v-model="medDialog" :title="medForm.id ? '编辑病历' : '录入病历'" width="560px">
      <el-form :model="medForm" label-position="top">
        <el-form-item label="就诊日期">
          <el-date-picker v-model="medForm.visit_date" type="date" value-format="YYYY-MM-DD" class="w-full" size="large" />
        </el-form-item>
        <el-form-item label="症状">
          <el-input v-model="medForm.symptom" type="textarea" :rows="2" placeholder="描述宠物的异常表现" />
        </el-form-item>
        <el-form-item label="诊断">
          <el-input v-model="medForm.diagnosis" type="textarea" :rows="2" placeholder="医生的诊断结论" />
        </el-form-item>
        <el-form-item label="治疗方案">
          <el-input v-model="medForm.treatment" type="textarea" :rows="2" />
        </el-form-item>
        <div class="grid grid-cols-2 gap-3">
          <el-form-item label="用药">
            <el-input v-model="medForm.medicine" size="large" />
          </el-form-item>
          <el-form-item label="费用 (¥)">
            <el-input-number v-model="medForm.cost" :min="0" :precision="2" class="w-full" size="large" />
          </el-form-item>
        </div>
      </el-form>
      <template #footer>
        <el-button @click="medDialog = false">取消</el-button>
        <el-button type="primary" @click="saveMed">保存</el-button>
      </template>
    </el-dialog>

    <!-- AI 摘要弹窗 -->
    <el-dialog v-model="sumDialog" title="病历摘要（仅供参考）" width="560px">
      <div class="whitespace-pre-wrap leading-relaxed text-sm">{{ sumText }}</div>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  addMedical, addVaccine, aiSummary, API_BASE, deleteMedical, deleteVaccine,
  getMedicals, getPet, getVaccines, updateMedical, updateVaccine, uploadPhoto
} from '../api'
import { useUserStore } from '../store/user'
import { todayStr } from '../utils/date'

const route = useRoute()
const store = useUserStore()

const pet = ref(null)
const vaccines = ref([])
const medicals = ref([])
const activeTab = ref('vaccine')

const vacDialog = ref(false)
const medDialog = ref(false)
const sumDialog = ref(false)
const sumText = ref('')
const aiLoadingId = ref(null)

const vacForm = reactive({ id: null, pet_id: null, vaccine_name: '', vaccinate_date: '', next_date: '', hospital: '', batch_no: '', remark: '' })
const medForm = reactive({ id: null, pet_id: null, visit_date: '', symptom: '', diagnosis: '', treatment: '', medicine: '', cost: 0 })

const ageText = computed(() => {
  if (!pet.value?.birthday) return '生日未记录'
  const birth = new Date(pet.value.birthday)
  const now = new Date()
  let y = now.getFullYear() - birth.getFullYear()
  let m = now.getMonth() - birth.getMonth()
  if (m < 0) { y--; m += 12 }
  if (y <= 0) return `${m} 个月`
  if (m === 0) return `${y} 岁`
  return `${y} 岁 ${m} 个月`
})

function dueText(dateStr) {
  const today = new Date(todayStr())
  const target = new Date(dateStr)
  const d = Math.round((target - today) / 86400000)
  if (d < 0) return `已过期 ${-d} 天`
  if (d === 0) return '今天到期'
  if (d <= 7) return `${d} 天后到期`
  return `还有 ${d} 天`
}
function vacTagType(dateStr) {
  const d = Math.round((new Date(dateStr) - new Date(todayStr())) / 86400000)
  if (d < 0) return 'danger'
  if (d <= 7) return 'warning'
  return 'success'
}

function canEditMed(row) {
  if (store.isAdmin) return true
  if (store.isDoctor) return row.doctor_id === store.user?.id
  return false
}

async function load() {
  const id = route.params.id
  pet.value = await getPet(id)
  vaccines.value = await getVaccines(id)
  medicals.value = await getMedicals(id)
}

function openVac(row) {
  Object.assign(vacForm, {
    id: null, pet_id: Number(route.params.id),
    vaccine_name: '', vaccinate_date: todayStr(), next_date: '',
    hospital: '', batch_no: '', remark: ''
  })
  if (row) Object.assign(vacForm, row)
  vacDialog.value = true
}
async function saveVac() {
  if (!vacForm.vaccine_name || !vacForm.vaccinate_date) { ElMessage.warning('疫苗名称和接种日期必填'); return }
  if (vacForm.next_date && vacForm.next_date < vacForm.vaccinate_date) { ElMessage.warning('下次接种日期不能早于接种日期'); return }
  if (vacForm.id) await updateVaccine(vacForm.id, vacForm)
  else await addVaccine(vacForm)
  ElMessage.success('保存成功')
  vacDialog.value = false
  load()
}
async function delVac(row) {
  await ElMessageBox.confirm('确定删除这条疫苗记录？对应提醒也会删除', '提示', { type: 'warning' })
  await deleteVaccine(row.id); ElMessage.success('已删除'); load()
}

function openMed(row) {
  Object.assign(medForm, {
    id: null, pet_id: Number(route.params.id),
    visit_date: todayStr(), symptom: '', diagnosis: '',
    treatment: '', medicine: '', cost: 0
  })
  if (row) Object.assign(medForm, row)
  medDialog.value = true
}
async function saveMed() {
  if (!medForm.visit_date) { ElMessage.warning('就诊日期必填'); return }
  if (medForm.id) await updateMedical(medForm.id, medForm)
  else await addMedical(medForm)
  ElMessage.success('保存成功')
  medDialog.value = false
  load()
}
async function delMed(row) {
  await ElMessageBox.confirm('确定删除这条病历？', '提示', { type: 'warning' })
  await deleteMedical(row.id); ElMessage.success('已删除'); load()
}
async function doUpload({ file }) {
  await uploadPhoto(route.params.id, file)
  ElMessage.success('上传成功'); load()
}
async function genSummary(row) {
  aiLoadingId.value = row.id
  try {
    const res = await aiSummary({ record_id: row.id })
    if (!res.ok) { ElMessage.warning('AI 服务暂时不可用'); return }
    sumText.value = res.answer
    sumDialog.value = true
    load()
  } finally {
    aiLoadingId.value = null
  }
}

onMounted(load)
</script>

<style scoped>
.info-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  border-radius: 0.5rem;
  background-color: var(--color-bg-elevated);
  padding: 0.375rem 0.625rem;
  font-size: 0.75rem;
  color: var(--color-text-secondary);
}
</style>
