<template>
  <section class="outing-card" aria-labelledby="outing-title">
    <header class="outing-header">
      <div class="outing-title">
        <span class="outing-stamp" aria-hidden="true"><i :class="weatherIcon" /></span>
        <div>
          <h2 id="outing-title">出门看看</h2>
          <p v-if="city" class="outing-muted">{{ placeLabel(city) }}</p>
        </div>
      </div>
      <button
        ref="cityToggle" type="button" class="outing-button outings-plain"
        :aria-expanded="cityPicker" aria-controls="outing-city-picker" @click="toggleCityPicker"
      >
        <i v-if="!city && !cityPicker" class="fa-solid fa-location-dot" aria-hidden="true" />
        {{ cityPicker ? '收起' : city ? '换城市' : '选择城市' }}
      </button>
    </header>

    <p v-if="!city && !cityPicker" class="outing-muted outing-start">选个城市，看看附近天气和遛狗时段。</p>

    <div v-show="cityPicker" id="outing-city-picker" class="outing-picker">
      <form class="outing-city-form" @submit.prevent="loadPlaces()">
        <label for="outing-city">搜索城市</label>
        <div class="outing-search-row">
          <input id="outing-city" v-model.trim="query" type="search" maxlength="80" autocomplete="off" placeholder="例如：杭州" />
          <button :disabled="placesLoading" type="submit" class="outing-button">搜索</button>
        </div>
      </form>
      <p v-if="placesLoading" class="outing-muted" role="status">正在找城市…</p>
      <p v-else-if="placesError" class="outing-muted">暂时没法搜索，稍后再试。</p>
      <p v-else-if="!places.length" class="outing-muted">没找到匹配的城市，试试完整城市名。</p>
      <ul v-else class="outing-place-list" :aria-label="searched ? '搜索结果' : '常用城市'">
        <li v-for="place in places" :key="place.id">
          <button type="button" class="outing-button outings-plain" @click="selectCity(place)">{{ placeLabel(place) }}</button>
        </li>
      </ul>
    </div>

    <template v-if="city && !cityPicker">
      <div v-if="pets.length" class="outing-pet">
        <label for="outing-pet">给谁看</label>
        <select id="outing-pet" v-model="petId">
          <option v-for="pet in pets" :key="pet.id" :value="pet.id">{{ pet.name }} · {{ pet.species }}</option>
        </select>
      </div>

      <p v-if="weatherLoading || petsLoading" class="outing-muted outing-state" role="status">正在看看天气…</p>
      <div v-else-if="weatherError" class="outing-error" role="status">
        <p class="outing-muted">{{ weatherError }}</p>
        <button type="button" class="outing-button outings-plain" @click="loadForecast">重新获取</button>
      </div>

      <template v-else-if="forecast">
        <div class="outing-weather" aria-live="polite">
          <div>
            <strong class="outing-temperature">{{ degrees(forecast.current.temperature) }}</strong>
            <span class="outing-weather-name">{{ weatherName }}</span>
          </div>
          <span class="outing-muted">体感 {{ degrees(forecast.current.feels_like) }}</span>
          <span v-if="forecast.current.wind_speed != null" class="outing-muted">风速 {{ forecast.current.wind_speed }} km/h</span>
        </div>

        <div v-if="forecast.activity === 'walk'" class="outing-plan">
          <h3>{{ planTitle }}</h3>
          <p v-if="!visiblePeriods.length" class="outing-muted">{{ forecast.message }}</p>
          <ul v-else class="outing-periods">
            <li v-for="period in visiblePeriods" :key="period.start" :class="`outing-${period.status}`">
              <div class="outing-period-head">
                <strong>{{ period.start }}–{{ period.end }}</strong>
                <span class="outing-period-status">{{ statusLabels[period.status] }}</span>
              </div>
              <p class="outing-muted">体感 {{ degrees(period.feels_like) }} · 降雨概率 {{ period.rain_probability }}%</p>
              <p v-if="period.reason" class="outing-muted">{{ period.reason }}</p>
            </li>
          </ul>
          <p v-if="visiblePeriods.length" class="outing-muted outing-hint">{{ forecast.message }}</p>
        </div>
        <p v-else class="outing-muted outing-hint">{{ forecast.message }}</p>

        <footer class="outing-source">
          <span v-if="forecast.updated_at">当地时间 {{ forecast.updated_at.slice(11, 16) }}</span>
          <a href="https://open-meteo.com/" target="_blank" rel="noopener noreferrer">天气数据：Open-Meteo</a>
          <button type="button" class="outing-refresh" @click="loadForecast">更新天气</button>
        </footer>
      </template>
    </template>
  </section>
