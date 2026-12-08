<template>
  <section aria-labelledby="assistant-title">
    <h1 id="assistant-title" class="mb-4 text-xl font-semibold">宠物 AI 健康助手</h1>
    <el-tabs v-model="activeTab">
      <el-tab-pane label="宠物档案查询" name="records" lazy>
        <PetHealthAssistant />
      </el-tab-pane>
      <el-tab-pane label="通用养护问答" name="care" lazy>
        <AiChat />
      </el-tab-pane>
    </el-tabs>
  </section>
</template>

<script setup>
import { defineAsyncComponent, ref } from 'vue'
import PetHealthAssistant from '../components/PetHealthAssistant.vue'

const AiChat = defineAsyncComponent(() => import('./AiChat.vue'))
const activeTab = ref('records')
</script>
