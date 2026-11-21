<template>
  <article v-if="album" class="album-card">
    <div class="album-cover" :class="coverTone" aria-hidden="true">
      <img v-if="canShowPhoto" :src="photoUrl" alt="" loading="lazy" @error="failedPhotoUrl = photoUrl" />
      <span v-else class="album-animal" aria-hidden="true">{{ petEmoji }}</span>
    </div>

    <div class="album-content">
      <div class="album-identity">
        <h2>{{ pet.name }}</h2>
        <span v-if="weightText" class="album-weight">{{ weightText }}</span>
      </div>
      <p class="album-meta">{{ albumMeta }}</p>
      <p v-if="vaccineNudge" class="album-nudge" :class="{ 'album-nudge-overdue': daysUntilNextVaccine < 0 }">
        <i class="fa-solid fa-bell" aria-hidden="true" /> {{ vaccineNudge }}
      </p>

      <div class="album-actions">
        <button type="button" class="album-detail" :aria-label="`查看${pet.name}的档案`" @click="handleClick">
          看档案
        </button>
        <router-link
          class="album-diary"
          :aria-label="`打开${pet.name}的健康日记`"
          :to="{ path: '/care', query: { pet: pet.id } }"
        >
          <i class="fa-solid fa-book-open" aria-hidden="true" /> 健康日记
        </router-link>
      </div>
    </div>
  </article>
  <div
    v-else
    class="pet-card group flex flex-col h-[380px] rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-4 shadow-sm transition-all duration-300 hover:-translate-y-1 hover:shadow-xl cursor-pointer"
    @click="handleClick"
  >
    <!-- 宠物头像（大正方形） -->
    <div class="relative mx-auto mb-3 flex h-28 w-28 items-center justify-center overflow-hidden rounded-2xl bg-gradient-to-br from-[var(--color-primary-light)] to-[var(--color-secondary-light)]">
      <img
        v-if="canShowPhoto"
        :src="photoUrl"
        :alt="props.pet.name"
        class="h-full w-full object-cover"
        @error="failedPhotoUrl = photoUrl"
      />
      <span v-else-if="pet.species === '兔'" class="text-4xl" aria-hidden="true">🐰</span>
      <i v-else :class="['text-4xl text-[var(--color-primary)]', petIcon]" />
    </div>

    <!-- 名字 + 品种标签 -->
    <div class="text-center">
      <h3 class="text-base font-bold text-[var(--color-text)]">{{ pet.name }}</h3>
      <span class="mt-1 inline-block rounded-full px-2 py-0.5 text-[11px] font-medium"
        :class="{
          'bg-amber-50 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300': pet.species === '猫',
          'bg-sky-50 text-sky-700 dark:bg-sky-900/40 dark:text-sky-300': pet.species === '狗',
          'bg-emerald-50 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-300': pet.species === '兔',
          'bg-violet-50 text-violet-700 dark:bg-violet-900/40 dark:text-violet-300': pet.species === '鸟',
          'bg-slate-50 text-slate-600 dark:bg-slate-700/40 dark:text-slate-300': !['猫','狗','兔','鸟'].includes(pet.species)
        }"
      >{{ pet.species }}</span>
    </div>

    <!-- 品种名 + 年龄 + 体重 -->
    <div class="mt-2 space-y-1 text-center text-xs text-[var(--color-text-muted)]">
      <p class="truncate">{{ pet.breed || '未登记品种' }}</p>
      <p>
        <i class="fa-solid fa-cake-candles mr-1 text-[10px] text-[var(--color-primary)]/70" />{{ ageText || '生日未记录' }}
        <span v-if="weightText"> · <i class="fa-solid fa-weight-hanging mr-1 text-[10px] text-[var(--color-primary)]/70" />{{ weightText }}</span>
      </p>
    </div>

    <!-- 疫苗情况（直接展示在卡片上） -->
    <div class="mt-3 rounded-lg border border-dashed border-[var(--color-border)] px-3 py-2 text-xs" :class="vaccineInfoClass">
      <div class="flex items-center gap-1.5">
        <i class="fa-solid fa-syringe text-[var(--color-primary)]" />
        <span class="font-medium text-[var(--color-text)]">疫苗情况</span>
      </div>
      <p class="mt-1 text-[var(--color-text-muted)] leading-relaxed">{{ vaccineInfoText }}</p>
    </div>

    <!-- 底部按钮区：只保留查看按钮（flex 撑到底部） -->
    <div class="mt-auto pt-3" v-if="showActions">
      <button class="w-full flex items-center justify-center gap-1.5 rounded-xl py-2 text-xs font-medium text-white bg-[var(--color-primary)] hover:opacity-90 transition-opacity shadow-sm"
        @click.stop="handleClick">
        <i class="fa-solid fa-folder-open" />查看详情
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { API_BASE } from '../api'
import { todayStr } from '../utils/date'

