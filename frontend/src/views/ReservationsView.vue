<template>
  <AppLayout>
    <div class="page-card">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px">
        <h3 style="margin: 0">预约处理</h3>
        <div style="color: #777; font-size: 12px">
          当前馆区：{{ auth.currentLibrary?.name || "-" }}
        </div>
      </div>

      <div style="display: flex; gap: 10px; margin-bottom: 10px; align-items: center; flex-wrap: wrap">
        <el-select v-model="statusFilter" style="width: 160px" @change="loadQueue">
          <el-option label="待处理" value="waiting" />
          <el-option label="预约成功" value="approved" />
          <el-option label="已通知取书" value="notified" />
          <el-option label="已拒绝" value="rejected" />
          <el-option label="已完成" value="fulfilled" />
          <el-option label="全部" value="all" />
        </el-select>
        <el-button type="primary" @click="loadQueue">刷新</el-button>
        <el-button
          v-if="statusFilter === 'waiting' && !batchMode"
          plain
          @click="enterBatchMode"
        >
          进入批量处理
        </el-button>
        <el-button
          v-if="statusFilter === 'waiting' && batchMode"
          type="success"
          plain
          :disabled="!selectedIds.length"
          @click="batchApprove"
        >
          批量通过
        </el-button>
        <el-button
          v-if="statusFilter === 'waiting' && batchMode"
          type="danger"
          plain
          :disabled="!selectedIds.length"
          @click="batchReject"
        >
          批量拒绝
        </el-button>
        <el-button
          v-if="statusFilter === 'waiting' && batchMode"
          plain
          @click="cancelBatch"
        >
          退出批量处理
        </el-button>
      </div>

      <el-table
        ref="tableRef"
        :data="queue"
        border
        v-loading="loading"
        max-height="560"
        element-loading-text="加载中..."
        @selection-change="onSelectionChange"
      >
        <el-table-column v-if="statusFilter === 'waiting' && batchMode" type="selection" width="50" />
        <el-table-column prop="queue_rank" label="队内序号" width="100" />
        <el-table-column prop="student_username" label="学号" width="140" />
        <el-table-column prop="student_name" label="姓名" width="120" />
        <el-table-column prop="title" label="预约图书" />
        <el-table-column prop="isbn" label="ISBN" width="160" />
        <el-table-column label="状态" width="120">
          <template #default="{ row }">
            <el-tag :type="statusTag(row.status)">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="预约时间" width="180">
          <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="最近更新时间" width="180">
          <template #default="{ row }">{{ formatTime(row.updated_at) }}</template>
        </el-table-column>
        <el-table-column v-if="statusFilter === 'waiting' && !batchMode" label="操作" width="160">
          <template #default="{ row }">
            <el-button v-if="row.status === 'waiting'" link type="success" @click="approve(row)">通过</el-button>
            <el-button
              v-if="row.status === 'waiting'"
              link
              type="danger"
              @click="reject(row)"
            >
              拒绝
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </AppLayout>
</template>

<script setup>
import { onMounted, ref, watch } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import AppLayout from "../components/AppLayout.vue";
import client from "../api/client";
import { useAuthStore } from "../stores/auth";

const auth = useAuthStore();
const loading = ref(false);
const statusFilter = ref("all");
const queue = ref([]);
const selectedIds = ref([]);
const tableRef = ref();
const batchMode = ref(false);

function formatTime(value) {
  if (!value) return "-";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return String(value);
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(
    d.getMinutes()
  )}:${pad(d.getSeconds())}`;
}

function statusLabel(status) {
  const map = {
    waiting: "待处理",
    approved: "预约成功",
    rejected: "已拒绝",
    notified: "已通知取书",
    fulfilled: "已完成",
  };
  return map[status] || status;
}

function statusTag(status) {
  if (status === "waiting") return "warning";
  if (status === "approved") return "success";
  if (status === "notified") return "primary";
  if (status === "rejected") return "danger";
  return "info";
}

async function loadQueue() {
  if (!auth.isAdmin) return;
  loading.value = true;
  try {
    const { data } = await client.get("/dashboard/reservation-queue", {
      params: {
        library_id: auth.currentLibraryId || undefined,
        status: statusFilter.value,
      },
    });
    queue.value = Array.isArray(data) ? data : [];
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "加载预约队列失败");
  } finally {
    loading.value = false;
  }
}

function onSelectionChange(rows) {
  selectedIds.value = (rows || []).map((x) => x.id).filter(Boolean);
}

function enterBatchMode() {
  batchMode.value = true;
}

function cancelBatch() {
  selectedIds.value = [];
  tableRef.value?.clearSelection?.();
  batchMode.value = false;
}

async function approve(row) {
  try {
    const { data } = await client.post(`/dashboard/reservation-queue/${row.id}/approve`, null, {
      params: { library_id: auth.currentLibraryId || undefined },
    });
    ElMessage.success(data?.message || "已通过");
    await loadQueue();
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "操作失败");
  }
}

async function reject(row) {
  try {
    const { value } = await ElMessageBox.prompt("请填写拒绝原因", "拒绝预约", {
      inputPlaceholder: "例如：信息不完整、重复申请等",
      confirmButtonText: "确定拒绝",
      cancelButtonText: "取消",
      inputValidator: (v) => (String(v || "").trim() ? true : "请填写拒绝原因"),
    });
    const { data } = await client.post(
      `/dashboard/reservation-queue/${row.id}/reject`,
      { reason: String(value || "").trim() },
      { params: { library_id: auth.currentLibraryId || undefined } }
    );
    ElMessage.success(data?.message || "已拒绝");
    await loadQueue();
  } catch (error) {
    if (error === "cancel") return;
    ElMessage.error(error?.response?.data?.message || "操作失败");
  }
}

async function batchApprove() {
  try {
    const { data } = await client.post(
      "/dashboard/reservation-queue/batch-approve",
      { ids: selectedIds.value },
      { params: { library_id: auth.currentLibraryId || undefined } }
    );
    ElMessage.success(`${data.message}（通过 ${data.approved}，跳过 ${data.skipped}）`);
    cancelBatch();
    await loadQueue();
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "批量通过失败");
  }
}

async function batchReject() {
  try {
    const { value } = await ElMessageBox.prompt("请填写统一拒绝原因", "批量拒绝", {
      inputPlaceholder: "例如：资料不完整、重复申请等",
      confirmButtonText: "确定拒绝",
      cancelButtonText: "取消",
      inputValidator: (v) => (String(v || "").trim() ? true : "请填写拒绝原因"),
    });
    const { data } = await client.post(
      "/dashboard/reservation-queue/batch-reject",
      { ids: selectedIds.value, reason: String(value || "").trim() },
      { params: { library_id: auth.currentLibraryId || undefined } }
    );
    ElMessage.success(`${data.message}（拒绝 ${data.rejected}，跳过 ${data.skipped}）`);
    cancelBatch();
    await loadQueue();
  } catch (error) {
    if (error === "cancel") return;
    ElMessage.error(error?.response?.data?.message || "批量拒绝失败");
  }
}

onMounted(() => {
  loadQueue().catch(() => {});
});

watch(
  () => auth.currentLibraryId,
  () => {
    cancelBatch();
    loadQueue().catch(() => {});
  }
);

watch(statusFilter, (val) => {
  if (val !== "waiting") cancelBatch();
});
</script>
