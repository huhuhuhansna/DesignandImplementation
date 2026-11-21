<template>
  <el-drawer
    v-model="localVisible"
    :size="drawerSize"
    :title="pet?.name || '宠物档案'"
    direction="rtl"
    :destroy-on-close="false"
    class="pet-detail-drawer"
    @closed="onDrawerClosed"
  >
    <!-- 头部 -->
    <template #header="{ titleId }">
      <div class="flex items-center gap-3">
        <div
          class="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-[var(--color-primary-light)] to-[var(--color-secondary-light)] text-[var(--color-primary)] text-xl overflow-hidden"
        >
          <img v-if="photoUrl" :src="photoUrl" alt="" class="h-full w-full object-cover" @error="photoFailed = true" />
          <span v-else-if="store.isOwner && pet" aria-hidden="true">{{ petEmoji }}</span>
          <i v-else class="fa-solid fa-paw" />
        </div>
        <div class="min-w-0">
          <h2 :id="titleId" class="text-base font-bold truncate">{{ pet?.name || '宠物档案' }}</h2>
          <p v-if="pet" class="text-xs text-[var(--color-text-secondary)] truncate">
            {{ [pet.species, pet.breed, ageText].filter(Boolean).join(' · ') }}
          </p>
        </div>
      </div>
    </template>

    <!-- 内容 -->
    <div v-if="pet" class="pet-drawer-content">
      <!-- 基础资料区（可编辑/只读） -->
      <div class="rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-5 shadow-sm mb-4">
        <section v-if="store.isOwner && !editingProfile" class="owner-pet-profile" :aria-label="`${pet.name}的资料`">
          <div class="owner-pet-portrait" aria-hidden="true">
            <img v-if="photoUrl" :src="photoUrl" alt="" @error="photoFailed = true" />
            <span v-else>{{ petEmoji }}</span>
          </div>
          <div class="owner-pet-bio">
            <p>{{ [weightText, pet.sex === '未知' ? '' : pet.sex].filter(Boolean).join(' · ') || '基础资料' }}</p>
            <p v-if="pet.remark" class="owner-pet-note">{{ pet.remark }}</p>
            <button type="button" class="owner-pet-edit" @click="startProfileEdit">编辑资料</button>
          </div>
        </section>
        <template v-else>
          <!-- 头像上传（Owner/Admin 可改） -->
          <div v-if="canEdit" class="flex justify-center mb-4">
            <el-upload
              :show-file-list="false"
              :http-request="doUpload"
              :disabled="uploadingPhoto"
              accept=".jpg,.jpeg,.png,.gif"
              class="cursor-pointer"
            >
              <div
                class="relative flex h-24 w-24 items-center justify-center rounded-full bg-gradient-to-br from-[var(--color-primary-light)] to-[var(--color-secondary-light)] overflow-hidden shadow-md hover:shadow-lg transition-shadow"
                title="更换照片"
              >
                <img v-if="photoUrl" :src="photoUrl" alt="宠物照片" class="h-full w-full object-cover" @error="photoFailed = true" />
                <span v-else-if="store.isOwner" class="text-4xl" aria-hidden="true">{{ petEmoji }}</span>
                <i v-else class="fa-solid fa-paw text-3xl text-[var(--color-primary)]" />
                <div class="absolute inset-0 flex items-center justify-center bg-black/40 opacity-0 hover:opacity-100 transition-opacity">
                  <i class="fa-solid fa-camera text-white" />
                </div>
              </div>
            </el-upload>
          </div>
          <!-- 只读大头像（Doctor 看） -->
          <div v-else class="flex justify-center mb-4">
            <div
              class="flex h-24 w-24 items-center justify-center rounded-full bg-gradient-to-br from-[var(--color-primary-light)] to-[var(--color-secondary-light)] text-[var(--color-primary)] text-3xl overflow-hidden"
            >
              <img v-if="photoUrl" :src="photoUrl" alt="宠物照片" class="h-full w-full object-cover" @error="photoFailed = true" />
              <i v-else class="fa-solid fa-paw" />
            </div>
          </div>

          <!-- 详情字段（两行网格） -->
          <el-form :model="editForm" label-position="top" :disabled="!canEdit || saving" class="pet-edit-form" @submit.prevent="savePet">
            <el-form-item label="名字">
              <el-input v-model="editForm.name" maxlength="50" size="large" />
            </el-form-item>
            <div class="grid grid-cols-2 gap-4">
              <el-form-item label="性别">
                <el-select v-if="store.isOwner" v-model="editForm.sex" size="large">
                  <el-option label="未知" value="未知" />
                  <el-option label="公" value="公" />
                  <el-option label="母" value="母" />
                </el-select>
                <el-radio-group v-else v-model="editForm.sex" size="large">
                  <el-radio value="公">公</el-radio>
                  <el-radio value="母">母</el-radio>
                  <el-radio value="未知">未知</el-radio>
                </el-radio-group>
              </el-form-item>
              <el-form-item v-if="!store.isOwner || !pet.weight_tracked" label="体重 (kg)">
                <el-input-number v-model="editForm.weight" :disabled="pet.weight_tracked" :min="0.01" :max="200" :precision="2" class="w-full" size="large" />
              </el-form-item>
            </div>
            <el-form-item label="生日">
              <el-date-picker v-model="editForm.birthday" type="date" value-format="YYYY-MM-DD" class="w-full" size="large" />
            </el-form-item>
            <el-form-item v-if="store.isAdmin" label="接诊兽医">
              <el-select v-model="editForm.doctor_id" clearable placeholder="可不分配" class="w-full" size="large">
                <el-option v-for="d in doctors" :key="d.id" :label="d.real_name" :value="d.id" />
              </el-select>
            </el-form-item>
            <el-form-item label="备注">
              <el-input v-model="editForm.remark" type="textarea" :rows="2" maxlength="500" :placeholder="canEdit ? '饮食偏好、性格特点等' : '—'" />
            </el-form-item>
          </el-form>
        </template>

        <div v-if="store.isOwner && !editingProfile" class="owner-pet-shortcuts">
          <router-link :to="{ path: '/care', query: { pet: pet.id } }" class="owner-pet-diary">
            <i class="fa-solid fa-book-open" aria-hidden="true" /> 健康日记
          </router-link>
          <router-link :to="{ path: '/care', query: { pet: pet.id, entry: 'weight' } }" class="owner-pet-diary owner-pet-weigh">
            <i class="fa-solid fa-plus" aria-hidden="true" /> 记体重
          </router-link>
        </div>
        <router-link
          v-if="!store.isOwner && (!store.isDoctor || pet.doctor_id === store.user?.id)"
          :to="{ path: '/care', query: { pet: pet.id } }"
          class="inline-flex items-center gap-2 rounded-lg px-1 py-2 text-sm font-medium text-[var(--color-primary-dark)] hover:underline"
        >
          <i class="fa-solid fa-chart-line" aria-hidden="true" />
          打开成长与诊后管理
        </router-link>

        <!-- 医生署名（Owner 端显示） -->
        <div v-if="store.isOwner && pet.doctor_name" class="mt-3 flex items-center gap-2 rounded-xl bg-[var(--color-bg-elevated)] px-3 py-2 text-xs text-[var(--color-text-secondary)]">
          <i class="fa-solid fa-user-doctor text-[var(--color-primary)]" />
          接诊医生：{{ pet.doctor_name }}
        </div>
      </div>

      <section v-if="store.isOwner" class="owner-avatar-settings">
        <button
          type="button"
          class="owner-avatar-toggle"
          :aria-expanded="showAvatar"
          aria-controls="pet-avatar-editor"
          @click="showAvatar = !showAvatar"
        >
          <span><i class="fa-solid fa-paw" aria-hidden="true" /> 3D 桌宠形象</span>
          <i :class="showAvatar ? 'fa-solid fa-chevron-up' : 'fa-solid fa-chevron-down'" aria-hidden="true" />
        </button>
        <div v-show="showAvatar" id="pet-avatar-editor" class="owner-avatar-body">
          <el-upload
            :http-request="doUpload"
            :show-file-list="false"
            :disabled="uploadingPhoto"
            accept=".jpg,.jpeg,.png,.gif"
          >
            <el-button size="small" round :loading="uploadingPhoto">{{ pet.photo ? '换一张照片' : '上传宠物照片' }}</el-button>
          </el-upload>
          <Pet3DAvatar
            v-if="showAvatar && localVisible"
            :key="pet.id"
            :pet-id="pet.id"
            :pet-name="pet.name"
            :pet-species="pet.species"
            :pet-photo="pet.photo"
            editable
          />
        </div>
      </section>

      <!-- Tab：疫苗 / 病历 -->
      <div class="flex rounded-xl bg-[var(--color-bg-elevated)] p-1 w-fit mb-4">
        <button
          :class="[
            'flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition-all',
            activeTab === 'vaccine' ? 'bg-[var(--color-primary)] text-white shadow' : 'text-[var(--color-text-secondary)]'
          ]"
          @click="activeTab = 'vaccine'"
        >
          <i class="fa-solid fa-syringe" />疫苗
          <span class="rounded-full bg-white/30 px-1.5 text-[10px]">{{ vaccines.length }}</span>
        </button>
        <button
          :class="[
            'flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition-all',
            activeTab === 'medical' ? 'bg-[var(--color-primary)] text-white shadow' : 'text-[var(--color-text-secondary)]'
          ]"
          @click="activeTab = 'medical'"
        >
          <i class="fa-solid fa-stethoscope" />病历
          <span class="rounded-full bg-white/30 px-1.5 text-[10px]">{{ medicals.length }}</span>
        </button>
      </div>

      <!-- 疫苗列表 -->
      <div v-show="activeTab === 'vaccine'" class="space-y-3">
        <div class="flex justify-end">
          <el-button v-if="canAddVaccine" type="primary" size="small" @click="openVac(null)">
            <i class="fa-solid fa-plus mr-1" />登记疫苗
          </el-button>
        </div>
        <div v-if="vaccines.length" class="space-y-3">
          <div
            v-for="v in vaccines"
            :key="v.id"
            class="rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-4 shadow-sm"
          >
            <div class="flex items-start justify-between gap-2">
              <div class="flex-1 min-w-0">
                <h4 class="font-semibold text-sm">{{ v.vaccine_name }}</h4>
                <p class="mt-1 text-xs text-[var(--color-text-muted)]">{{ v.vaccinate_date }} · {{ v.hospital || '未登记医院' }}</p>
              </div>
              <el-tag :type="vacTagType(v.next_date)" effect="light" size="small">
                {{ dueText(v.next_date) }}
              </el-tag>
            </div>
            <div class="mt-3 flex gap-2" v-if="canAddVaccine">
              <el-button size="small" text @click="openVac(v)"><i class="fa-solid fa-pen" /> 编辑</el-button>
              <el-button size="small" text type="danger" @click="delVac(v)"><i class="fa-solid fa-trash" /> 删除</el-button>
            </div>
          </div>
        </div>
        <el-empty v-else description="暂无疫苗记录" :image-size="80" />
      </div>

      <!-- 病历列表 -->
      <div v-show="activeTab === 'medical'" class="space-y-3">
        <div class="flex justify-end">
          <el-button v-if="canAddMedical" type="primary" size="small" @click="openMed(null)">
            <i class="fa-solid fa-plus mr-1" />录入病历
          </el-button>
        </div>
        <div v-if="medicals.length" class="space-y-3">
          <div
            v-for="m in medicals"
            :key="m.id"
            class="rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-4 shadow-sm"
          >
            <div class="flex items-start justify-between gap-2">
              <div class="flex-1 min-w-0">
                <h4 class="font-semibold text-sm">{{ m.diagnosis || '待确认' }}</h4>
                <p class="text-xs text-[var(--color-text-muted)]">{{ m.visit_date }} · {{ m.doctor_name || '未记录' }}</p>
              </div>
              <el-button size="small" type="success" :loading="aiLoadingId === m.id" @click="genSummary(m)">
                <i class="fa-solid fa-wand-magic-sparkles mr-1" />AI
              </el-button>
            </div>
            <div class="mt-2 text-xs space-y-1">
              <p><span class="text-[var(--color-text-muted)]">症状：</span>{{ m.symptom || '-' }}</p>
              <p><span class="text-[var(--color-text-muted)]">治疗：</span>{{ m.treatment || '-' }}</p>
            </div>
            <div class="mt-3 flex gap-2" v-if="canAddMedical">
              <el-button size="small" text @click="openMed(m)"><i class="fa-solid fa-pen" /> 编辑</el-button>
              <el-button size="small" text type="danger" @click="delMed(m)"><i class="fa-solid fa-trash" /> 删除</el-button>
            </div>
          </div>
        </div>
        <el-empty v-else description="暂无病历记录" :image-size="80" />
      </div>
    </div>
    <p v-else-if="loadError" class="px-5 py-8 text-center text-sm text-[var(--color-text-secondary)]">暂时无法打开这份档案。 <el-button text @click="load(petId)">重新加载</el-button></p>
    <p v-else class="px-5 py-8 text-center text-sm text-[var(--color-text-secondary)]" role="status">正在打开档案…</p>

    <!-- 底部固定保存栏 -->
    <template #footer v-if="canEdit && pet && (!store.isOwner || editingProfile)">
      <div class="flex gap-3 w-full">
        <el-button size="large" class="flex-1" :disabled="saving" @click="cancelProfileEdit">取消</el-button>
        <el-button type="primary" size="large" class="flex-1" :loading="saving" @click="savePet">
          {{ store.isOwner ? '保存资料' : '保存' }}
        </el-button>
      </div>
    </template>

    <!-- 疫苗弹窗 -->
    <el-dialog v-model="vacDialog" :title="vacForm.id ? '编辑疫苗' : '登记疫苗'" width="min(480px, 94vw)">
      <el-form :model="vacForm" label-position="top">
        <el-form-item label="疫苗名称"><el-input v-model="vacForm.vaccine_name" /></el-form-item>
        <div class="grid grid-cols-2 gap-3">
          <el-form-item label="接种日期"><el-date-picker v-model="vacForm.vaccinate_date" type="date" value-format="YYYY-MM-DD" class="w-full" /></el-form-item>
          <el-form-item label="下次接种"><el-date-picker v-model="vacForm.next_date" type="date" value-format="YYYY-MM-DD" class="w-full" /></el-form-item>
        </div>
        <el-form-item label="医院"><el-input v-model="vacForm.hospital" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="vacForm.remark" type="textarea" :rows="2" /></el-form-item>
        <div class="rounded-xl bg-[var(--color-bg-elevated)] p-3 text-xs text-[var(--color-text-muted)]">
          <i class="fa-solid fa-circle-info mr-1 text-[var(--color-primary)]" />
          本系统记录仅供健康档案管理使用，不具备医疗处方法律效力。
        </div>
      </el-form>
      <template #footer>
        <el-button @click="vacDialog = false">取消</el-button>
        <el-button type="primary" @click="saveVac">保存</el-button>
      </template>
    </el-dialog>

    <!-- 病历弹窗 -->
    <el-dialog v-model="medDialog" :title="medForm.id ? '编辑病历' : '录入病历'" width="min(560px, 94vw)">
      <el-form :model="medForm" label-position="top">
        <el-form-item label="就诊日期"><el-date-picker v-model="medForm.visit_date" type="date" value-format="YYYY-MM-DD" class="w-full" /></el-form-item>
        <el-form-item label="症状"><el-input v-model="medForm.symptom" type="textarea" :rows="2" placeholder="描述宠物的异常表现" /></el-form-item>
        <el-form-item label="诊断"><el-input v-model="medForm.diagnosis" type="textarea" :rows="2" placeholder="医生的诊断结论" /></el-form-item>
        <el-form-item label="治疗方案"><el-input v-model="medForm.treatment" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="medDialog = false">取消</el-button>
        <el-button type="primary" @click="saveMed">保存</el-button>
      </template>
    </el-dialog>

    <!-- AI 摘要弹窗 -->
    <el-dialog v-model="sumDialog" title="AI 病历摘要（仅供参考）" width="min(560px, 94vw)">
      <p class="mb-2 text-xs text-[var(--color-warning)]">
        <i class="fa-solid fa-triangle-exclamation mr-1" />
        AI 输出仅作文本摘要参考，不具备诊断效力，禁止作为确诊或用药处方依据。
      </p>
      <div class="whitespace-pre-wrap leading-relaxed text-sm">{{ sumText }}</div>
    </el-dialog>
  </el-drawer>