const props = defineProps({
  pet: { type: Object, required: true },
  nextVaccineDate: { type: String, default: null },
  showActions: { type: Boolean, default: true },
  album: { type: Boolean, default: false }
})

const emit = defineEmits(['click'])

const photoUrl = computed(() => {
  if (props.pet.photo) return API_BASE + props.pet.photo
  return ''
})
const failedPhotoUrl = ref('')
const canShowPhoto = computed(() => photoUrl.value && photoUrl.value !== failedPhotoUrl.value)

const coverStyles = {
  猫: { tone: 'album-peach', emoji: '🐱' },
  狗: { tone: 'album-sage', emoji: '🐶' },
  兔: { tone: 'album-violet', emoji: '🐰' },
  鸟: { tone: 'album-sky', emoji: '🐦' }
}
const coverTone = computed(() => coverStyles[props.pet.species]?.tone || 'album-peach')
const petEmoji = computed(() => coverStyles[props.pet.species]?.emoji || '🐾')
const weightText = computed(() => Number(props.pet.weight) > 0 ? `${props.pet.weight} kg` : '')

const petIcon = computed(() => {
  const s = props.pet.species
  if (s === '猫') return 'fa-solid fa-cat'
  if (s === '狗') return 'fa-solid fa-dog'
  if (s === '鸟') return 'fa-solid fa-dove'
  return 'fa-solid fa-paw'
})

const ageText = computed(() => {
  if (!props.pet.birthday) return ''
  const [year, month, day] = props.pet.birthday.split('-').map(Number)
  const now = new Date()
  const months = (now.getFullYear() - year) * 12 + now.getMonth() + 1 - month - Number(now.getDate() < day)
  if (months < 0) return ''
  if (months === 0) return '未满 1 个月'
  if (months < 12) return `${months} 个月`
  const years = `${Math.floor(months / 12)} 岁`
  return months % 12 ? `${years} ${months % 12} 个月` : years
})
const albumMeta = computed(() => [props.pet.breed || props.pet.species, ageText.value].filter(Boolean).join(' · '))

const daysUntilNextVaccine = computed(() => {
  if (!props.nextVaccineDate) return null
  const today = new Date(todayStr())
  const target = new Date(props.nextVaccineDate)
  return Math.round((target - today) / 86400000)
})

const vaccineNudge = computed(() => {
  const days = daysUntilNextVaccine.value
  if (days === null || days > 7) return ''
  if (days < 0) return '疫苗接种日期已过'
  if (days === 0) return '今天有疫苗安排'
  return `还有 ${days} 天接种疫苗`
})

// 疫苗情况文字展示
const vaccineInfoText = computed(() => {
  const count = props.pet.vaccine_count || 0
  const countText = count > 0 ? `已接种 ${count} 针` : '暂无疫苗记录'
  if (daysUntilNextVaccine.value === null) return countText
  const d = daysUntilNextVaccine.value
  if (d < 0) return `${countText} · 下次接种已过期 ${-d} 天，请尽快安排`
  if (d === 0) return `${countText} · 今天需要接种疫苗`
  if (d <= 7) return `${countText} · 即将到期，还有 ${d} 天`
  return `${countText} · 下次接种还有 ${d} 天`
})

