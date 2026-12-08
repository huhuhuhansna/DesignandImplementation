<template>
  <div class="companion-avatar" :class="{ compact }" :style="wrapStyle">
    <!-- 只有 species 模式（宠物自身形象）才用真实照片 -->
    <img v-if="type === 'species' && photo" :src="photo" :alt="petName" class="ca-photo" draggable="false" />

    <template v-else-if="type === 'companion'">
      <img :src="avatar.image" :alt="avatar.alt" class="ca-mascot ca-bounce" width="512" height="512" draggable="false" />

      <!-- 物种选择（仅在 compact=false 时显示） -->
      <div v-if="!compact" class="ca-switch" role="group" aria-label="选择小助手形象">
        <button
          v-for="k in kinds"
          :key="k.value"
          type="button"
          class="ca-chip"
          :class="{ active: avatar.value === k.value }"
          :title="k.label"
          :aria-label="k.label"
          :aria-pressed="avatar.value === k.value"
          @click="$emit('update:companionKind', k.value)"
        >{{ k.icon }}</button>
      </div>
    </template>

    <!-- 纯物种头像（非伴侣场景） -->
    <template v-else>
      <span class="ca-emoji">{{ speciesEmoji }}</span>
      <span class="ca-pulse" aria-hidden="true"></span>
    </template>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import kitten from '../assets/assistant/kitten.webp'
import puppy from '../assets/assistant/puppy.webp'
import sprout from '../assets/assistant/sprout.webp'

const props = defineProps({
  type: { type: String, default: 'species' },     // 'species' | 'companion'
  species: { type: String, default: '通用' },
  photo: { type: String, default: '' },
  petName: { type: String, default: '小伙伴' },
  compact: Boolean,
  companionKind: { type: String, default: '' }
})

defineEmits(['update:companionKind'])

// 伴侣形象候选
const kinds = [
  { value: 'cat', label: '猫咪', icon: '🐱', image: kitten, alt: '橘猫小助手', background: '#fff1df' },
  { value: 'dog', label: '狗狗', icon: '🐶', image: puppy, alt: '垂耳狗狗小助手', background: '#fff0df' },
  { value: 'other', label: '通用', icon: '🐾', image: sprout, alt: '薄荷绿爪爪小助手', background: '#e7f4e9' }
]

// 物种 emoji fallback
const emojiMap = { 猫: '🐱', 狗: '🐶', 兔: '🐰', 仓鼠: '🐹', 鸟: '🐦', 通用: '🐾' }
const speciesEmoji = computed(() => emojiMap[props.species] || '🐾')

const avatar = computed(() => {
  const speciesKind = { 猫: 'cat', 狗: 'dog' }[props.species]
  const kind = props.companionKind || speciesKind || 'other'
  return kinds.find(item => item.value === kind) || kinds[2]
})

const wrapStyle = computed(() => {
  if (props.type === 'companion') return { background: avatar.value.background }
  if (props.photo) return {}
  const bgMap = {
    猫: 'linear-gradient(135deg, #f7d794 0%, #f5a623 100%)',
    狗: 'linear-gradient(135deg, #d4a574 0%, #8b5e3c 100%)',
    兔: 'linear-gradient(135deg, #ffeaa7 0%, #fdcb6e 100%)',
    仓鼠: 'linear-gradient(135deg, #f8b500 0%, #cd853f 100%)',
    鸟: 'linear-gradient(135deg, #87ceeb 0%, #4682b4 100%)',
    通用: 'linear-gradient(135deg, #a8e6cf 0%, #56ab91 100%)'
  }
  return { background: bgMap[props.species] || bgMap.通用 }
})
</script>

<style scoped>
.companion-avatar {
  position: relative;
  width: 100%;
  aspect-ratio: 1;
  max-height: 292px;
  border-radius: 24px;
  overflow: hidden;
  display: grid;
  place-items: center;
  box-shadow: 0 4px 16px rgba(0,0,0,0.10);
}
.compact { max-height: none; border-radius: 50%; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }

.ca-photo { width: 100%; height: 100%; object-fit: cover; user-select: none; -webkit-user-drag: none; }

.ca-mascot { width: 94%; height: auto; aspect-ratio: 1; object-fit: contain; user-select: none; }
.companion-avatar:not(.compact) .ca-mascot { width: 83%; margin-bottom: 22px; }

.ca-bounce { animation: ca-bounce 2.8s ease-in-out infinite; transform-origin: 50% 60%; }
@keyframes ca-bounce {
  0%, 100% { transform: translateY(0) scale(1); }
  50%      { transform: translateY(-4px) scale(1.02); }
}

.ca-emoji { font-size: clamp(2rem, 42%, 4.5rem); filter: drop-shadow(0 2px 4px rgba(0,0,0,0.15)); z-index: 2; }

.ca-pulse {
  position: absolute; inset: 12%;
  border-radius: 50%;
  background: rgba(255,255,255,0.3);
  animation: ca-pulse 3s ease-in-out infinite;
  z-index: 1;
}
@keyframes ca-pulse {
  0%, 100% { transform: scale(1); opacity: 0.5; }
  50%      { transform: scale(1.12); opacity: 0.25; }
}

.ca-switch {
  position: absolute;
  bottom: 8px; left: 50%;
  transform: translateX(-50%);
  display: flex; gap: 6px;
  background: rgba(255,255,255,0.85);
  backdrop-filter: blur(6px);
  border-radius: 999px;
  padding: 3px 5px;
  z-index: 5;
}
.ca-chip {
  width: 28px; height: 28px;
  border-radius: 50%;
  border: none;
  background: transparent;
  font-size: 15px;
  cursor: pointer;
  transition: all 0.2s;
  display: grid; place-items: center;
}
@media (prefers-reduced-motion: reduce) {
  .ca-bounce, .ca-pulse { animation: none; }
}
.ca-chip:hover { background: rgba(0,0,0,0.06); }
.ca-chip.active { background: #fff; box-shadow: 0 1px 4px rgba(0,0,0,0.15); transform: scale(1.1); }
</style>
