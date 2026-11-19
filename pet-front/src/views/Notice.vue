<template>
  <div class="space-y-5">
    <!-- 发布区（仅管理员） -->
    <div v-if="store.isAdmin" class="rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-5 shadow-sm">
      <h3 class="mb-4 flex items-center gap-2 text-sm font-semibold">
        <i class="fa-solid fa-bullhorn text-[var(--color-primary)]" />
        {{ form.id ? '编辑公告' : '发布公告' }}
      </h3>
      <el-form :model="form" label-position="top">
        <el-form-item label="标题">
          <el-input v-model="form.title" size="large" placeholder="公告标题" />
        </el-form-item>
        <el-form-item label="内容">
          <el-input v-model="form.content" type="textarea" :rows="4" placeholder="公告详细内容" />
        </el-form-item>
        <div class="flex items-center gap-4">
          <el-radio-group v-model="form.status">
            <el-radio :value="1">立即发布</el-radio>
            <el-radio :value="0">保存草稿</el-radio>
          </el-radio-group>
          <el-button type="primary" size="large" @click="save">
            <i class="fa-solid fa-paper-plane mr-1" />{{ form.id ? '保存修改' : '发布' }}
          </el-button>
          <el-button v-if="form.id" size="large" @click="reset">取消编辑</el-button>
        </div>
      </el-form>
    </div>

    <!-- 公告列表 -->
    <div class="rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-5 shadow-sm">
      <h3 class="mb-4 flex items-center gap-2 text-sm font-semibold">
        <i class="fa-solid fa-scroll text-[var(--color-secondary)]" />公告列表
      </h3>

      <el-empty v-if="!list.length" description="暂无公告" />

      <div v-else class="space-y-4">
        <div
          v-for="n in list"
          :key="n.id"
          class="relative rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-elevated)]/50 p-4 transition-all hover:shadow-md"
        >
          <div class="flex items-start justify-between gap-3">
            <div class="flex-1 min-w-0">
              <div class="flex items-center gap-2">
                <h4 class="font-semibold text-[var(--color-text)]">{{ n.title }}</h4>
                <el-tag v-if="n.status === 0" type="info" size="small" effect="light">草稿</el-tag>
              </div>
              <p class="mt-1 text-xs text-[var(--color-text-muted)]">
                <i class="fa-solid fa-clock mr-1" />{{ (n.create_time || '').slice(0, 10) }}
              </p>
            </div>
            <div v-if="store.isAdmin" class="flex gap-2 shrink-0">
              <el-button size="small" @click="edit(n)"><i class="fa-solid fa-pen mr-1" />编辑</el-button>
              <el-button size="small" type="danger" text @click="del(n)"><i class="fa-solid fa-trash mr-1" />删除</el-button>
            </div>
          </div>
          <p class="mt-3 text-sm text-[var(--color-text-secondary)] whitespace-pre-wrap leading-relaxed">
            {{ n.content }}
          </p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { addNotice, deleteNotice, getNotices, updateNotice } from '../api'
import { useUserStore } from '../store/user'

const store = useUserStore()
const list = ref([])
const empty = { id: null, title: '', content: '', status: 1 }
const form = reactive({ ...empty })

async function load() {
  list.value = await getNotices()
}
function edit(n) { Object.assign(form, n) }
function reset() { Object.assign(form, empty) }

async function save() {
  if (!form.title || !form.content) { ElMessage.warning('标题和内容不能为空'); return }
  if (form.id) await updateNotice(form.id, form)
  else await addNotice(form)
  ElMessage.success('保存成功')
  reset(); load()
}
async function del(n) {
  await ElMessageBox.confirm('确定删除这条公告？', '提示', { type: 'warning' })
  await deleteNotice(n.id); ElMessage.success('已删除'); load()
}

onMounted(load)
</script>
