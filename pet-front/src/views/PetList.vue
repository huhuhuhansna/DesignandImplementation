<template>
  <div class="space-y-5">
    <!-- 顶部操作条 -->
    <div class="flex flex-wrap items-center justify-between gap-3">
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

    <!-- 宠物卡片网格：桌面3列，手机单列 -->
    <div v-if="list.length" class="grid grid-cols-1 md:grid-cols-3 gap-4">
      <PetCard
        v-for="pet in list"
        :key="pet.id"
        :pet="pet"
        :next-vaccine-date="pet.next_vaccine_date"
        @click="openDrawer(pet.id)"
      />
    </div>

    <!-- 空状态 -->
    <el-empty v-if="!list.length" description="还没有宠物档案，点击右上角按钮创建第一只吧~">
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

    <!-- 新增/编辑弹窗 -->
    <el-dialog v-model="dialog" :title="form.id ? '编辑宠物' : '新增宠物'" width="520px" class="pet-form-dialog">
      <el-form :model="form" label-position="top" class="pet-form">
        <el-form-item label="名字">
          <el-input v-model="form.name" placeholder="给它取个好听的名字" size="large">
            <template #prefix><i class="fa-solid fa-paw text-[var(--color-primary)]" /></template>
          </el-input>
        </el-form-item>
        <div class="grid grid-cols-2 gap-4">
          <el-form-item label="种类">
            <el-select v-model="form.species" class="w-full" size="large">
              <el-option label="猫" value="猫" />
              <el-option label="狗" value="狗" />
              <el-option label="兔" value="兔" />
              <el-option label="鸟" value="鸟" />
              <el-option label="其他" value="其他" />
            </el-select>
          </el-form-item>
          <el-form-item label="品种">
            <el-input v-model="form.breed" placeholder="如：英短、柯基" size="large" />
          </el-form-item>
        </div>
        <div class="grid grid-cols-2 sm:grid-cols-3 gap-4">
          <el-form-item label="性别">
            <el-radio-group v-model="form.sex" size="large">
              <el-radio value="公">公</el-radio>
              <el-radio value="母">母</el-radio>
              <el-radio value="未知">未知</el-radio>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="生日">
            <el-date-picker v-model="form.birthday" type="date" value-format="YYYY-MM-DD" class="w-full" size="large" />
          </el-form-item>
          <el-form-item label="体重 (kg)">
            <el-input-number v-model="form.weight" :min="0" :max="200" :precision="2" :step="0.1" class="w-full" size="large" />
          </el-form-item>
        </div>
        <el-form-item v-if="store.isAdmin || store.isOwner" label="接诊医生">
          <el-select v-model="form.doctor_id" clearable placeholder="可不选" class="w-full" size="large">
            <el-option v-for="d in doctors" :key="d.id" :label="d.real_name" :value="d.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.remark" type="textarea" :rows="2" placeholder="饮食偏好、性格特点等" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button size="large" @click="dialog = false">取消</el-button>
        <el-button type="primary" size="large" :loading="saving" @click="save">
          <i class="fa-solid fa-check mr-1" />保存
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { addPet, API_BASE, deletePet, getDoctors, getPets, updatePet } from '../api'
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

// Drawer 状态
const drawerVisible = ref(false)
const selectedPetId = ref(null)
function openDrawer(id) {
  selectedPetId.value = id
  drawerVisible.value = true
  router.push(`/pets/${id}`)
}

// 路由 /pets/:id 自动打开 Drawer
watch(() => route.params.id, id => {
  if (id) { selectedPetId.value = Number(id); drawerVisible.value = true }
})
// 初始化时如果已经在 /pets/:id 也打开
if (route.params.id) { selectedPetId.value = Number(route.params.id); drawerVisible.value = true }

// Drawer 关闭后清理状态 + 路由回到 /pets
watch(drawerVisible, v => {
  if (!v) {
    selectedPetId.value = null
    if (route.params.id) router.replace('/pets')
  }
})

const empty = {
  id: null, name: '', species: '猫', breed: '', sex: '未知',
  birthday: null, weight: 0, doctor_id: null, remark: ''
}
const form = reactive({ ...empty })

// 医生只能改自己接诊的档案，跟后端 check_pet 一致
function canEdit(row) {
  if (store.isAdmin) return true
  if (store.isOwner) return true
  return row.doctor_id === store.user?.id
}

async function load() {
  list.value = await getPets()
}

function openAdd() {
  Object.assign(form, empty)
  dialog.value = true
}

function openEdit(row) {
  Object.assign(form, row)
  dialog.value = true
}

async function save() {
  if (!form.name) { ElMessage.warning('名字不能为空'); return }
  saving.value = true
  try {
    if (form.id) {
      await updatePet(form.id, form)
      ElMessage.success('修改成功')
    } else {
      await addPet(form)
      ElMessage.success('添加成功')
    }
    dialog.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function del(row) {
  await ElMessageBox.confirm(`确定删除 ${row.name} 的档案吗？相关记录也会删除`, '提示', {
    type: 'warning'
  })
  await deletePet(row.id)
  ElMessage.success('已删除')
  load()
}

onMounted(async () => {
  load()
  doctors.value = await getDoctors().catch(() => [])
})
</script>
