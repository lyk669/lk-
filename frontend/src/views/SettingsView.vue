<template>
  <AppLayout>
    <div class="page-card">
      <h3 style="margin-top: 0">借阅规则</h3>
      <el-form :model="form" label-width="140px" style="max-width: 520px" v-loading="loading">
        <el-form-item label="借书期限（天）">
          <el-input-number v-model="form.borrow_days" :min="1" :max="60" />
        </el-form-item>
        <el-form-item label="逾期每日扣分">
          <el-input-number v-model="form.fine_points_per_day" :min="0" :max="20" />
        </el-form-item>
        <el-form-item label="每人同时最多可借（本）">
          <el-input-number v-model="form.max_borrow_count" :min="1" :max="50" />
        </el-form-item>
      </el-form>
      <el-button type="primary" :loading="saving" @click="saveSettings">保存规则</el-button>
    </div>
  </AppLayout>
</template>

<script setup>
import { onMounted, reactive, ref, watch } from "vue";
import { ElMessage } from "element-plus";
import AppLayout from "../components/AppLayout.vue";
import client from "../api/client";
import { useAuthStore } from "../stores/auth";

const auth = useAuthStore();
const loading = ref(false);
const saving = ref(false);
const form = reactive({
  borrow_days: 10,
  fine_points_per_day: 2,
  max_borrow_count: 5,
});

async function loadSettings() {
  loading.value = true;
  try {
    const { data } = await client.get("/settings", {
      params: { library_id: auth.currentLibraryId || undefined },
    });
    const map = Object.fromEntries((data || []).map((x) => [x.key, x.value]));
    form.borrow_days = Number(map.borrow_days || 10);
    form.fine_points_per_day = Number(map.fine_points_per_day || 2);
    form.max_borrow_count = Number(map.max_borrow_count || 5);
  } finally {
    loading.value = false;
  }
}

async function saveSettings() {
  saving.value = true;
  try {
    await client.put(
      "/settings",
      {
        borrow_days: form.borrow_days,
        fine_points_per_day: form.fine_points_per_day,
        max_borrow_count: form.max_borrow_count,
      },
      {
        params: { library_id: auth.currentLibraryId || undefined },
      }
    );
    ElMessage.success("借阅规则已保存");
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "保存失败");
  } finally {
    saving.value = false;
  }
}

onMounted(() => loadSettings());

watch(
  () => auth.currentLibraryId,
  () => {
    loadSettings().catch(() => {});
  }
);
</script>
