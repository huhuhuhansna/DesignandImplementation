<template>
  <div class="space-y-4">
    <!-- 筛选条 -->
    <div class="flex flex-wrap items-center gap-3 rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-4 shadow-sm">
      <el-input
        v-model="keyword"
        placeholder="搜索用户名/姓名/手机号"
        clearable
        size="large"
        class="w-full sm:w-64"
        @keyup.enter="load"
        @clear="load"
      >
        <template #prefix><i class="fa-solid fa-magnifying-glass" /></template>
      </el-input>
      <el-select v-model="role" placeholder="全部角色" clearable size="large" class="w-32" @change="load">
        <el-option label="宠物主人" value="owner" />
        <el-option label="宠物医生" value="doctor" />
        <el-option label="系统管理员" value="admin" />
      </el-select>
      <el-button type="primary" size="large" @click="load">
        <i class="fa-solid fa-search mr-1" />查询
      </el-button>
      <el-button type="success" size="large" class="ml-auto" @click="openAdd">
        <i class="fa-solid fa-user-plus mr-1" />新增账号
      </el-button>
    </div>

    <!-- 账号表格 -->
    <div class="rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] shadow-sm overflow-hidden">
      <el-table :data="list" style="width: 100%">
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="username" label="用户名" min-width="120" />
        <el-table-column prop="real_name" label="姓名" min-width="100" />
        <el-table-column label="角色" width="120">
          <template #default="{ row }">
            <el-tag :type="roleTag(row.role)" effect="light">{{ roleName(row.role) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="phone" label="手机号" min-width="130" />
        <el-table-column prop="create_time" label="创建时间" width="160">
          <template #default="{ row }">
            {{ (row.create_time || '').slice(0, 16) }}
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.enable ? 'success' : 'info'" effect="plain">
              <i class="fa-solid mr-1" :class="row.enable ? 'fa-circle-check' : 'fa-circle-xmark'" />
              {{ row.enable ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="280" fixed="right">
          <template #default="{ row }">
            <div class="flex flex-wrap gap-1.5">
              <el-button size="small" @click="openEdit(row)"><i class="fa-solid fa-pen" /></el-button>
              <el-button size="small" type="primary" text @click="resetPwd(row)"><i class="fa-solid fa-key" /></el-button>
              <el-button
                size="small"
                :type="row.enable ? 'warning' : 'success'"
                :disabled="row.id === store.user?.id"
                @click="toggleEnable(row)"
              >
                <i :class="row.enable ? 'fa-solid fa-ban' : 'fa-solid fa-check'" />
              </el-button>
              <el-button
                size="small"
                type="danger"
                text
                :disabled="row.id === store.user?.id"
                @click="del(row)"
              >
                <i class="fa-solid fa-trash" />
              </el-button>
            </div>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 弹窗 -->
    <el-dialog v-model="dialog" :title="form.id ? '编辑账号' : '新增账号'" width="460px">
      <el-form :model="form" label-position="top">
        <el-form-item label="用户名">
          <el-input v-model="form.username" :disabled="!!form.id" size="large" />
        </el-form-item>
        <el-form-item v-if="!form.id" label="密码">
          <el-input v-model="form.password" type="password" show-password size="large" />
        </el-form-item>
        <div class="grid grid-cols-2 gap-3">
          <el-form-item label="姓名">
            <el-input v-model="form.real_name" size="large" />
          </el-form-item>
          <el-form-item label="手机号">
            <el-input v-model="form.phone" size="large" />
          </el-form-item>
        </div>
        <el-form-item label="角色">
          <el-select v-model="form.role" class="w-full" size="large" :disabled="form.id === store.user?.id">
            <el-option label="宠物主人" value="owner" />
            <el-option label="宠物医生" value="doctor" />
            <el-option label="系统管理员" value="admin" />
          </el-select>
        </el-form-item>
      </el-form>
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
import { createUser, deleteUser, getUsers, updateUser } from '../api'
import { useUserStore } from '../store/user'

const store = useUserStore()
const list = ref([])
const keyword = ref('')
const role = ref('')
const dialog = ref(false)

const empty = { id: null, username: '', password: '', real_name: '', phone: '', role: 'owner' }
const form = reactive({ ...empty })

const roleName = r => ({ owner: '宠物主人', doctor: '宠物医生', admin: '系统管理员' })[r] || r
const roleTag = r => ({ owner: 'info', doctor: 'success', admin: 'danger' })[r]

async function load() {
  list.value = await getUsers({ keyword: keyword.value, role: role.value })
}

function openAdd() { Object.assign(form, empty); dialog.value = true }
function openEdit(row) { Object.assign(form, { ...row, password: '' }); dialog.value = true }

async function save() {
  if (!form.username) { ElMessage.warning('用户名不能为空'); return }
  if (!form.id && (!form.password || form.password.length < 6)) { ElMessage.warning('密码至少 6 位'); return }
  if (form.id) {
    await updateUser(form.id, { real_name: form.real_name, phone: form.phone, role: form.role })
  } else {
    await createUser({
      username: form.username, password: form.password,
      real_name: form.real_name, phone: form.phone, role: form.role
    })
  }
  ElMessage.success('保存成功')
  dialog.value = false; load()
}

async function resetPwd(row) {
  const { value } = await ElMessageBox.prompt(
    `给 ${row.real_name || row.username} 设置新密码（至少 6 位）`,
    '重置密码',
    { inputType: 'password', inputPattern: /^.{6,}$/, inputErrorMessage: '密码至少 6 位' }
  )
  await updateUser(row.id, { password: value })
  ElMessage.success('密码已重置')
}

async function toggleEnable(row) {
  await updateUser(row.id, { enable: row.enable ? 0 : 1 })
  ElMessage.success(row.enable ? '已禁用' : '已启用')
  load()
}

async function del(row) {
  await ElMessageBox.confirm(`确定删除账号 ${row.username}？`, '提示', { type: 'warning' })
  await deleteUser(row.id); ElMessage.success('已删除'); load()
}

onMounted(load)
</script>
