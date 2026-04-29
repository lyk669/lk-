<template>
  <AppLayout>
    <div class="page-card">
      <div style="margin-bottom: 12px; display: flex; gap: 10px; align-items: center">
        <el-input
          v-if="auth.isAdmin"
          v-model="keyword"
          clearable
          placeholder="搜索学生学号/姓名"
          style="width: 240px"
          @keyup.enter="loadBorrowings"
          @clear="loadBorrowings"
        />
        <el-button v-if="auth.isAdmin" type="primary" @click="loadBorrowings">搜索</el-button>
        <el-button v-if="auth.isAdmin" @click="refreshOverdue">刷新逾期状态</el-button>
        <el-button v-if="auth.isAdmin && !batchMode" plain @click="enterBatchMode">进入批量处理</el-button>
        <el-button
          v-if="auth.isAdmin && batchMode"
          type="warning"
          plain
          :disabled="!selectedBorrowingIds.length"
          @click="batchReturn"
        >
          批量归还
        </el-button>
        <el-button
          v-if="auth.isAdmin && batchMode"
          plain
          @click="cancelBatch"
        >
          退出批量处理
        </el-button>
        <el-select
          v-if="!auth.isAdmin"
          v-model="statusFilter"
          style="width: 160px"
          @change="applyStudentFilter"
        >
          <el-option label="全部状态" value="all" />
          <el-option label="借阅中" value="borrowed" />
          <el-option label="已逾期" value="overdue" />
          <el-option label="已归还" value="returned" />
        </el-select>
      </div>
      <div v-if="!auth.isAdmin" style="display: flex; gap: 10px; margin-bottom: 12px">
        <el-tag type="info">总记录：{{ rawBorrowings.length }}</el-tag>
        <el-tag type="warning">借阅中：{{ countByStatus("borrowed") }}</el-tag>
        <el-tag type="danger">逾期：{{ countByStatus("overdue") }}</el-tag>
        <el-tag type="success">已归还：{{ countByStatus("returned") }}</el-tag>
      </div>
      <el-table
        ref="tableRef"
        :data="borrowings"
        border
        v-loading="loading"
        element-loading-text="加载中..."
        @selection-change="onSelectionChange"
      >
        <el-table-column v-if="auth.isAdmin && batchMode" type="selection" width="50" />
        <el-table-column type="index" label="序号" width="80" />
        <el-table-column prop="book.title" label="图书名称" />
        <el-table-column prop="book.isbn" label="图书ISBN" width="160" />
        <el-table-column prop="user.username" label="借阅人" width="140" />
        <el-table-column v-if="auth.isAdmin" label="学生信誉分" width="120">
          <template #default="{ row }">
            {{ row.user?.role === "student" ? (row.user?.credit_score ?? "-") : "-" }}
          </template>
        </el-table-column>
        <el-table-column label="借阅时间" width="180">
          <template #default="{ row }">{{ formatTime(row.borrowed_at) }}</template>
        </el-table-column>
        <el-table-column label="到期时间" width="180">
          <template #default="{ row }">{{ formatTime(row.due_at) }}</template>
        </el-table-column>
        <el-table-column label="借阅状态" width="120">
          <template #default="{ row }">
            <el-tag :type="statusTag(row.status)">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="归还时间" width="180">
          <template #default="{ row }">{{ row.returned_at ? formatTime(row.returned_at) : "-" }}</template>
        </el-table-column>
        <el-table-column label="逾期扣分" width="100">
          <template #default="{ row }">{{ row.overdue_penalty_points || 0 }}</template>
        </el-table-column>
        <el-table-column :width="auth.isAdmin ? 140 : 120" label="操作">
          <template #default="{ row }">
            <el-button
              v-if="auth.isAdmin"
              size="small"
              type="primary"
              :disabled="row.status === 'returned'"
              @click="returnBook(row.id)"
            >
              归还
            </el-button>
            <el-button
              v-if="!auth.isAdmin"
              size="small"
              type="success"
              plain
              :disabled="!canRenew(row)"
              @click="renewBook(row.id)"
            >
              续借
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
const borrowings = ref([]);
const rawBorrowings = ref([]);
const loading = ref(false);
const keyword = ref("");
const studentOnly = ref(true);
const statusFilter = ref("all");
const selectedBorrowingIds = ref([]);
const tableRef = ref();
const batchMode = ref(false);

