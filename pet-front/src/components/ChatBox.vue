<template>
  <div class="chat-box flex h-full flex-col">
    <!-- 提示 -->
    <div
      class="mb-3 flex items-start gap-2 rounded-lg border border-[var(--color-warning)]/30 bg-[var(--color-warning)]/10 p-3 text-xs text-[var(--color-warning)]"
    >
      <i class="fa-solid fa-triangle-exclamation mt-0.5 shrink-0" />
      <span>本内容仅作养护参考，不能替代兽医诊断，宠物有异常请及时就医。</span>
    </div>

    <!-- 消息列表 -->
    <div ref="listRef" class="flex-1 space-y-4 overflow-y-auto rounded-xl bg-[var(--color-bg-elevated)] p-4">
      <div
        v-for="(m, i) in messages"
        :key="i"
        :class="[
          'flex gap-2',
          m.role === 'user' ? 'flex-row-reverse' : 'flex-row'
        ]"
      >
        <!-- 头像 -->
        <div
          :class="[
            'flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-xs',
            m.role === 'user'
              ? 'bg-[var(--color-primary)] text-white'
              : 'bg-[var(--color-secondary)] text-white'
          ]"
        >
          <i :class="m.role === 'user' ? 'fa-solid fa-user' : 'fa-solid fa-paw'" />
        </div>

        <!-- 气泡 -->
        <div
          :class="[
            'max-w-[75%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed whitespace-pre-wrap shadow-sm',
            m.role === 'user'
              ? 'rounded-tr-sm bg-[var(--color-primary)] text-white'
              : 'rounded-tl-sm bg-[var(--color-bg-card)] text-[var(--color-text)] border border-[var(--color-border)]'
          ]"
        >
          {{ m.text }}
        </div>
      </div>

      <!-- 加载中 -->
      <div v-if="loading" class="flex gap-2">
        <div
          class="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[var(--color-secondary)] text-white text-xs"
        >
          <i class="fa-solid fa-paw" />
        </div>
        <div class="rounded-2xl rounded-tl-sm bg-[var(--color-bg-card)] border border-[var(--color-border)] px-4 py-2.5">
          <div class="flex items-center gap-1">
            <span
              v-for="i in 3"
              :key="i"
              class="inline-block h-2 w-2 animate-bounce rounded-full bg-[var(--color-secondary)]"
              :style="{ animationDelay: (i - 1) * 0.15 + 's' }"
            />
          </div>
        </div>
      </div>
    </div>

    <!-- 输入区 -->
    <div class="mt-3 flex gap-2" :class="inputClass">
      <el-select
        v-if="showPetType"
        v-model="petType"
        class="w-20 shrink-0"
        size="large"
      >
        <el-option label="猫" value="猫" />
        <el-option label="狗" value="狗" />
        <el-option label="兔" value="兔" />
        <el-option label="鸟" value="鸟" />
      </el-select>
      <el-input
        v-model="question"
        size="large"
        :placeholder="placeholder"
        @keyup.enter="send"
        :disabled="loading"
      />
      <el-button type="primary" size="large" :loading="loading" @click="send">
        <i class="fa-solid fa-paper-plane mr-1" />发送
      </el-button>
    </div>
  </div>
</template>

<script setup>
import { nextTick, ref, watch } from 'vue'

const props = defineProps({
  // 初始消息
  initialMessages: { type: Array, default: () => [] },
  // 宠物类型选择器是否显示
  showPetType: { type: Boolean, default: true },
  // 输入框占位文字
  placeholder: { type: String, default: '输入你想了解的养护问题...' },
  // 加载中
  loading: { type: Boolean, default: false }
})

const emit = defineEmits(['send'])

const question = ref('')
const petType = ref('猫')
const messages = ref(
  props.initialMessages.length
    ? [...props.initialMessages]
    : [{ role: 'ai', text: '你好呀~我是你的宠物养护小助手，有什么想问的可以尽管说！' }]
)
const listRef = ref(null)

// 移动端输入区布局
const inputClass = ref('')
function updateInputClass() {
  inputClass.value = window.innerWidth < 640 ? 'flex-wrap' : ''
}
updateInputClass()
window.addEventListener('resize', updateInputClass)

function scrollBottom() {
  nextTick(() => {
    if (listRef.value) {
      listRef.value.scrollTop = listRef.value.scrollHeight
    }
  })
}
watch(messages, scrollBottom, { deep: true })

function send() {
  const q = question.value.trim()
  if (!q || props.loading) return
  emit('send', { question: q, petType: petType.value })
  messages.value.push({ role: 'user', text: q })
  question.value = ''
}

// 外部 append 一条 AI 回复
function appendAi(text) {
  messages.value.push({ role: 'ai', text })
}

defineExpose({ messages, appendAi, petType, question })
</script>
