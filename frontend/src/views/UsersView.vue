<template>
  <AppLayout>
    <div class="page-card">
      <div style="display: flex; gap: 10px; margin-bottom: 14px; align-items: center; flex-wrap: wrap">
        <el-input
          v-model="keyword"
          clearable
          placeholder="搜索学号/姓名/邮箱（学生）"
          style="width: 240px"
          @keyup.enter="loadUsers"
          @clear="loadUsers"
        />
        <el-button type="primary" @click="loadUsers">查询</el-button>
        <el-button v-if="!batchMode" plain @click="enterBatchMode">进入批量处理</el-button>
        <el-button v-if="batchMode" type="warning" plain :disabled="!selectedUserIds.length" @click="batchSetBorrow(true)">
          批量开借
        </el-button>
        <el-button v-if="batchMode" type="warning" plain :disabled="!selectedUserIds.length" @click="batchSetBorrow(false)">
          批量禁借
        </el-button>
        <el-button v-if="batchMode" type="danger" plain :disabled="!selectedUserIds.length" @click="batchSetActive(false)">
          批量停用
        </el-button>
        <el-button v-if="batchMode" plain @click="cancelBatch">退出批量处理</el-button>
      </div>
      <el-table
        ref="tableRef"
        :data="users"
        border
        v-loading="loading"
        element-loading-text="加载中..."
        @selection-change="onSelectionChange"
      >
        <el-table-column v-if="batchMode" type="selection" width="50" />
        <el-table-column type="index" label="序号" width="80" />
        <el-table-column prop="username" label="学号/账号" width="140" />
        <el-table-column prop="full_name" label="姓名" width="140" />
        <el-table-column prop="email" label="邮箱" />
        <el-table-column label="所属图书馆" width="150">
          <template #default="{ row }">
            {{ getLibraryName(row.library_id) }}
          </template>
        </el-table-column>
        <el-table-column label="信誉分" width="100">
          <template #default="{ row }">
            {{ row.credit_score ?? 0 }}
          </template>
        </el-table-column>
        <el-table-column label="借阅权限" width="100">
          <template #default="{ row }">{{ row.can_borrow ? "允许" : "禁用" }}</template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">{{ row.is_active ? "启用" : "停用" }}</template>
        </el-table-column>
        <el-table-column label="操作" width="300">
          <template #default="{ row }">
            <el-button size="small" type="primary" plain @click="openDetail(row)">详情</el-button>
            <el-button size="small" @click="editUser(row)">编辑</el-button>
            <el-button size="small" type="warning" @click="toggleBorrow(row)">
              {{ row.can_borrow ? "禁借" : "开借" }}
            </el-button>
            <el-button size="small" type="danger" @click="removeUser(row.id)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog v-model="dialogVisible" title="编辑学生" width="560px">
      <el-form :model="form" label-width="90">
        <el-form-item label="学号/账号">
          <el-input v-model="form.username" :disabled="Boolean(form.id)" />
        </el-form-item>
        <el-form-item label="姓名"><el-input v-model="form.full_name" /></el-form-item>
        <el-form-item label="邮箱"><el-input v-model="form.email" /></el-form-item>
        <el-form-item label="所属图书馆">
          <el-select v-model="form.library_id" style="width: 100%" placeholder="请选择图书馆">
            <el-option
              v-for="lib in auth.libraries"
              :key="lib.id"
              :label="lib.is_main ? `${lib.name}（主馆）` : lib.name"
              :value="lib.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="密码">
          <el-input v-model="form.password" type="password" placeholder="新增必填，编辑可留空不改" />
        </el-form-item>
        <el-form-item label="启用账号"><el-switch v-model="form.is_active" /></el-form-item>
        <el-form-item label="允许借阅"><el-switch v-model="form.can_borrow" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveUser">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="detailVisible" title="学生详情" width="1020px" top="6vh">
      <el-descriptions :column="3" border style="margin-bottom: 12px">
        <el-descriptions-item label="学号/账号">{{ detailUser.username || "-" }}</el-descriptions-item>
        <el-descriptions-item label="姓名">{{ detailUser.full_name || "-" }}</el-descriptions-item>
        <el-descriptions-item label="邮箱">{{ detailUser.email || "-" }}</el-descriptions-item>
        <el-descriptions-item label="信誉分">
          {{ detailUser.credit_score ?? 0 }}
        </el-descriptions-item>
        <el-descriptions-item label="借阅权限">{{ detailUser.can_borrow ? "允许" : "禁用" }}</el-descriptions-item>
        <el-descriptions-item label="账号状态">{{ detailUser.is_active ? "启用" : "停用" }}</el-descriptions-item>
      </el-descriptions>

      <div style="display: flex; gap: 10px; margin-bottom: 10px">
        <el-tag type="info">借阅记录：{{ detailBorrowings.length }} 条</el-tag>
        <el-tag type="warning">借阅中：{{ detailBorrowings.filter((x) => x.status === 'borrowed').length }}</el-tag>
        <el-tag type="danger">逾期：{{ detailBorrowings.filter((x) => x.status === 'overdue').length }}</el-tag>
        <el-tag type="success">已归还：{{ detailBorrowings.filter((x) => x.status === 'returned').length }}</el-tag>
      </div>

      <el-table
        :data="detailBorrowings"
        border
        height="360"
        v-loading="detailLoading"
        element-loading-text="加载借阅记录中..."
      >
        <el-table-column type="index" label="序号" width="80" />
        <el-table-column prop="book.title" label="图书名称" />
        <el-table-column prop="book.isbn" label="ISBN" width="160" />
        <el-table-column label="借阅时间" width="180">
          <template #default="{ row }">{{ formatTime(row.borrowed_at) }}</template>
        </el-table-column>
        <el-table-column label="到期时间" width="180">
          <template #default="{ row }">{{ formatTime(row.due_at) }}</template>
        </el-table-column>
        <el-table-column label="状态" width="120">
          <template #default="{ row }">
            <el-tag :type="statusTag(row.status)">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="归还时间" width="180">
          <template #default="{ row }">{{ row.returned_at ? formatTime(row.returned_at) : "-" }}</template>
        </el-table-column>
        <el-table-column prop="overdue_penalty_points" label="逾期扣分" width="100" />
      </el-table>

      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </AppLayout>