function formatTime(value) {
  if (!value) return "-";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return String(value);
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
}

function statusTag(status) {
  if (status === "returned") return "success";
  if (status === "overdue") return "danger";
  return "warning";
}

function statusLabel(status) {
  if (status === "returned") return "已归还";
  if (status === "overdue") return "已逾期";
  return "借阅中";
}

async function loadBorrowings() {
  loading.value = true;
  try {
    const { data } = await client.get("/borrowings", {
      params: {
        library_id: auth.currentLibraryId || undefined,
        keyword: auth.isAdmin ? keyword.value.trim() : undefined,
        student_only: auth.isAdmin ? 1 : undefined,
      },
    });
    rawBorrowings.value = data;
    applyStudentFilter();
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "加载借阅记录失败");
  } finally {
    loading.value = false;
  }
}

function applyStudentFilter() {
  if (auth.isAdmin || statusFilter.value === "all") {
    borrowings.value = [...rawBorrowings.value];
    return;
  }
  borrowings.value = rawBorrowings.value.filter((x) => x.status === statusFilter.value);
}

function countByStatus(status) {
  return rawBorrowings.value.filter((x) => x.status === status).length;
}

function canRenew(row) {
  if (!row || row.status !== "borrowed") return false;
  if ((row.renew_count || 0) >= 1) return false;
  if (!row.due_at) return false;
  return new Date(row.due_at).getTime() > Date.now();
}

function onSelectionChange(rows) {
  selectedBorrowingIds.value = (rows || [])
    .filter((x) => x && x.id && x.status !== "returned")
    .map((x) => x.id);
}

function enterBatchMode() {
  batchMode.value = true;
}

function cancelBatch() {
  selectedBorrowingIds.value = [];
  tableRef.value?.clearSelection?.();
  batchMode.value = false;
}

async function returnBook(id) {
  try {
    const { data } = await client.post(`/borrowings/${id}/return`);
    ElMessage.success(data.message);
    if (data.reservation_notice) {
      ElMessage.info(data.reservation_notice);
    }
    if (data.penalty_notice) {
      ElMessage.warning(data.penalty_notice);
    }
    await auth.refreshProfile().catch(() => {});
    loadBorrowings();
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "归还失败");
  }
}

async function batchReturn() {
  try {
    await ElMessageBox.confirm(
      `确定批量归还选中的 ${selectedBorrowingIds.value.length} 条记录吗？`,
      "批量归还确认",
      { type: "warning" }
    );
    const { data } = await client.post("/borrowings/batch-return", { ids: selectedBorrowingIds.value });
    ElMessage.success(
      `${data.message}（归还 ${data.returned}，跳过 ${data.skipped}，自动通知 ${data.auto_notified}）`
    );
    cancelBatch();
    await auth.refreshProfile().catch(() => {});
    await loadBorrowings();
  } catch (error) {
    if (error === "cancel") return;
    ElMessage.error(error?.response?.data?.message || "批量归还失败");
  }
}

async function refreshOverdue() {
  try {
    const { data } = await client.post("/borrowings/refresh-overdue", null, {
      params: { library_id: auth.currentLibraryId || undefined },
    });
    ElMessage.success(
      `${data.message}，逾期 ${data.overdue_count} 条，扣分处理 ${data.penalty_applied_count} 条`
    );
    await auth.refreshProfile().catch(() => {});
    loadBorrowings();
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "刷新失败");
  }
}

async function renewBook(id) {
  try {
    const { data } = await client.post(`/borrowings/${id}/renew`);
    ElMessage.success(data.message || "续借成功");
    await loadBorrowings();
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "续借失败");
  }
}

onMounted(() => {
  loadBorrowings().catch(() => {});
});

watch(
  () => auth.currentLibraryId,
  () => {
    cancelBatch();
    loadBorrowings().catch(() => {});
  }
);
</script>
