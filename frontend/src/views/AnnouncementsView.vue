<template>
  <AppLayout>
    <div class="page-card">
      <div style="display: flex; gap: 10px; margin-bottom: 14px">
        <el-input
          v-model="keyword"
          clearable
          placeholder="查询公告标题/内容"
          style="width: 260px"
          @keyup.enter="loadItems"
          @clear="resetSearch"
        />
        <el-button type="primary" @click="loadItems">查询</el-button>
        <el-button v-if="auth.isAdmin" type="success" @click="openCreate">发布公告</el-button>
      </div>
      <el-table
        :data="items"
        border
        v-loading="loading"
        element-loading-text="加载中..."
        @row-click="showDetail"
      >
        <el-table-column prop="title" label="公告标题" width="220" />
        <el-table-column prop="content" label="公告内容" />
        <el-table-column prop="created_at" label="发布时间" width="200" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_published ? 'success' : 'info'">{{ row.is_published ? "已发布" : "草稿" }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column v-if="auth.isAdmin" label="操作" width="200">
          <template #default="{ row }">
            <el-button size="small" @click.stop="editItem(row)">编辑</el-button>
            <el-button size="small" type="danger" @click.stop="removeItem(row.id)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>
    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑公告' : '发布公告'" width="700px">
      <el-form :model="form" label-width="90">
        <el-form-item label="标题"><el-input v-model="form.title" /></el-form-item>
        <el-form-item label="内容"><el-input v-model="form.content" type="textarea" :rows="6" /></el-form-item>
        <el-form-item label="发布状态"><el-switch v-model="form.is_published" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveItem">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="detailVisible" title="公告详情" width="58vw">
      <div style="font-size: 22px; font-weight: 700; color: #8a2a5a; margin-bottom: 12px">
        {{ detailItem.title || "-" }}
      </div>
      <div style="color: #6b7280; font-size: 15px; margin-bottom: 14px">
        发布时间：{{ detailItem.created_at || "-" }}
      </div>
      <div
        style="
          white-space: pre-wrap;
          line-height: 1.9;
          color: #374151;
          font-size: 16px;
          max-height: 60vh;
          overflow: auto;
          padding-right: 6px;
        "
      >
        {{ detailItem.content || "-" }}
      </div>
      <template #footer>
        <el-button type="primary" @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </AppLayout>
</template>

<script setup>
import { onMounted, onUnmounted, reactive, ref, watch } from "vue";
import { ElMessage } from "element-plus";
import AppLayout from "../components/AppLayout.vue";
import client from "../api/client";
import { useAuthStore } from "../stores/auth";

const auth = useAuthStore();
const keyword = ref("");
const items = ref([]);
const loading = ref(false);
const dialogVisible = ref(false);
const detailVisible = ref(false);
const detailItem = reactive({ title: "", content: "", created_at: "" });
const form = reactive({ id: null, title: "", content: "", is_published: true });

async function loadItems() {
  loading.value = true;
  try {
    const { data } = await client.get("/announcements", {
      params: {
        keyword: keyword.value,
        library_id: auth.currentLibraryId || undefined,
      },
    });
    items.value = data;
  } finally {
    loading.value = false;
  }
}
function openCreate() {
  Object.assign(form, { id: null, title: "", content: "", is_published: true });
  dialogVisible.value = true;
}
function editItem(row) {
  Object.assign(form, row);
  dialogVisible.value = true;
}
function showDetail(row) {
  if (!row) return;
  Object.assign(detailItem, {
    title: row.title || "",
    content: row.content || "",
    created_at: row.created_at || "",
  });
  detailVisible.value = true;
}
async function saveItem() {
  try {
    if (form.id) await client.put(`/announcements/${form.id}`, form);
    else await client.post("/announcements", { ...form, library_id: auth.currentLibraryId || null });
    dialogVisible.value = false;
    await loadItems();
    ElMessage.success("保存成功");
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "保存失败");
  }
}
async function removeItem(id) {
  try {
    await client.delete(`/announcements/${id}`);
    ElMessage.success("删除成功");
    await loadItems();
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "删除失败");
  }
}
onMounted(() => loadItems());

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

watch(
  () => auth.currentLibraryId,
  () => {
    loadItems().catch(() => {});
  }
);
</script>