</template>

<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import request from '../api/request'

const props = defineProps({
  pets: { type: Array, required: true },
  petsLoading: { type: Boolean, required: true },
  ownerId: { type: [Number, String], required: true }
})

const cityStorageKey = `pet-outing-city:${props.ownerId}`
const city = ref(readSavedCity())
const cityPicker = ref(false)
const cityToggle = ref(null)
const query = ref('')
const searched = ref(false)
const places = ref([])
const placesLoading = ref(false)
const placesError = ref(false)
const petId = ref(null)
const selectedPet = computed(() => props.pets.find(pet => pet.id === petId.value))
const forecast = ref(null)
const weatherLoading = ref(false)
const weatherError = ref('')
let forecastRequest = 0

watch(() => props.pets, pets => {
  if (pets.some(pet => pet.id === petId.value)) return
  petId.value = (pets.find(pet => pet.species === '狗') || pets[0])?.id ?? null
}, { immediate: true })

watch([city, () => selectedPet.value?.species, () => props.petsLoading], loadForecast, { immediate: true })

function readSavedCity() {
  try {
    const saved = JSON.parse(localStorage.getItem(cityStorageKey))
    if (saved?.name && Number.isFinite(saved.latitude) && Number.isFinite(saved.longitude)) return saved
  } catch {
    // Storage can be disabled by the browser.
  }
  return null
}

function placeLabel(place) {
  const parts = [place.name]
  const region = place.region?.replace(/市$/, '')
  if (region && region !== place.name.replace(/市$/, '')) parts.push(place.region)
  if (place.country && !['中国', 'China'].includes(place.country)) parts.push(place.country)
  return parts.join(' · ')
}

function toggleCityPicker() {
  cityPicker.value = !cityPicker.value
  if (!cityPicker.value) return
  if (!places.value.length && !placesLoading.value) void loadPlaces()
}

async function loadPlaces() {
  if (placesLoading.value) return
  placesLoading.value = true
  placesError.value = false
  searched.value = Boolean(query.value)
  try {
    places.value = await request.get('/api/outing/places', { params: { q: query.value || undefined }, timeout: 12000 })
  } catch {
    placesError.value = true
  } finally {
    placesLoading.value = false
  }
}

async function selectCity(place) {
  city.value = place
  cityPicker.value = false
  try {
    localStorage.setItem(cityStorageKey, JSON.stringify(place))
  } catch {
    // The chosen city still works for the current page.
  }
  await nextTick()
  cityToggle.value?.focus()
}

async function loadForecast() {
  if (!city.value || props.petsLoading) return
  const requestId = ++forecastRequest
  weatherLoading.value = true
  weatherError.value = ''
  forecast.value = null
  try {
    const data = await request.get('/api/outing/forecast', {
      params: { latitude: city.value.latitude, longitude: city.value.longitude, species: selectedPet.value?.species || '其他' },
      timeout: 12000
    })
    if (requestId === forecastRequest) forecast.value = data
  } catch (error) {
    if (requestId !== forecastRequest) return
    const detail = error.response?.data?.detail
    weatherError.value = typeof detail === 'string' ? detail : '天气暂时取不到，稍后再试。'
  } finally {
    if (requestId === forecastRequest) weatherLoading.value = false
  }
}

const weatherCode = computed(() => forecast.value?.current.weather_code)
const weatherPresentation = computed(() => {
  const code = weatherCode.value
  if (code === 0) return ['晴', 'fa-regular fa-sun']
  if (code != null && code <= 2) return ['多云', 'fa-solid fa-cloud-sun']
  if (code === 3) return ['阴', 'fa-solid fa-cloud']
  if ([45, 48].includes(code)) return ['有雾', 'fa-solid fa-smog']
  if ([71, 73, 75, 77, 85, 86].includes(code)) return ['有雪', 'fa-regular fa-snowflake']
  if (code >= 95) return ['有雷雨', 'fa-solid fa-cloud-bolt']
  if (code >= 51) return ['有雨', 'fa-solid fa-cloud-rain']
  return ['', 'fa-solid fa-cloud-sun']
})
const weatherName = computed(() => weatherPresentation.value[0])
const weatherIcon = computed(() => weatherPresentation.value[1])
const statusLabels = { suitable: '较适合', caution: '需留意', avoid: '建议避开' }
const suitablePeriods = computed(() => forecast.value?.periods.filter(period => period.status === 'suitable') ?? [])
const visiblePeriods = computed(() => {
  const periods = forecast.value?.periods ?? []
  return (suitablePeriods.value.length ? suitablePeriods.value : periods).slice(0, 3)
})
const planTitle = computed(() => suitablePeriods.value.length ? '今天比较适合遛狗的时间' : '今天暂时没有理想的遛狗时段')