</template>

<script setup>
import { computed, defineAsyncComponent, onMounted, onUnmounted, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  addMedical, addVaccine, aiSummary, API_BASE, deleteMedical, deleteVaccine,
  getDoctors, getMedicals, getPet, getVaccines, updateMedical, updatePet, updateVaccine, uploadPhoto
} from '../api'
import { useUserStore } from '../store/user'
import { todayStr } from '../utils/date'

const Pet3DAvatar = defineAsyncComponent(() => import('./Pet3DAvatar.vue'))

const props = defineProps({
  visible: { type: Boolean, default: false },
  petId: { type: [Number, String], default: null }
})
const emit = defineEmits(['update:visible'])

const store = useUserStore()

// 移动端 Drawer 宽度适配
const isMobile = ref(window.innerWidth < 768)
const drawerSize = computed(() => (isMobile.value ? '100%' : '480px'))
function onResize() { isMobile.value = window.innerWidth < 768 }
onMounted(() => window.addEventListener('resize', onResize))
onUnmounted(() => window.removeEventListener('resize', onResize))

// ============ 所有 ref 声明必须在 watch 之前（watch 是 immediate:true，会立即调用 load） ============
const pet = ref(null)
const vaccines = ref([])
const medicals = ref([])
const doctors = ref([])
const activeTab = ref('vaccine')
const saving = ref(false)
const editForm = ref({})
const vacDialog = ref(false)
const medDialog = ref(false)
const sumDialog = ref(false)
const sumText = ref('')
const aiLoadingId = ref(null)
const editingProfile = ref(false)
const loadError = ref(false)
const photoFailed = ref(false)
const uploadingPhoto = ref(false)
const showAvatar = ref(false)
let requestId = 0

