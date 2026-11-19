<template>
  <div class="space-y-4">
    <!-- 选择宠物 + 操作条 -->
    <div class="flex flex-wrap items-center gap-3 rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-4 shadow-sm">
      <div class="flex items-center gap-2">
        <i class="fa-solid fa-paw text-[var(--color-primary)]" />
        <span class="text-sm text-[var(--color-text-secondary)]">当前宠物：</span>
        <el-select v-model="petId" class="w-40" size="large" placeholder="选择宠物" @change="load">
          <el-option v-for="p in pets" :key="p.id" :label="p.name" :value="p.id" />
        </el-select>
      </div>
      <el-button
        type="primary"
        size="large"
        :disabled="!petId"
        @click="openAdd"
      >
        <i class="fa-solid fa-plus mr-1" />登记疫苗
      </el-button>
      <span class="ml-auto text-xs text-[var(--color-text-muted)]">共 {{ list.length }} 条记录</span>
    </div>

    <!-- 空状态 -->
    <el-empty v-if="!petId" description="先选一只宠物开始登记">
      <template #image><i class="fa-solid fa-syringe text-6xl text-[var(--color-primary)]/30" /></template>
    </el-empty>
    <el-empty v-else-if="!list.length" description="还没有疫苗记录，点上面按钮登记一条吧">
      <template #image><i class="fa-solid fa-vial text-6xl text-[var(--color-primary)]/30" /></template>
    </el-empty>

    <!-- 卡片列表 -->
    <div v-else class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
      <div
        v-for="v in list"
        :key="v.id"
        class="relative rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-4 shadow-sm transition-all hover:-translate-y-0.5 hover:shadow-lg"
      >
        <div class="absolute top-4 right-4">
          <el-tag v-if="v.next_date" :type="tagType(v.next_date)" effect="light">
            <i class="fa-solid fa-clock mr-1" />{{ dueText(v.next_date) }}
          </el-tag>
          <el-tag v-else type="info" effect="light">未填下次</el-tag>
        </div>
        <h4 class="pr-20 font-semibold text-[var(--color-text)]">
          <i class="fa-solid fa-syringe mr-2 text-[var(--color-primary)]" />{{ v.vaccine_name }}
        </h4>
        <div class="mt-3 space-y-1 text-xs text-[var(--color-text-secondary)]">
          <p><i class="fa-solid fa-calendar mr-2" />接种日期：{{ v.vaccinate_date }}</p>
          <p v-if="v.next_date"><i class="fa-solid fa-calendar-check mr-2" />下次接种：{{ v.next_date }}</p>
          <p v-if="v.hospital"><i class="fa-solid fa-hospital mr-2" />医院：{{ v.hospital }}</p>
          <p v-if="v.batch_no"><i class="fa-solid fa-barcode mr-2" />批号：{{ v.batch_no }}</p>
          <p v-if="v.remark" class="pt-1"><i class="fa-solid fa-comment mr-2" />{{ v.remark }}</p>
        </div>
        <div class="mt-3 flex gap-2 border-t border-[var(--color-border-light)] pt-3">
          <el-button size="small" @click="openEdit(v)"><i class="fa-solid fa-pen mr-1" />编辑</el-button>
          <el-button size="small" type="danger" text @click="del(v)"><i class="fa-solid fa-trash mr-1" />删除</el-button>
        </div>
      </div>
    </div>

    <!-- 弹窗 -->
    <el-dialog v-model="dialog" :title="form.id ? '编辑疫苗' : '登记疫苗'" width="480px">
      <el-form :model="form" label-position="top">
        <el-form-item label="疫苗名称">
          <el-input v-model="form.vaccine_name" size="large" placeholder="如：三联、狂犬" />
        </el-form-item>
        <div class="grid grid-cols-2 gap-3">
          <el-form-item label="接种日期">
            <el-date-picker v-model="form.vaccinate_date" type="date" value-format="YYYY-MM-DD" class="w-full" size="large" />
          </el-form-item>
          <el-form-item label="下次接种">
            <el-date-picker v-model="form.next_date" type="date" value-format="YYYY-MM-DD" class="w-full" size="large" />
          </el-form-item>
        </div>
        <div class="grid grid-cols-2 gap-3">
          <el-form-item label="医院">
            <el-input v-model="form.hospital" size="large" />
          </el-form-item>
          <el-form-item label="批号">
            <el-input v-model="form.batch_no" size="large" />
          </el-form-item>
        </div>
        <el-form-item label="备注">
          <el-input v-model="form.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <div
        v-if="store.isDoctor"
        class="mb-3 rounded-xl bg-[var(--color-bg-elevated)] p-3 text-xs text-[var(--color-text-muted)]"
      >
        <i class="fa-solid fa-circle-info mr-1 text-[var(--color-primary)]" />
        本系统"开具疫苗"仅为**系统记录疫苗接种信息、自动生成下一次免疫提醒**，不具备医疗处方法律效力。
      </div>
      <template #footer>
        <el-button @click="dialog = false">取消</el-button>
        <el-button type="primary" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { addVaccine, deleteVaccine, getPets, getVaccines, updateVaccine } from '../api'
import { useUserStore } from '../store/user'
import { todayStr } from '../utils/date'
const store = useUserStore()

const pets = ref([])
const petId = ref(null)
const list = ref([])
const dialog = ref(false)

const form = reactive({
  id: null, pet_id: null, vaccine_name: '',
  vaccinate_date: '', next_date: '', hospital: '', batch_no: '', remark: ''
})

function daysLeft(dateStr) {
  const d = Math.round((new Date(dateStr) - new Date(todayStr())) / 86400000)
  return d
}
function dueText(dateStr) {
  const d = daysLeft(dateStr)
  if (d < 0) return `已过期 ${-d} 天`
  if (d === 0) return '今天到期'
  if (d <= 7) return `${d} 天后到期`
  return `还有 ${d} 天`
}
function tagType(dateStr) {
  const d = daysLeft(dateStr)
  if (d < 0) return 'danger'
  if (d <= 7) return 'warning'
  return 'success'
}

async function load() {
  if (!petId.value) return
  list.value = await getVaccines(petId.value)
}

function openAdd() {
  Object.assign(form, {
    id: null, pet_id: petId.value, vaccine_name: '',
    vaccinate_date: todayStr(), next_date: '', hospital: '', batch_no: '', remark: ''
  })
  dialog.value = true
}

function openEdit(row) {
  Object.assign(form, row)
  form.pet_id = petId.value
  dialog.value = true
}

async function save() {
  if (!form.vaccine_name || !form.vaccinate_date) { ElMessage.warning('疫苗名称和接种日期必填'); return }
  if (form.next_date && form.next_date < form.vaccinate_date) { ElMessage.warning('下次接种日期不能早于接种日期'); return }
  if (form.id) await updateVaccine(form.id, form)
  else await addVaccine(form)
  ElMessage.success('保存成功')
  dialog.value = false
  load()
}

async function del(row) {
  await ElMessageBox.confirm('确定删除这条疫苗记录？对应提醒也会删除', '提示', { type: 'warning' })
  await deleteVaccine(row.id); ElMessage.success('已删除'); load()
}

onMounted(async () => {
  pets.value = await getPets()
  if (pets.value.length) {
    petId.value = pets.value[0].id
    load()
  }
})
</script>