function degrees(value) {
  return Number.isFinite(value) ? `${Math.round(value)}°C` : '—'
}
</script>

<style scoped>
.outing-card {
  padding: clamp(16px, 3vw, 25px);
  border: 1px solid color-mix(in srgb, var(--home-link) 20%, transparent);
  border-radius: 24px;
  background: color-mix(in srgb, var(--home-sage) 40%, var(--home-paper));
  color: var(--home-ink);
}

.outing-header,
.outing-title,
.outing-pet,
.outing-weather,
.outing-error {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.outing-title { min-width: 0; justify-content: start; }
.outing-title h2 { font-size: 1.25rem; font-weight: 760; }
.outing-title p { overflow-wrap: anywhere; }
.outing-stamp {
  display: grid;
  flex: 0 0 47px;
  height: 47px;
  place-items: center;
  border-radius: 16px;
  background: var(--home-sage);
  color: var(--home-link);
  font-size: 1.3rem;
}

.outing-muted { color: var(--home-muted); font-size: .87rem; line-height: 1.55; }
.outing-button {
  flex-shrink: 0;
  min-height: 44px;
  padding: 8px 13px;
  border-radius: 100px;
  background: #315746;
  color: #fffef8;
  font-size: .83rem;
  font-weight: 650;
  cursor: pointer;
}
.outing-button:disabled { opacity: .55; cursor: wait; }
.outing-button i { margin-right: 3px; }
.outings-plain { background: var(--home-sage); color: var(--home-link); }
.outing-card :is(button, a, input, select):focus-visible { outline: 2px solid var(--home-link); outline-offset: 2px; }
.outing-start, .outing-error { margin-top: 12px; }

.outing-picker {
  display: grid;
  gap: 12px;
  max-width: 620px;
  margin-top: 14px;
  padding-top: 14px;
  border-top: 1px solid var(--color-border);
}
.outing-city-form label { display: block; margin-bottom: 6px; font-size: .86rem; font-weight: 650; }
.outing-search-row { display: flex; gap: 8px; }
.outing-search-row input, .outing-pet select {
  min-width: 0;
  min-height: 44px;
  padding: 8px 12px;
  border: 1px solid var(--color-border);
  border-radius: 12px;
  background: var(--home-paper);
  color: var(--home-ink);
  font-size: 1rem;
}
.outing-search-row input { flex: 1; }
.outing-place-list { display: flex; flex-wrap: wrap; gap: 8px; }
.outing-place-list li { max-width: 100%; }
.outing-place-list .outing-button { border-radius: 12px; text-align: start; overflow-wrap: anywhere; }
.outing-pet { justify-content: start; margin-top: 14px; font-size: .88rem; }
.outing-pet select { flex: 0 1 230px; }
.outing-state { margin-top: 14px; }
.outing-weather {
  align-items: baseline;
  justify-content: start;
  flex-wrap: wrap;
  column-gap: 18px;
  row-gap: 0;
  margin-top: 13px;
}
.outing-temperature { font-size: clamp(1.65rem, 5vw, 2.25rem); font-weight: 780; }
.outing-weather-name { margin-left: 10px; }
.outing-plan { margin-top: 12px; }
.outing-plan h3 { margin-bottom: 8px; font-size: .99rem; font-weight: 720; }
.outing-periods { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 210px), 1fr)); gap: 9px; }
.outing-periods li { padding: 10px 12px; border-radius: 13px; background: var(--home-paper); }
.outing-period-head { display: flex; align-items: baseline; justify-content: space-between; gap: 10px; margin-bottom: 4px; }
.outing-period-status { color: var(--home-link); font-size: .8rem; }
.outing-avoid .outing-period-status, .outing-caution .outing-period-status { color: var(--home-muted); }
.outing-hint { margin-top: 10px; }
.outing-source { display: flex; flex-wrap: wrap; gap: 6px 14px; margin-top: 12px; color: var(--home-muted); font-size: .76rem; }
.outing-source a, .outing-refresh { text-decoration: underline; text-underline-offset: 2px; }
.outing-refresh { color: var(--home-link); cursor: pointer; }

@media (max-width: 500px) {
  .outing-pet select { flex: 1; }
}
</style>
