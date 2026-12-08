<template>
  <div class="chat-box flex h-full flex-col">
    <!-- 消息列表 -->
    <div ref="listRef" class="relative min-h-0 flex-1 space-y-4 overflow-y-auto rounded-xl bg-[var(--color-bg-elevated)] p-4">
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
            'min-w-0 wrap-anywhere rounded-2xl px-3 py-2.5 text-sm leading-relaxed whitespace-pre-wrap shadow-sm',
            m.role === 'user'
              ? 'max-w-[85%] rounded-tr-sm bg-[var(--color-primary)] text-white'
              : 'max-w-prose rounded-tl-sm bg-[var(--color-bg-card)] text-[var(--color-text)] border border-[var(--color-border)]'
          ]"
        >
          <AssistantReply v-if="m.role === 'ai'" :text="m.text" />
          <template v-else>{{ m.text }}</template>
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
    <div class="chat-composer mt-3" :class="{ 'chat-composer-with-type': showPetType }">
      <el-select
        v-if="showPetType"
        v-model="petType"
        size="large"
        aria-label="宠物种类"
      >
        <el-option label="猫" value="猫" />
        <el-option label="狗" value="狗" />
        <el-option label="兔" value="兔" />
        <el-option label="鸟" value="鸟" />
      </el-select>
      <el-input
        v-model="question"
        maxlength="500"
        size="large"
        aria-label="养护问题"
        :placeholder="placeholder"
        @keyup.enter="send()"
        :disabled="loading"
      />
      <el-button type="primary" size="large" :loading="loading" :disabled="!question.trim()" @click="send()">
        发送
      </el-button>
    </div>
  </div>
</template>

<script setup>
import { nextTick, ref, watch } from 'vue'
import AssistantReply from './AssistantReply.vue'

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

function scrollToLatestMessage() {
  nextTick(() => {
    const list = listRef.value
    const latest = list?.lastElementChild
    if (!latest) return
    list.scrollTop = latest.clientHeight > list.clientHeight
      ? latest.offsetTop
      : list.scrollHeight
  })
}
watch([messages, () => props.loading], scrollToLatestMessage, { deep: true })

function send(input = question.value) {
  const q = input.trim()
  if (!q || props.loading) return
  emit('send', { question: q, petType: petType.value })
  messages.value.push({ role: 'user', text: q })
  question.value = ''
}

// 外部 append 一条 AI 回复
function appendAi(text) {
  messages.value.push({ role: 'ai', text })
}

defineExpose({ messages, appendAi, petType, question, send })
</script>

<style scoped>
.chat-box {
  overflow-anchor: none;
}

.chat-composer {
  display: grid;
  grid-template-columns: minmax(0, 1fr) max-content;
  align-items: center;
  gap: 0.5rem;
}

.chat-composer-with-type {
  grid-template-columns: 4.25rem minmax(0, 1fr) max-content;
}

.chat-composer > * {
  min-width: 0;
  margin: 0;
}
</style>