// Drawer 内部用 ref 管理 visible，避免 computed setter 与 el-drawer v-model 冲突
const localVisible = ref(props.visible)

watch([() => props.visible, () => props.petId], ([visible, id]) => {
  localVisible.value = visible
  if (!visible || !id) return
  editingProfile.value = false
  showAvatar.value = false
  pet.value = null
  vaccines.value = []
  medicals.value = []
  load(id)
  if (store.isAdmin && !doctors.value.length) getDoctors().then(result => { doctors.value = result }).catch(() => {})
}, { immediate: true })

// localVisible 变化时通知父组件（Drawer 自己的关闭动画由 v-model 处理）
watch(localVisible, v => {
  emit('update:visible', v)
})

// Drawer 完全关闭动画结束后清理
function onDrawerClosed() {
  requestId += 1
  pet.value = null
  vaccines.value = []
  medicals.value = []
}

function startProfileEdit() {
  resetProfileForm()
  editingProfile.value = true
}

function cancelProfileEdit() {
  if (store.isOwner) {
    editingProfile.value = false
    resetProfileForm()
  } else {
    localVisible.value = false
  }
}

// 表单数据（独立对象，不用 ref）
const vacForm = { id: null, pet_id: null, vaccine_name: '', vaccinate_date: '', next_date: '', hospital: '', remark: '' }
const medForm = { id: null, pet_id: null, visit_date: '', symptom: '', diagnosis: '', treatment: '' }

