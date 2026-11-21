<template>
  <section class="assistant-entry" aria-labelledby="assistant-title">
    <span class="assistant-mark"><i class="fa-solid fa-paw" aria-hidden="true" /></span>
    <h1 id="assistant-title">宠物小助手</h1>
    <p>问问它最近的体重、接种时间，或今天有哪些照护安排。</p>
    <button class="assistant-cta" type="button" @click="openCompanion">打开对话</button>
    <router-link to="/pets">到我的宠物上传照片或装扮 3D 桌宠</router-link>
  </section>
</template>

<script setup>
function openCompanion() {
  window.dispatchEvent(new Event('pet-companion:open'))
}
</script>

<style scoped>
.assistant-entry {
  display: grid;
  justify-items: start;
  gap: 14px;
  padding: 24px;
  border-radius: 24px;
  background: var(--color-bg-elevated);
  border: 1px solid var(--color-border);
}
.assistant-mark {
  display: grid;
  place-items: center;
  width: 44px;
  height: 44px;
  border-radius: 15px;
  color: #385a48;
  background: var(--color-secondary-light);
}
h1 { font-size: 24px; font-weight: 720; }
p { color: var(--color-text-secondary); }
.assistant-cta { min-height: 44px; padding-inline: 18px; color: white; background: #35574a; border-radius: 999px; }
a { font-size: 14px; text-decoration: underline; color: var(--color-text-secondary); }
</style>
