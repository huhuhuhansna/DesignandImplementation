<template>
  <div :class="store.isOwner ? 'owner-album' : 'space-y-5'">
    <header v-if="store.isOwner" class="album-heading">
      <div>
        <h1>家里的小伙伴</h1>
        <p>选一位小伙伴，去它的健康日记记体重、看护理安排。</p>
      </div>
      <button v-if="list.length" type="button" class="album-add" @click="openAdd">
        <i class="fa-solid fa-plus" aria-hidden="true" /> 添加宠物
      </button>
    </header>

    <div v-else class="flex flex-wrap items-center justify-between gap-3">
      <div class="flex items-center gap-2">
        <h3 class="text-lg font-bold text-[var(--color-text)]">我的宠物档案</h3>
        <span class="text-sm text-[var(--color-text-secondary)]">共 {{ list.length }} 只</span>
      </div>
      <button
        v-if="!store.isDoctor"
        class="inline-flex h-10 items-center gap-2 rounded-xl bg-[var(--color-primary)] px-4 text-sm font-medium text-white shadow hover:shadow-md transition-shadow"
        @click="openAdd"
      >
        <i class="fa-solid fa-plus" />新增宠物
      </button>
    </div>

    <div v-if="list.length" :class="store.isOwner ? 'album-grid' : 'grid grid-cols-1 md:grid-cols-3 gap-4'">
      <PetCard
        v-for="pet in list"
        :key="pet.id"
        :pet="pet"
        :album="store.isOwner"
        :next-vaccine-date="pet.next_vaccine_date"
        @click="openDrawer(pet.id)"
      />
    </div>

    <p v-if="loading" class="px-3 py-8 text-center text-sm text-[var(--color-text-secondary)]" role="status">
      {{ store.isOwner ? '正在打开宠物相册…' : '正在加载宠物档案…' }}
    </p>
    <div v-else-if="loadError" class="px-3 py-8 text-center">
      <p class="mb-2 text-sm text-[var(--color-text-secondary)]">宠物列表暂时无法加载。</p>
      <el-button text @click="load">重新加载</el-button>
    </div>
    <div v-else-if="store.isOwner && !list.length" class="album-empty">
      <span aria-hidden="true">🐾</span>
      <p>小窝还没住进小伙伴。</p>
      <button type="button" class="album-add" @click="openAdd"><i class="fa-solid fa-plus" aria-hidden="true" /> 添加第一只宠物</button>
    </div>
    <el-empty v-else-if="!list.length" description="暂无可查看的宠物档案">
      <template #image>
        <div class="text-6xl text-[var(--color-primary)]/30">
          <i class="fa-solid fa-paw" />
        </div>
      </template>
    </el-empty>

    <!-- 宠物详情抽屉 -->
    <PetDetailDrawer
      v-model:visible="drawerVisible"
      :pet-id="selectedPetId"
    />

    <el-dialog
      v-model="dialog"
      :title="store.isOwner ? '添加宠物' : '新增宠物'"
      width="min(520px, 94vw)"
      class="pet-form-dialog"
      :class="{ 'owner-add-dialog': store.isOwner }"
      :show-close="!saving"
      :close-on-click-modal="!saving"
      :close-on-press-escape="!saving"
    >
      <p v-if="store.isOwner" class="album-form-help">每添加一只新宠物，就会为它建立一份自己的档案。</p>
      <el-form id="add-pet-form" :model="form" label-position="top" class="pet-form" @submit.prevent="save">
        <div class="grid grid-cols-2 gap-4">
          <el-form-item label="名字" required>
            <el-input v-model="form.name" maxlength="50" placeholder="它叫什么？" size="large" />
          </el-form-item>
          <el-form-item label="种类" required>
            <el-select v-model="form.species" class="w-full" size="large">
              <el-option label="猫" value="猫" />
              <el-option label="狗" value="狗" />
              <el-option label="兔" value="兔" />
              <el-option label="鸟" value="鸟" />
              <el-option label="其他" value="其他" />
            </el-select>
          </el-form-item>
        </div>
        <button
          v-if="store.isOwner"
          type="button"
          class="album-options"
          :aria-expanded="showOptions"
          aria-controls="add-pet-options"
          @click="showOptions = !showOptions"
        >
          <i :class="showOptions ? 'fa-solid fa-chevron-up' : 'fa-solid fa-chevron-down'" aria-hidden="true" />
          {{ showOptions ? '收起选填资料' : '补充资料（选填）' }}
        </button>
        <div v-show="!store.isOwner || showOptions" id="add-pet-options" class="album-extra-fields">
          <div class="grid grid-cols-2 gap-4">
            <el-form-item label="品种">
              <el-input v-model="form.breed" maxlength="50" placeholder="如：英短、柯基" size="large" />
            </el-form-item>
            <el-form-item label="性别">
              <el-select v-model="form.sex" size="large">
                <el-option label="未知" value="未知" />
                <el-option label="公" value="公" />
                <el-option label="母" value="母" />
              </el-select>
            </el-form-item>
            <el-form-item label="生日">
              <el-date-picker v-model="form.birthday" type="date" value-format="YYYY-MM-DD" class="w-full" size="large" />
            </el-form-item>
            <el-form-item label="体重 (kg)">
              <el-input-number v-model="form.weight" :min="0.01" :max="200" :precision="2" :step="0.1" class="w-full" size="large" />
            </el-form-item>
          </div>
          <el-form-item label="接诊医生">
            <el-select v-model="form.doctor_id" clearable placeholder="可不选" class="w-full" size="large">
              <el-option v-for="doctor in doctors" :key="doctor.id" :label="doctor.real_name" :value="doctor.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="备注">
            <el-input v-model="form.remark" type="textarea" :rows="2" maxlength="500" placeholder="饮食偏好、性格特点等" />
          </el-form-item>
        </div>
      </el-form>
      <template #footer>
        <el-button size="large" :disabled="saving" @click="dialog = false">取消</el-button>
        <el-button type="primary" size="large" :loading="saving" native-type="submit" form="add-pet-form">
          {{ store.isOwner ? '确认添加宠物' : '保存' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { addPet, getDoctors, getPets } from '../api'
import { useUserStore } from '../store/user'
import PetCard from '../components/PetCard.vue'
import PetDetailDrawer from '../components/PetDetailDrawer.vue'

const store = useUserStore()
const router = useRouter()
const route = useRoute()

const list = ref([])
const doctors = ref([])
const dialog = ref(false)
const saving = ref(false)
const loading = ref(true)
const loadError = ref(false)
const showOptions = ref(false)

const selectedPetId = computed(() => Number(route.params.id) || null)
const drawerVisible = computed({
  get: () => Boolean(selectedPetId.value),
  set: visible => {
    if (!visible && selectedPetId.value) router.replace('/pets')
  }
})

function openDrawer(id) {
  return router.push(`/pets/${id}`)
}

const empty = {
  name: '', species: '猫', breed: '', sex: '未知',
  birthday: null, weight: undefined, doctor_id: null, remark: ''
}
const form = reactive({ ...empty })

async function load() {
  loading.value = true
  loadError.value = false
  try {
    list.value = await getPets()
  } catch {
    loadError.value = true
  } finally {
    loading.value = false
  }
}

function openAdd() {
  if (store.isDoctor || saving.value) return
  Object.assign(form, empty)
  showOptions.value = false
  dialog.value = true
  if (!doctors.value.length) getDoctors().then(result => { doctors.value = result }).catch(() => {})
}

async function save() {
  if (saving.value || !dialog.value || store.isDoctor) return
  const name = form.name.trim()
  if (!name) {
    ElMessage.warning('请输入宠物的名字')
    return
  }
  saving.value = true
  try {
    const pet = await addPet({ ...form, name, birthday: form.birthday || null, weight: form.weight ?? null, doctor_id: form.doctor_id || null })
    dialog.value = false
    if (store.isOwner) {
      ElMessage.success(`已为${name}建好档案`)
      await openDrawer(pet.id)
    } else {
      ElMessage.success('添加成功')
      await load()
    }
  } catch {
    // 请求失败时保留输入，方便检查及重试。
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  load()
  if (store.isOwner && !selectedPetId.value && route.query.add === '1') openAdd()
})
</script>

<style scoped>
.owner-album {
  width: min(100%, 1170px);
  margin-inline: auto;
}

.album-heading {
  display: flex;
  flex-wrap: wrap;
  align-items: end;
  justify-content: space-between;
  gap: 14px 24px;
  margin-bottom: clamp(18px, 3vw, 30px);
}

.album-heading h1 {
  color: var(--color-text);
  font-size: clamp(2rem, 4vw, 3rem);
  font-weight: 800;
  line-height: 1.15;
  letter-spacing: -.045em;
}

.album-heading p {
  margin-top: 10px;
  color: var(--color-text-secondary);
  font-size: .94rem;
  line-height: 1.65;
}

.album-add {
  display: inline-flex;
  min-height: 44px;
  align-items: center;
  gap: 8px;
  padding: 0 17px;
  border-radius: 100px;
  background: color-mix(in srgb, var(--color-primary) 39%, var(--color-bg-card));
  color: var(--color-text);
  font-size: 14px;
  font-weight: 700;
  cursor: pointer;
}

.album-add:hover { background: color-mix(in srgb, var(--color-primary) 52%, var(--color-bg-card)); }

.album-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 250px), 1fr));
  gap: clamp(14px, 2vw, 24px);
}

.album-empty {
  display: grid;
  justify-items: center;
  gap: 16px;
  padding: clamp(36px, 8vw, 80px) 20px;
  border-radius: 30px;
  background: color-mix(in srgb, var(--color-secondary) 11%, var(--color-bg-card));
}

.album-empty span { font-size: 44px; }

.album-form-help {
  margin-bottom: 16px;
  color: var(--color-text-secondary);
  font-size: 14px;
}

.album-options {
  display: inline-flex;
  min-height: 44px;
  align-items: center;
  gap: 7px;
  color: var(--color-text-secondary);
  font-weight: 650;
  cursor: pointer;
}

.album-options + .album-extra-fields { padding-top: 8px; }
.pet-form :deep(.el-date-editor.el-input) { width: 100%; }

.album-add:focus-visible,
.album-options:focus-visible {
  outline: 2px solid var(--color-primary-dark);
  outline-offset: 3px;
}

@media (max-width: 480px) {
  :global(.owner-add-dialog.el-dialog) {
    max-height: calc(100dvh - 32px);
    margin: 16px auto;
    overflow: auto;
    border-radius: 22px;
  }
}
</style>