</template>

<script setup>
import { onMounted, onUnmounted, reactive, ref, watch } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import AppLayout from "../components/AppLayout.vue";
import client from "../api/client";
import { useAuthStore } from "../stores/auth";

const users = ref([]);
const selectedUserIds = ref([]);
const loading = ref(false);
const keyword = ref("");
const tableRef = ref();
const batchMode = ref(false);
const dialogVisible = ref(false);
const detailVisible = ref(false);
const detailLoading = ref(false);
const detailBorrowings = ref([]);
const detailUser = reactive({
  id: null,
  username: "",
  full_name: "",
  email: "",
  role: "",
  credit_score: 0,
  can_borrow: true,
  is_active: true,
});
const auth = useAuthStore();
const form = reactive({
  id: null,
  username: "",
  full_name: "",
  email: "",
  password: "",
  is_active: true,
  can_borrow: true,
  library_id: null,
});

async function loadUsers() {
  loading.value = true;
  try {
    const { data } = await client.get("/users", {
      params: {
        keyword: keyword.value.trim(),
        library_id: auth.currentLibraryId || undefined,
      },
    });
    users.value = data;
  } finally {
    loading.value = false;
  }
}

function editUser(row) {
  Object.assign(form, {
    id: row.id,
    username: row.username || "",
    full_name: row.full_name || "",
    email: row.email || "",
    password: "",
    is_active: Boolean(row.is_active),
    can_borrow: Boolean(row.can_borrow),
    library_id: row.library_id || auth.currentLibraryId || auth.libraries?.[0]?.id || null,
  });
  dialogVisible.value = true;
}

