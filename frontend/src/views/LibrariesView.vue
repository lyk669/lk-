<template>
  <AppLayout>
    <div class="page-card">
      <div style="display: flex; justify-content: space-between; gap: 10px; margin-bottom: 14px">
        <div style="display: flex; align-items: center; gap: 10px">
          <el-button v-if="detailVisible" plain @click="backToList">返回</el-button>
          <h3 style="margin: 0">{{ auth.isAdmin ? "图书馆管理" : "图书馆信息" }}</h3>
        </div>
        <div style="display: flex; gap: 10px">
          <el-button v-if="auth.isAdmin" type="success" @click="openCreate">新增馆区</el-button>
        </div>
      </div>
      <el-table
        :data="items"
        border
        v-loading="loading"
        element-loading-text="加载中..."
        empty-text="暂无图书馆信息"
        @row-click="onRowClick"
      >
        <el-table-column prop="name" label="图书馆名称" />
        <el-table-column prop="location" label="地址" />
        <el-table-column prop="contact_phone" label="电话" />
        <el-table-column prop="open_hours" label="开放时间" />
        <el-table-column prop="description" label="简介" />
        <el-table-column label="主馆" width="90">
          <template #default="{ row }">
            <el-tag v-if="row.is_main" type="success">主馆</el-tag>
            <el-tag v-else type="info">-</el-tag>
          </template>
        </el-table-column>
        <el-table-column v-if="auth.isAdmin" label="操作" width="200">
          <template #default="{ row }">
            <el-button size="small" @click="editItem(row)">编辑</el-button>
            <el-button size="small" type="danger" @click="removeItem(row.id)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <div v-if="detailVisible" style="margin-top: 16px">
        <h3 style="margin: 0 0 10px">图书馆信息{{ selected?.name ? `：${selected.name}` : "" }}</h3>
        <el-card>
          <el-descriptions :column="2" border>
            <el-descriptions-item label="名称">{{ selected?.name || "-" }}</el-descriptions-item>
            <el-descriptions-item label="地址">{{ selected?.location || "-" }}</el-descriptions-item>
            <el-descriptions-item label="电话">{{ selected?.contact_phone || "-" }}</el-descriptions-item>
            <el-descriptions-item label="开放时间">{{ selected?.open_hours || "-" }}</el-descriptions-item>
            <el-descriptions-item label="简介" :span="2">
              {{ selected?.description || "-" }}
            </el-descriptions-item>
          </el-descriptions>
          <div v-if="auth.isAdmin" style="margin-top: 12px; display: flex; gap: 10px">
            <el-button
              type="success"
              plain
              :disabled="selected?.id === auth.currentLibraryId"
              @click="switchCurrentLibrary"
            >
              {{ selected?.id === auth.currentLibraryId ? "当前管理中" : "切换到该图书馆管理" }}
            </el-button>
            <el-button
              type="primary"
              plain
              :disabled="selected?.is_main"
              @click="setAsMain"
            >
              {{ selected?.is_main ? "当前已是主图书馆" : "设为主图书馆" }}
            </el-button>
          </div>
        </el-card>
        <div style="margin-top: 10px; color: #6b7280; font-size: 13px">提示：点击上方表格行查看详情。</div>
      </div>
    </div>
    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑图书馆' : '新增图书馆'" width="620px">
      <el-form :model="form" label-width="90">
        <el-form-item label="名称"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="地址"><el-input v-model="form.location" /></el-form-item>
        <el-form-item label="电话"><el-input v-model="form.contact_phone" /></el-form-item>
        <el-form-item label="开放时间">
          <el-date-picker
            v-model="form.open_hours"
            type="date"
            placeholder="请选择日期"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="简介"><el-input v-model="form.description" type="textarea" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveItem">保存</el-button>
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
const items = ref([]);
const loading = ref(false);
const dialogVisible = ref(false);
const detailVisible = ref(false);
const selected = ref(null);
const form = reactive({
  id: null,
  name: "",
  location: "",
  contact_phone: "",
  open_hours: "",
  description: "",
});
async function loadItems({ showDetail = false } = {}) {
  loading.value = true;
  try {
    const { data } = await client.get("/libraries");
    items.value = data;
    if (showDetail) {
      detailVisible.value = true;
    }
  } catch (error) {
    // 接口异常时，用顶部已加载的馆区列表兜底，避免页面空白
    items.value = Array.isArray(auth.libraries) ? [...auth.libraries] : [];
    ElMessage.error(error?.response?.data?.message || "加载图书馆失败，请检查后端服务");
  } finally {
    loading.value = false;
  }
}
function openCreate() {
  Object.assign(form, { id: null, name: "", location: "", contact_phone: "", open_hours: "", description: "" });
  dialogVisible.value = true;
}
function editItem(row) {
  Object.assign(form, row);
  dialogVisible.value = true;
}
async function saveItem() {
  try {
    if (form.id) await client.put(`/libraries/${form.id}`, form);
    else await client.post("/libraries", form);
    dialogVisible.value = false;
    await loadItems();
    ElMessage.success("保存成功");
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "保存失败");
  }
}
async function removeItem(id) {
  try {
    await client.delete(`/libraries/${id}`);
    ElMessage.success("删除成功");
    await loadItems();
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "删除失败");
  }
}

function backToList() {
  detailVisible.value = false;
  selected.value = null;
}

function onRowClick(row) {
  selected.value = row;
  detailVisible.value = true;
}

async function setAsMain() {
  if (!selected.value?.id) return;
  try {
    await client.post(`/libraries/${selected.value.id}/set-main`);
    ElMessage.success("已设置为主图书馆");
    await auth.loadLibraries().catch(() => {});
    await loadItems();
    // 切到主馆
    auth.setCurrentLibrary(selected.value.id);
    selected.value = items.value.find((x) => x.id === selected.value.id) || selected.value;
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "设置失败");
  }
}

function switchCurrentLibrary() {
  if (!selected.value?.id) return;
  auth.setCurrentLibrary(selected.value.id);
  ElMessage.success(`已切换到：${selected.value.name}`);
}

watch(
  () => auth.currentLibraryId,
  (id) => {
    // 切换馆区时，详情页如果打开则跟随切换到对应馆区
    if (!id) return;
    const target = items.value.find((x) => x.id === id) || null;
    if (detailVisible.value && target) selected.value = target;
  }
);

onMounted(() => loadItems());

function onAppBack(e) {
  if (dialogVisible.value) {
    dialogVisible.value = false;
    e.preventDefault();
    return;
  }
  if (detailVisible.value) {
    backToList();
    e.preventDefault();
  }
}

onMounted(() => window.addEventListener("app-back", onAppBack));
onUnmounted(() => window.removeEventListener("app-back", onAppBack));
</script>