// ============ 权限 ============
const canEdit = computed(() => store.isOwner || store.isAdmin)
const canAddVaccine = computed(() => !store.isOwner)
const canAddMedical = computed(() => !store.isOwner)

// ============ 计算 ============
const photoUrl = computed(() => pet.value?.photo && !photoFailed.value ? API_BASE + pet.value.photo : '')
const petEmoji = computed(() => ({ 猫: '🐱', 狗: '🐶', 兔: '🐰', 鸟: '🐦' }[pet.value?.species] || '🐾'))
const weightText = computed(() => pet.value?.weight > 0 ? `${pet.value.weight} kg` : '')

const ageText = computed(() => {
  if (!pet.value?.birthday) return ''
  const [year, month, day] = pet.value.birthday.split('-').map(Number)
  const now = new Date()
  const months = (now.getFullYear() - year) * 12 + now.getMonth() + 1 - month - Number(now.getDate() < day)
  if (months < 0) return ''
  if (months === 0) return '未满 1 个月'
  if (months < 12) return `${months} 个月`
  const years = `${Math.floor(months / 12)} 岁`
  return months % 12 ? `${years} ${months % 12} 个月` : years
})

function dueText(dateStr) {
  const d = Math.round((new Date(dateStr) - new Date(todayStr())) / 86400000)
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

// ============ 加载 ============
async function load(id) {
  const currentRequest = ++requestId
  loadError.value = false
  try {
    const details = await getPet(id)
    if (currentRequest !== requestId) return
    if (details.photo !== pet.value?.photo) photoFailed.value = false
    pet.value = details
    resetProfileForm()

    const [vaccineResult, medicalResult] = await Promise.allSettled([getVaccines(id), getMedicals(id)])
    if (currentRequest !== requestId) return
    if (vaccineResult.status === 'fulfilled') vaccines.value = vaccineResult.value
    if (medicalResult.status === 'fulfilled') medicals.value = medicalResult.value
  } catch {
    if (currentRequest === requestId) loadError.value = true
  }
}

function resetProfileForm() {
  editForm.value = { ...pet.value, weight: weightText.value ? pet.value.weight : undefined }
}

// ============ 宠物保存 ============
async function savePet() {
  if (!canEdit.value || saving.value || !pet.value) return
  const name = editForm.value.name.trim()
  if (!name) { ElMessage.warning('请输入宠物的名字'); return }
  saving.value = true
  try {
    await updatePet(pet.value.id, { ...editForm.value, name, weight: editForm.value.weight ?? null })
    ElMessage.success('资料已保存')
    editingProfile.value = false
    await load(pet.value.id)
  } catch {
    // 请求拦截器展示错误，保留正在填写的资料。
  } finally {
    saving.value = false
  }
}

async function doUpload({ file }) {
  const petId = pet.value?.id
  if (!petId || uploadingPhoto.value || !canEdit.value) return
  uploadingPhoto.value = true
  try {
    const result = await uploadPhoto(petId, file)
    window.dispatchEvent(new CustomEvent('pet-avatar-changed', { detail: { petId, photo: result.photo } }))
    if (pet.value?.id === petId) {
      photoFailed.value = false
      pet.value = { ...pet.value, photo: result.photo }
    }
    ElMessage.success('宠物照片已更新')
  } finally {
    uploadingPhoto.value = false
  }
}

// ============ 疫苗 ============
function openVac(row) {
  Object.assign(vacForm, { id: null, pet_id: pet.value.id, vaccine_name: '', vaccinate_date: todayStr(), next_date: '', hospital: '', remark: '' })
  if (row) Object.assign(vacForm, row)
  vacDialog.value = true
}
async function saveVac() {
  if (!vacForm.vaccine_name || !vacForm.vaccinate_date) { ElMessage.warning('疫苗名称和接种日期必填'); return }
  const data = { ...vacForm, next_date: vacForm.next_date || null }
  if (vacForm.id) await updateVaccine(vacForm.id, data)
  else await addVaccine(data)
  window.dispatchEvent(new Event('pet-reminder:changed'))
  ElMessage.success('保存成功'); vacDialog.value = false; await load(pet.value.id)
}
async function delVac(row) {
  await ElMessageBox.confirm('确定删除这条疫苗记录？', '提示', { type: 'warning' })
  await deleteVaccine(row.id)
  window.dispatchEvent(new Event('pet-reminder:changed'))
  ElMessage.success('已删除'); await load(pet.value.id)
}

// ============ 病历 ============
function openMed(row) {
  Object.assign(medForm, { id: null, pet_id: pet.value.id, visit_date: todayStr(), symptom: '', diagnosis: '', treatment: '' })
  if (row) Object.assign(medForm, row)
  medDialog.value = true
}
async function saveMed() {
  if (!medForm.visit_date) { ElMessage.warning('就诊日期必填'); return }
  if (medForm.id) await updateMedical(medForm.id, medForm)
  else await addMedical(medForm)
  ElMessage.success('保存成功'); medDialog.value = false; await load(pet.value.id)
}
async function delMed(row) {
  await ElMessageBox.confirm('确定删除这条病历？', '提示', { type: 'warning' })
  await deleteMedical(row.id); ElMessage.success('已删除'); await load(pet.value.id)
}
async function genSummary(row) {
  aiLoadingId.value = row.id
  try {
    const res = await aiSummary({ record_id: row.id })
    if (!res.ok) { ElMessage.warning('AI 服务暂时不可用'); return }
    sumText.value = res.answer
    sumDialog.value = true
  } finally {
    aiLoadingId.value = null
  }
}
</script>

<style>
/* Drawer 内部样式 */
.pet-detail-drawer .el-drawer__body {
  padding: 0;
  overflow: hidden;
}
.pet-detail-drawer .el-drawer__header {
  padding: 16px 20px;
  margin-bottom: 0;
  border-bottom: 1px solid var(--color-border);
}
</style>

<style scoped>
.pet-drawer-content {
  height: 100%;
  overflow-y: auto;
  padding: clamp(12px, 4vw, 20px) clamp(12px, 4vw, 20px) max(24px, env(safe-area-inset-bottom));
}

.owner-pet-profile { display: flex; align-items: center; gap: 15px; }
.owner-avatar-settings {
  margin-bottom: 16px;
  border: 1px solid var(--color-border);
  border-radius: 20px;
  background: var(--color-bg-card);
}
.owner-avatar-toggle {
  display: flex;
  width: 100%;
  min-height: 48px;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 16px;
  font-weight: 700;
  text-align: left;
}
.owner-avatar-toggle i { color: var(--color-secondary-dark); }
.owner-avatar-toggle span i { margin-right: 5px; }
.owner-avatar-body { display: grid; gap: 12px; padding: 0 16px 16px; }
.owner-pet-portrait {
  display: grid;
  width: 90px;
  height: 90px;
  flex: none;
  place-items: center;
  overflow: hidden;
  border-radius: 24px;
  background: color-mix(in srgb, var(--color-primary-light) 52%, var(--color-bg-card));
  font-size: 46px;
}

.owner-pet-portrait img { width: 100%; height: 100%; object-fit: cover; }
.owner-pet-bio { min-width: 0; font-size: 14px; font-weight: 700; }
.owner-pet-note { margin-top: 4px; color: var(--color-text-secondary); font-size: 13px; font-weight: 400; overflow-wrap: anywhere; }
.owner-pet-edit { min-height: 44px; color: var(--color-text-secondary); font-size: 13px; cursor: pointer; }
.owner-pet-edit:hover { text-decoration: underline; }
.owner-pet-shortcuts { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 16px; }
.owner-pet-diary {
  display: inline-flex;
  min-height: 44px;
  align-items: center;
  justify-content: center;
  gap: 8px;
  border-radius: 100px;
  padding-inline: 14px;
  background: color-mix(in srgb, var(--color-secondary) 21%, var(--color-bg-card));
  color: var(--color-text);
  font-size: 14px;
  font-weight: 700;
}

.owner-pet-weigh { background: color-mix(in srgb, var(--color-primary) 25%, var(--color-bg-card)); }
.owner-pet-diary:hover { filter: brightness(.96); }
.owner-pet-diary:focus-visible, .owner-pet-edit:focus-visible { outline: 2px solid var(--color-primary-dark); outline-offset: 2px; }
</style>