async function saveUser() {
  try {
    if (!form.id) {
      ElMessage.warning("仅支持编辑已有学生");
      return;
    }
    const payload = {
      username: form.username.trim(),
      full_name: form.full_name.trim(),
      email: form.email.trim(),
      role: "student",
      is_active: form.is_active,
      can_borrow: form.can_borrow,
      library_id: form.library_id,
    };
    if (form.password.trim()) payload.password = form.password.trim();

    await client.put(`/users/${form.id}`, payload);
    dialogVisible.value = false;
    await loadUsers();
    ElMessage.success("保存成功");
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "保存失败");
  }
}

function getLibraryName(libraryId) {
  if (!libraryId) return "-";
  const lib = auth.libraries?.find((x) => x.id === libraryId);
  return lib?.name || `馆区#${libraryId}`;
}

async function toggleBorrow(row) {
  try {
    await client.put(`/users/${row.id}`, { can_borrow: !row.can_borrow });
    ElMessage.success("借阅权限已更新");
    await loadUsers();
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "更新失败");
  }
}

async function removeUser(id) {
  try {
    await ElMessageBox.confirm("确定删除该用户吗？", "提示", { type: "warning" });
    await client.delete(`/users/${id}`);
    ElMessage.success("删除成功");
    await loadUsers();
  } catch (error) {
    if (error !== "cancel") {
      ElMessage.error(error?.response?.data?.message || "删除失败");
    }
  }
}

function onSelectionChange(rows) {
  selectedUserIds.value = (rows || []).map((x) => x.id).filter(Boolean);
}

function enterBatchMode() {
  batchMode.value = true;
}

function cancelBatch() {
  selectedUserIds.value = [];
  tableRef.value?.clearSelection?.();
  batchMode.value = false;
}

async function batchSetBorrow(enabled) {
  try {
    const { data } = await client.post("/users/batch-update", {
      ids: selectedUserIds.value,
      can_borrow: Boolean(enabled),
    });
    ElMessage.success(`${data.message}（更新 ${data.updated}，跳过 ${data.skipped}）`);
    cancelBatch();
    await loadUsers();
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "批量更新失败");
  }
}

async function batchSetActive(enabled) {
  try {
    const { data } = await client.post("/users/batch-update", {
      ids: selectedUserIds.value,
      is_active: Boolean(enabled),
    });
    ElMessage.success(`${data.message}（更新 ${data.updated}，跳过 ${data.skipped}）`);
    cancelBatch();
    await loadUsers();
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "批量更新失败");
  }
}

function formatTime(value) {
  if (!value) return "-";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return String(value);
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(
    d.getMinutes()
  )}:${pad(d.getSeconds())}`;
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

async function openDetail(row) {
  if (!row?.id) return;
  Object.assign(detailUser, row);
  detailBorrowings.value = [];
  detailVisible.value = true;
  detailLoading.value = true;
  try {
    const { data } = await client.get("/borrowings", {
      params: {
        library_id: auth.currentLibraryId || undefined,
        user_id: row.id,
        student_only: 0,
      },
    });
    detailBorrowings.value = Array.isArray(data) ? data : [];
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "加载学生借阅记录失败");
  } finally {
    detailLoading.value = false;
  }
}

onMounted(() => loadUsers());

watch(
  () => auth.currentLibraryId,
  () => {
    cancelBatch();
    loadUsers().catch(() => {});
  }
);

function onAppBack(e) {
  if (detailVisible.value) {
    detailVisible.value = false;
    e.preventDefault();
    return;
  }
  if (dialogVisible.value) {
    dialogVisible.value = false;
    e.preventDefault();
  }
}

onMounted(() => window.addEventListener("app-back", onAppBack));
onUnmounted(() => window.removeEventListener("app-back", onAppBack));
</script>
