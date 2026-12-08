<template>
  <div class="operation-log-page">
    <el-card>
      <template #header>
        <div class="page-header">
          <i class="fas fa-history"></i>
          <span>操作日志</span>
        </div>
      </template>

      <!-- 筛选器 -->
      <el-form :model="filters" inline class="filters">
        <el-form-item label="操作类型">
          <el-select v-model="filters.action" clearable placeholder="全部">
            <el-option v-for="(label, action) in actionLabels" :key="action" :label="label" :value="action" />
          </el-select>
        </el-form-item>

        <el-form-item label="宠物">
          <el-select v-model="filters.pet_id" clearable placeholder="全部">
            <el-option
              v-for="pet in petOptions"
              :key="pet.id"
              :label="pet.name"
              :value="pet.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="applyFilters">查询</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>

      <!-- 日志表格 -->
      <el-alert v-if="failed" type="error" title="操作日志暂时无法加载" :closable="false" />
      <el-table :data="logs" stripe v-loading="loading" empty-text="暂无符合条件的操作日志">
        <el-table-column prop="create_time" label="时间" width="180" />
        <el-table-column prop="action" label="操作" width="120">
          <template #default="{ row }">
            <el-tag :type="getActionType(row.action)">{{ actionLabels[row.action] || row.action }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="资源类型" width="120">
          <template #default="{ row }">{{ resourceLabels[row.resource_type] || row.resource_type }}</template>
        </el-table-column>
        <el-table-column label="宠物" min-width="110">
          <template #default="{ row }">{{ petLabel(row.pet_id) }}</template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.status === 'success' ? 'success' : 'danger'">
              {{ row.status === 'success' ? '成功' : '失败' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="reason" label="备注" />
        <el-table-column label="详情" width="120">
          <template #default="{ row }">
            <el-button link type="primary" @click="showDetails(row)">查看</el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <el-pagination v-if="total > 0"
        v-model:current-page="page"
        v-model:page-size="pageSize"
        :page-sizes="[10, 20, 50]"
        :total="total"
        layout="total, sizes, prev, pager, next"
        @change="fetchLogs"
      />
    </el-card>

    <!-- 详情对话框 -->
    <el-dialog v-model="detailsVisible" title="操作详情" width="600px">
      <div v-if="selectedLog">
        <el-form label-width="120px">
          <el-form-item label="操作时间">
            {{ selectedLog.create_time }}
          </el-form-item>
          <el-form-item label="操作类型">
            {{ actionLabels[selectedLog.action] || selectedLog.action }}
          </el-form-item>
          <el-form-item label="资源类型">
            {{ resourceLabels[selectedLog.resource_type] || selectedLog.resource_type }}
          </el-form-item>
          <el-form-item label="宠物">
            {{ petLabel(selectedLog.pet_id) }}
          </el-form-item>
          <el-form-item label="状态">
            <el-tag :type="selectedLog.status === 'success' ? 'success' : 'danger'">
              {{ selectedLog.status === 'success' ? '成功' : '失败' }}
            </el-tag>
          </el-form-item>
          <el-form-item label="详情" v-if="selectedLog.details">
            <el-tree
              :data="formatDetails(selectedLog.details)"
              :props="{ children: 'children', label: 'label' }"
              node-key="id"
              default-expand-all
            />
          </el-form-item>
          <el-form-item label="失败原因" v-if="selectedLog.reason">
            {{ selectedLog.reason }}
          </el-form-item>
        </el-form>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, onMounted } from 'vue'
import { getPets } from '../api'
import request from '../api/request'

interface OperationLog {
  id: number
  create_time: string
  action: string
  resource_type: string
  pet_id?: number
  status: string
  reason?: string
  details?: Record<string, unknown>
}

const logs = ref<OperationLog[]>([])
const loading = ref(false)
const failed = ref(false)
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)

const filters = ref<{ action: string; pet_id: number | '' }>({
  action: '',
  pet_id: '',
})

const petOptions = ref<Array<{ id: number; name: string }>>([])
const petNames = computed(() => new Map(petOptions.value.map(pet => [pet.id, pet.name])))
const petLabel = (id?: number) => id ? (petNames.value.get(id) || `档案 #${id}`) : '—'
const actionLabels: Record<string, string> = {
  auth_generate: '授权生成',
  auth_use: '授权使用',
  medical_create: '病历创建',
  vaccine_create: '疫苗记录',
  vaccine_update: '疫苗修改',
  vaccine_delete: '疫苗删除',
}
const resourceLabels: Record<string, string> = {
  consultation_code: '接诊码',
  medical_record: '病历',
  vaccine_record: '疫苗',
}
const selectedLog = ref<OperationLog | null>(null)
const detailsVisible = ref(false)
let requestNumber = 0

// 获取日志
const fetchLogs = async () => {
  const currentRequest = ++requestNumber
  loading.value = true
  failed.value = false
  try {
    const data = await request.get<OperationLog[], { items: OperationLog[]; total: number }>('/api/logs/operations', {
      params: {
        page: page.value, page_size: pageSize.value, include_total: true,
        action: filters.value.action || undefined, pet_id: filters.value.pet_id || undefined
      }
    })
    if (currentRequest !== requestNumber) return
    logs.value = data.items
    total.value = data.total
  } catch {
    if (currentRequest !== requestNumber) return
    failed.value = true
    logs.value = []
    total.value = 0
  } finally {
    if (currentRequest === requestNumber) loading.value = false
  }
}

// 获取宠物列表
const loadPets = async () => {
  try {
    petOptions.value = await getPets()
  } catch {
    petOptions.value = []
  }
}

// 操作类型颜色
const getActionType = (action: string) => {
  const typeMap: Record<string, string> = {
    auth_generate: 'warning',
    auth_use: 'success',
    medical_create: 'info',
    vaccine_create: 'info',
    vaccine_update: 'info',
    vaccine_delete: 'danger',
  }
  return typeMap[action] || 'info'
}

// 显示详情
const showDetails = (log: OperationLog) => {
  selectedLog.value = log
  detailsVisible.value = true
}

// 格式化详情
const formatDetails = (details: Record<string, unknown>) => {
  return Object.entries(details).map(([key, value], index) => ({
    id: index,
    label: `${key}: ${JSON.stringify(value)}`,
  }))
}

const applyFilters = () => {
  if (page.value === 1) return fetchLogs()
  page.value = 1
}

const resetFilters = () => {
  filters.value = { action: '', pet_id: '' }
  applyFilters()
}

onMounted(() => {
  loadPets()
  fetchLogs()
})
</script>

<style scoped lang="css">
.operation-log-page {
  padding: 1rem;
}

.page-header {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 18px;
  font-weight: 600;
}

.page-header i {
  color: #409eff;
}

.filters {
  margin-bottom: 1rem;
}

.filters :deep(.el-select) {
  width: 8.5rem;
}

:deep(.el-table) {
  margin-bottom: 1rem;
}
</style>
