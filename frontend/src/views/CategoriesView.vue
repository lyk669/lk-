<template>
  <AppLayout>
    <div class="page-card">
      <div style="display: flex; justify-content: space-between; gap: 12px; margin-bottom: 14px">
        <div style="display: flex; align-items: center; gap: 10px">
          <h3 style="margin: 0">{{ auth.isAdmin ? "图书类型管理" : "图书类型查询" }}</h3>
          <el-tag type="info">共 {{ items.length }} 类</el-tag>
        </div>
        <div style="display: flex; gap: 10px">
          <el-input
            v-model="keyword"
            clearable
            placeholder="搜索类型名称"
            style="width: 220px"
            @keyup.enter="handleSearch"
            @clear="resetSearch"
          />
          <el-button type="primary" :loading="loading" @click="handleSearch">搜索</el-button>
          <!-- 首页不显示返回按钮 -->
          <el-button v-if="auth.isAdmin" type="success" @click="openCreate">新增类型</el-button>
        </div>
      </div>
      <el-table
        :data="items"
        border
        v-loading="loading"
        element-loading-text="加载中..."
        empty-text="暂无图书类型，请先新增"
        @row-click="onCategoryRowClick"
      >
        <el-table-column type="index" label="序号" width="80" />
        <el-table-column prop="name" label="类型名称" />
        <el-table-column prop="book_count" label="图书数量" width="120" />
        <el-table-column label="创建时间" width="200">
          <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
        </el-table-column>
        <el-table-column v-if="auth.isAdmin" label="操作" width="200">
          <template #default="{ row }">
            <el-button size="small" :disabled="saving" @click="editItem(row)">编辑</el-button>
            <el-button size="small" type="danger" :loading="deletingId === row.id" @click="removeItem(row)">
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <div v-if="detailVisible" style="margin-top: 16px">
        <h3 style="margin: 0 0 10px">该分类下图书信息{{ selectedCategoryName ? `：${selectedCategoryName}` : "" }}</h3>
        <el-table
          :data="categoryBooks"
          border
          v-loading="booksLoading"
          element-loading-text="加载分类图书中..."
          empty-text="该分类下暂无图书"
        >
          <el-table-column type="index" label="序号" width="80" />
          <el-table-column prop="title" label="书名" />
          <el-table-column prop="author" label="作者" />
          <el-table-column prop="publisher" label="出版社" />
          <el-table-column prop="isbn" label="ISBN" width="160" />
          <el-table-column prop="shelf_location" label="馆内位置" width="110" />
          <el-table-column prop="total_copies" label="库存总数" width="100" />
          <el-table-column prop="available_copies" label="当前可借" width="100" />
        </el-table>
      </div>
    </div>
    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑类型' : '新增类型'" width="560px">
      <el-form :model="form" label-width="80">
        <el-form-item label="类型名">
          <el-input
            v-model="form.name"
            maxlength="20"
            show-word-limit
            placeholder="请输入2-20个字符，如：计算机"
            @keyup.enter="saveItem"
          />
        </el-form-item>
        <el-form-item v-if="form.id" label="图书数量">
          <el-tag type="info">{{ form.book_count || 0 }} 本</el-tag>
        </el-form-item>
        <el-form-item v-if="nameHint" label="提示">
          <el-alert :title="nameHint" type="warning" :closable="false" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button :disabled="saving" @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveItem">保存</el-button>
        <el-button v-if="form.id" :disabled="saving" @click="saveAndViewBooks">保存并查看该类图书</el-button>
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

const auth = useAuthStore();
const items = ref([]);
const keyword = ref("");
const loading = ref(false);
const booksLoading = ref(false);
const dialogVisible = ref(false);
const saving = ref(false);
const deletingId = ref(null);
const detailVisible = ref(false);
const categoryBooks = ref([]);
const selectedCategoryName = ref("");
const nameHint = ref("");
const form = reactive({ id: null, name: "", book_count: 0 });

function formatTime(value) {
  if (!value) return "-";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return "-";
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

async function loadItems({ triggerDetail = false } = {}) {
  loading.value = true;
  try {
    const { data } = await client.get("/categories", {
      params: {
        keyword: keyword.value.trim(),
        library_id: auth.currentLibraryId || undefined,
      },
    });
    items.value = data;
    if (triggerDetail && keyword.value.trim() && data.length > 0) {
      detailVisible.value = true;
      await loadBooksByCategory(data[0].name);
    } else {
      detailVisible.value = false;
      selectedCategoryName.value = "";
      categoryBooks.value = [];
    }
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "加载分类失败");
  } finally {
    loading.value = false;
  }
}

