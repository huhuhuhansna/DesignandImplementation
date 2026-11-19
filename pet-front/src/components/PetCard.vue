<template>
  <div
    class="pet-card group flex flex-col h-[380px] rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-card)] p-4 shadow-sm transition-all duration-300 hover:-translate-y-1 hover:shadow-xl cursor-pointer"
    @click="handleClick"
  >
    <!-- 宠物头像（大正方形） -->
    <div class="relative mx-auto mb-3 flex h-28 w-28 items-center justify-center overflow-hidden rounded-2xl bg-gradient-to-br from-[var(--color-primary-light)] to-[var(--color-secondary-light)]">
      <img
        v-if="props.pet.photo"
        :src="photoUrl"
        :alt="props.pet.name"
        class="h-full w-full object-cover"
      />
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
      <p><i class="fa-solid fa-cake-candles mr-1 text-[10px] text-[var(--color-primary)]/70" />{{ ageText }}  ·  <i class="fa-solid fa-weight-hanging mr-1 text-[10px] text-[var(--color-primary)]/70" />{{ pet.weight }}kg</p>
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
import { computed } from 'vue'
import { API_BASE } from '../api'
import { todayStr } from '../utils/date'

const props = defineProps({
  pet: { type: Object, required: true },
  nextVaccineDate: { type: String, default: null },
  showActions: { type: Boolean, default: true }
})

const emit = defineEmits(['click'])

const photoUrl = computed(() => {
  if (props.pet.photo) return API_BASE + props.pet.photo
  return ''
})

const petIcon = computed(() => {
  const s = props.pet.species
  if (s === '猫') return 'fa-solid fa-cat'
  if (s === '狗') return 'fa-solid fa-dog'
  if (s === '兔') return 'fa-solid fa-rabbit'
  if (s === '鸟') return 'fa-solid fa-dove'
  return 'fa-solid fa-paw'
})

const ageText = computed(() => {
  if (!props.pet.birthday) return '生日未记录'
  const birth = new Date(props.pet.birthday)
  const now = new Date()
  let years = now.getFullYear() - birth.getFullYear()
  let months = now.getMonth() - birth.getMonth()
  if (months < 0) { years--; months += 12 }
  if (years <= 0) return `${months}个月`
  if (months === 0) return `${years}岁`
  return `${years}岁${months}月`
})

const daysUntilNextVaccine = computed(() => {
  if (!props.nextVaccineDate) return null
  const today = new Date(todayStr())
  const target = new Date(props.nextVaccineDate)
  return Math.round((target - today) / 86400000)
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