// 疫苗情况区域颜色
const vaccineInfoClass = computed(() => {
  if (daysUntilNextVaccine.value === null) return 'bg-slate-50 dark:bg-slate-800/30'
  const d = daysUntilNextVaccine.value
  if (d < 0) return 'bg-red-50 dark:bg-red-900/20'
  if (d <= 7) return 'bg-amber-50 dark:bg-amber-900/20'
  return 'bg-emerald-50 dark:bg-emerald-900/20'
})

function handleClick() {
  emit('click', props.pet)
}
</script>

<style scoped>
.album-card {
  display: flex;
  flex-direction: column;
  min-width: 0;
  padding: 8px;
  border: 1px solid color-mix(in srgb, var(--color-border) 75%, transparent);
  border-radius: 28px;
  background: var(--color-bg-card);
  box-shadow: 0 9px 25px color-mix(in srgb, #79542c 6%, transparent);
}

.album-cover {
  --album-tint: #f8d8b4;
  position: relative;
  display: grid;
  width: 100%;
  aspect-ratio: 16 / 10;
  min-height: 145px;
  place-items: center;
  isolation: isolate;
  overflow: hidden;
  border-radius: 21px;
  background:
    radial-gradient(ellipse at 28% 27%, color-mix(in srgb, white 38%, transparent), transparent 58%),
    color-mix(in srgb, var(--album-tint) 64%, var(--color-bg-card));
}

.album-sage { --album-tint: #b9d7b3; }
.album-violet { --album-tint: #d8caed; }
.album-sky { --album-tint: #b9dce8; }

.album-cover img {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.album-animal {
  display: grid;
  width: 108px;
  height: 108px;
  place-content: center;
  border-radius: 54px 58px 50px 60px;
  background: color-mix(in srgb, var(--color-bg-card) 52%, transparent);
  font-family: 'Segoe UI Emoji', 'Apple Color Emoji', sans-serif;
  font-size: 58px;
  line-height: 1;
  transform: rotate(-6deg);
  transition: transform .2s ease;
}

.album-card:hover .album-animal { transform: rotate(0) scale(1.05); }

.album-content {
  display: flex;
  flex: 1;
  flex-direction: column;
  padding: 15px 12px 11px;
}

.album-identity {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
}

.album-identity h2 {
  font-size: 21px;
  font-weight: 700;
  overflow-wrap: anywhere;
}

.album-weight,
.album-meta {
  color: var(--color-text-secondary);
  font-size: 13px;
}

.album-weight { white-space: nowrap; }
.album-meta { margin-top: 4px; }

.album-nudge {
  margin-top: 9px;
  color: color-mix(in srgb, #b57227 62%, var(--color-text));
  font-size: 12px;
}

.album-nudge-overdue { color: color-mix(in srgb, var(--color-danger) 70%, var(--color-text)); }

.album-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  margin-top: auto;
  padding-top: 16px;
}

.album-detail,
.album-diary {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  min-height: 44px;
  border-radius: 16px;
  padding: 0 12px;
  font-size: 13px;
  font-weight: 650;
  cursor: pointer;
}

.album-detail { color: var(--color-text-secondary); }
.album-detail:hover { background: var(--color-bg); }

.album-diary {
  background: color-mix(in srgb, var(--color-secondary) 20%, var(--color-bg-card));
  color: var(--color-text);
}

.album-diary:hover { background: color-mix(in srgb, var(--color-secondary) 32%, var(--color-bg-card)); }

.album-card :focus-visible {
  outline: 2px solid var(--color-secondary-dark);
  outline-offset: 2px;
}

@media (prefers-reduced-motion: reduce) {
  .album-animal { transition: none; }
}
</style>