async function loadBooksByCategory(categoryName) {
  if (!categoryName) return;
  booksLoading.value = true;
  selectedCategoryName.value = categoryName;
  try {
    const { data } = await client.get("/books", {
      params: {
        category: categoryName,
        page: 1,
        page_size: 100,
        library_id: auth.currentLibraryId || undefined,
      },
    });
    categoryBooks.value = data.items || [];
  } catch (error) {
    categoryBooks.value = [];
    ElMessage.error(error?.response?.data?.message || "加载分类图书失败");
  } finally {
    booksLoading.value = false;
  }
}

function onCategoryRowClick(row) {
  if (!row?.name) return;
  detailVisible.value = true;
  loadBooksByCategory(row.name);
}

function handleSearch() {
  loadItems({ triggerDetail: true });
}

function resetSearch() {
  keyword.value = "";
  detailVisible.value = false;
  selectedCategoryName.value = "";
  categoryBooks.value = [];
  loadItems();
}

function openCreate() {
  Object.assign(form, { id: null, name: "", book_count: 0 });
  nameHint.value = "";
  dialogVisible.value = true;
}

function editItem(row) {
  Object.assign(form, { id: row.id, name: row.name, book_count: row.book_count || 0 });
  nameHint.value = "";
  dialogVisible.value = true;
  loadBooksByCategory(row.name);
}

async function saveItem() {
  const trimmedName = form.name.trim();
  if (!trimmedName) {
    ElMessage.warning("类型名不能为空");
    return;
  }
  if (trimmedName.length < 2) {
    ElMessage.warning("类型名至少2个字符");
    return;
  }
  if (!/^[\u4e00-\u9fa5A-Za-z0-9_-]+$/.test(trimmedName)) {
    ElMessage.warning("类型名仅支持中文、英文、数字、下划线、中划线");
    return;
  }
  const duplicate = items.value.find(
    (x) => x.name.toLowerCase() === trimmedName.toLowerCase() && x.id !== form.id
  );
  if (duplicate) {
    ElMessage.warning("该类型名称已存在，请更换");
    return;
  }
  if (saving.value) return;
  saving.value = true;
  try {
    const editingId = form.id;
    if (editingId) await client.put(`/categories/${editingId}`, { name: trimmedName });
    else await client.post("/categories", { name: trimmedName });
    dialogVisible.value = false;
    await loadItems();
    // 编辑后自动展示该分类详情，避免“保存了但看不出变化”的体验
    if (editingId) {
      detailVisible.value = true;
      await loadBooksByCategory(trimmedName);
    }
    ElMessage.success("保存成功");
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "保存失败");
  } finally {
    saving.value = false;
  }
}

async function saveAndViewBooks() {
  await saveItem();
  if (!dialogVisible.value) {
    detailVisible.value = true;
    await loadBooksByCategory(form.name.trim());
  }
}

async function removeItem(row) {
  if (deletingId.value) return;
  try {
    await ElMessageBox.confirm(
      `确定删除分类“${row.name}”吗？`,
      "删除确认",
      { type: "warning" }
    );
    deletingId.value = row.id;
    await client.delete(`/categories/${row.id}`);
    ElMessage.success("删除成功");
    await loadItems();
  } catch (error) {
    if (error !== "cancel") {
      ElMessage.error(error?.response?.data?.message || "删除失败");
    }
  } finally {
    deletingId.value = null;
  }
}

watch(
  () => form.name,
  (val) => {
    const n = (val || "").trim();
    if (!n) {
      nameHint.value = "";
      return;
    }
    if (n.length < 2) {
      nameHint.value = "类型名建议至少2个字符";
      return;
    }
    const duplicate = items.value.find(
      (x) => x.name.toLowerCase() === n.toLowerCase() && x.id !== form.id
    );
    nameHint.value = duplicate ? "该名称已存在，保存会失败" : "";
  }
);

onMounted(() => loadItems());

function closeDetailPanel() {
  detailVisible.value = false;
  selectedCategoryName.value = "";
  categoryBooks.value = [];
}

function onAppBack(e) {
  if (dialogVisible.value) {
    dialogVisible.value = false;
    e.preventDefault();
    return;
  }
  if (detailVisible.value) {
    closeDetailPanel();
    e.preventDefault();
  }
}

onMounted(() => window.addEventListener("app-back", onAppBack));
onUnmounted(() => window.removeEventListener("app-back", onAppBack));

watch(
  () => auth.currentLibraryId,
  () => {
    closeDetailPanel();
    loadItems().catch(() => {});
  }
);
</script>
