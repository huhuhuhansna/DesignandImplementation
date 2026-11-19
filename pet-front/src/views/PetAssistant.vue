<template>
  <div class="pet-assistant-page">
    <el-card>
      <template #header>
        <div class="page-header">
          <i class="fas fa-brain"></i>
          <span>宠物健康助手</span>
        </div>
      </template>
      <PetHealthAssistant />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import PetHealthAssistant from '@/components/PetHealthAssistant.vue'
</script>

<style scoped lang="css">
.pet-assistant-page {
  padding: 1rem;
}

.page-header {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 18px;
  font-weight: 600;
}

.page-header i {
  color: #409eff;
}
</style>
