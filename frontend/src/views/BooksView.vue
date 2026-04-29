<template>
  <AppLayout>
    <div class="page-card">
      <div style="display: flex; gap: 10px; margin-bottom: 14px; align-items: center; flex-wrap: wrap">
        <el-input
          v-model="keyword"
          clearable
          placeholder="搜索书名/作者"
          style="max-width: 260px"
          @keyup.enter="loadBooks"
          @clear="resetSearch"
        />
        <el-button type="primary" @click="loadBooks">查询</el-button>
        <el-input
          v-model="isbnKeyword"
          clearable
          placeholder="ISBN"
          style="max-width: 180px"
          @keyup.enter="loadBooks"
          @clear="loadBooks"
        />
        <el-input
          v-model="categoryKeyword"
          clearable
          placeholder="分类"
          style="max-width: 150px"
          @keyup.enter="loadBooks"
          @clear="loadBooks"
        />
        <el-switch
          v-if="!auth.isAdmin"
          v-model="onlyAvailable"
          inline-prompt
          active-text="只看可借"
          inactive-text="全部图书"
        />
        <el-input-number
          v-if="!auth.isAdmin"
          v-model="minAvailable"
          :min="0"
          :max="99"
          size="small"
          controls-position="right"
          @change="loadBooks"
        />
        <span v-if="!auth.isAdmin" style="color: #6b7280; font-size: 12px">最少可借数量</span>
        <el-button v-if="auth.isAdmin" type="success" @click="openCreate">新增图书</el-button>
      </div>
      <el-alert
        v-if="!auth.isAdmin"
        type="info"
        :closable="false"
        style="margin-bottom: 12px"
        :title="`借阅规则：借期 ${borrowDays} 天；逾期每日扣 ${finePointsPerDay} 分；每人同时最多可借 ${maxBorrowCount} 本。`"
      />

      <el-table :data="displayBooks" border v-loading="loading" element-loading-text="加载中...">
        <el-table-column label="封面" width="90">
          <template #default="{ row }">
            <el-image
              v-if="row.cover_url"
              :src="getCoverUrl(row.cover_url)"
              fit="cover"
              style="width: 42px; height: 60px; border-radius: 4px"
            />
            <div v-else class="cover-placeholder">封面</div>
          </template>
        </el-table-column>
        <el-table-column prop="title" label="书名" />
        <el-table-column prop="author" label="作者" />
        <el-table-column prop="publisher" label="出版社" />
        <el-table-column prop="isbn" label="ISBN" />
        <el-table-column label="分类">
          <template #default="{ row }">{{ row.category?.name || "-" }}</template>
        </el-table-column>
        <el-table-column prop="shelf_location" label="馆内位置" width="110" />
        <el-table-column prop="total_copies" label="库存总数" width="100" />
        <el-table-column prop="available_copies" label="当前可借" width="100" />
        <el-table-column label="库存状态" width="110">
          <template #default="{ row }">
            <el-tag :type="row.available_copies > 0 ? 'success' : 'warning'">
              {{ row.available_copies > 0 ? "可借" : auth.isAdmin ? "无库存" : "可预约" }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column :width="auth.isAdmin ? 320 : 120" label="操作">
          <template #default="{ row }">
            <el-button v-if="!auth.isAdmin" size="small" type="primary" @click="borrow(row.id)">
              {{ row.available_copies > 0 ? "借阅" : "预约" }}
            </el-button>
            <el-button v-if="auth.isAdmin" size="small" @click="editBook(row)">编辑</el-button>
            <el-button v-if="auth.isAdmin" size="small" type="success" plain @click="adjustStock(row.id, 1)">
              库存+1
            </el-button>
            <el-button v-if="auth.isAdmin" size="small" type="warning" plain @click="adjustStock(row.id, -1)">
              库存-1
            </el-button>
            <el-button v-if="auth.isAdmin" size="small" type="danger" @click="removeBook(row.id)">
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog
      v-model="dialogVisible"
      :title="form.id ? '编辑图书' : '新增图书'"
      width="820px"
      class="book-dialog"
    >
      <el-form :model="form" label-width="96px" class="book-form">
        <el-form-item v-if="auth.isAdmin" label="所属图书馆">
          <el-select v-model="form.library_id" placeholder="请选择图书馆（馆区）" style="width: 100%">
            <el-option
              v-for="lib in auth.libraries"
              :key="lib.id"
              :label="lib.is_main ? `${lib.name}（主馆）` : lib.name"
              :value="lib.id"
            />
          </el-select>
          <div style="margin-top: 6px; color: #6b7280; font-size: 12px">
            提示：这里决定这本书属于哪个馆区（切换馆区时图书列表会跟着变化）。
          </div>
        </el-form-item>
        <el-form-item v-if="auth.isAdmin" label="馆内位置">
          <div style="display: flex; align-items: center; gap: 10px; width: 100%">
            <el-select v-model="locationFloor" placeholder="楼层" style="width: 160px">
              <el-option :value="1" label="1楼" />
              <el-option :value="2" label="2楼" />
              <el-option :value="3" label="3楼" />
            </el-select>
            <el-select v-model="locationSide" placeholder="方向" style="width: 160px">
              <el-option value="东" label="东" />
              <el-option value="西" label="西" />
            </el-select>
            <el-input v-model="form.shelf_location" placeholder="例如：3楼西（可手动调整）" style="flex: 1" />
          </div>
          <div style="margin-top: 6px; color: #6b7280; font-size: 12px">
            共有 1-3 楼。选择楼层/方向会自动填写位置。
          </div>
        </el-form-item>
        <el-form-item label="封面图片">
          <div style="display: flex; align-items: center; gap: 14px">
            <el-image
              v-if="coverPreviewUrl"
              :src="coverPreviewUrl"
              fit="cover"
              style="width: 84px; height: 120px; border-radius: 8px; border: 1px solid #f1d5e3"
            />
            <div v-else class="cover-preview-placeholder">暂无封面</div>
            <el-upload
              :show-file-list="false"
              :auto-upload="false"
              accept=".jpg,.jpeg,.png,.webp"
              :on-change="onCoverSelected"
            >
              <el-button>选择图片</el-button>
            </el-upload>
            <el-button v-if="coverFile" type="danger" plain @click="clearCover">清除</el-button>
          </div>
          <div style="margin-top: 8px; color: #6b7280; font-size: 12px">
            支持 jpg/jpeg/png/webp。保存图书后会自动上传封面。
          </div>
        </el-form-item>
        <el-form-item label="书名"><el-input v-model="form.title" size="large" /></el-form-item>
        <el-form-item label="作者"><el-input v-model="form.author" size="large" /></el-form-item>
        <el-form-item label="ISBN"><el-input v-model="form.isbn" size="large" /></el-form-item>
        <el-form-item label="出版社"><el-input v-model="form.publisher" size="large" /></el-form-item>
        <el-form-item label="分类">
          <el-select
            v-model="form.category"
            filterable
            clearable
            placeholder="请选择已有分类"
            size="large"
            style="width: 100%"
          >
            <el-option v-for="name in categoryOptions" :key="name" :label="name" :value="name" />
          </el-select>
        </el-form-item>
        <el-form-item label="库存总数">
          <el-input-number v-model="form.total_copies" :min="1" size="large" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveBook">保存</el-button>
      </template>
    </el-dialog>
  </AppLayout>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import AppLayout from "../components/AppLayout.vue";
import client, { toAbsoluteUrl } from "../api/client";
import { useAuthStore } from "../stores/auth";

const auth = useAuthStore();
const books = ref([]);
const keyword = ref("");
const isbnKeyword = ref("");
const categoryKeyword = ref("");
const onlyAvailable = ref(false);
const minAvailable = ref(0);
const loading = ref(false);
const dialogVisible = ref(false);
const categoryOptions = ref([]);
const borrowDays = ref(10);
const finePointsPerDay = ref(2);
const maxBorrowCount = ref(5);
const coverFile = ref(null);
const coverPreviewUrl = ref("");
const form = reactive({
  id: null,
  title: "",
  author: "",
  publisher: "",
  isbn: "",
  category: "",
  shelf_location: "",
  total_copies: 1,
  library_id: null,
});
const locationFloor = ref(null);
const locationSide = ref("");

const displayBooks = computed(() => {
  if (auth.isAdmin || !onlyAvailable.value) return books.value;
  return books.value.filter((x) => (x.available_copies || 0) > 0);
});

async function loadBooks() {
  loading.value = true;
  try {
    const { data } = await client.get("/books", {
      params: {
        keyword: keyword.value,
        isbn: isbnKeyword.value,
        category_keyword: categoryKeyword.value,
        only_available: !auth.isAdmin && onlyAvailable.value ? 1 : undefined,
        min_available: !auth.isAdmin && minAvailable.value > 0 ? minAvailable.value : undefined,
        library_id: auth.currentLibraryId || undefined,
      },
    });
    books.value = data.items;
  } finally {
    loading.value = false;
  }
}

async function loadCategoryOptions() {
  try {
    const { data } = await client.get("/categories");
    categoryOptions.value = (Array.isArray(data) ? data : []).map((x) => x.name).filter(Boolean);
  } catch {
    categoryOptions.value = [];
  }
}

async function loadRuleConfig() {
  try {
    const { data } = await client.get("/settings", {
      params: { library_id: auth.currentLibraryId || undefined },
    });
    const map = Object.fromEntries((Array.isArray(data) ? data : []).map((x) => [x.key, x.value]));
    borrowDays.value = Number(map.borrow_days || 10);
    finePointsPerDay.value = Number(map.fine_points_per_day || 2);
    maxBorrowCount.value = Number(map.max_borrow_count || 5);
  } catch {
    borrowDays.value = 10;
    finePointsPerDay.value = 2;
    maxBorrowCount.value = 5;
  }
}

function openCreate() {
  Object.assign(form, {
    id: null,
    title: "",
    author: "",
    publisher: "",
    isbn: "",
    category: "",
    shelf_location: "",
    total_copies: 1,
    library_id: auth.currentLibraryId || null,
  });
  locationFloor.value = 3;
  locationSide.value = "西";
  form.shelf_location = `${locationFloor.value}楼${locationSide.value}`;
  coverFile.value = null;
  coverPreviewUrl.value = "";
  dialogVisible.value = true;
}

function editBook(row) {
  Object.assign(form, {
    id: row.id,
    title: row.title,
    author: row.author,
    publisher: row.publisher || "",
    isbn: row.isbn,
    category: row.category?.name || "",
    shelf_location: row.shelf_location || "",
    total_copies: row.total_copies,
    library_id: row.library_id ?? auth.currentLibraryId ?? null,
  });
  parseShelfLocationToPicker(form.shelf_location);
  coverFile.value = null;
  coverPreviewUrl.value = row.cover_url ? toAbsoluteUrl(row.cover_url) : "";
  dialogVisible.value = true;
}

function parseShelfLocationToPicker(value) {
  const raw = String(value || "").trim();
  const m = raw.match(/^([1-3])楼([东西])$/);
  if (!m) {
    locationFloor.value = null;
    locationSide.value = "";
    return;
  }
  locationFloor.value = Number(m[1]);
  locationSide.value = m[2];
}

watch([locationFloor, locationSide], ([f, s]) => {
  if (!f || !s) return;
  form.shelf_location = `${f}楼${s}`;
});

async function saveBook() {
  try {
    if (auth.isAdmin && !form.library_id) {
      ElMessage.warning("请选择所属图书馆（馆区）");
      return;
    }
    let savedBook = null;
    if (form.id) {
      const { data } = await client.put(`/books/${form.id}`, form);
      savedBook = data;
    } else {
      const { data } = await client.post("/books", form);
      savedBook = data;
    }

    ElMessage.success("图书保存成功");

    if (coverFile.value && savedBook?.id) {
      const formData = new FormData();
      formData.append("file", coverFile.value);
      try {
        await client.post(`/books/${savedBook.id}/cover`, formData, {
          headers: { "Content-Type": "multipart/form-data" },
        });
        ElMessage.success("封面上传成功");
      } catch (error) {
        ElMessage.warning(error?.response?.data?.message || "封面上传失败（图书已保存）");
      }
    }

    dialogVisible.value = false;
    coverFile.value = null;
    coverPreviewUrl.value = "";
    loadBooks();
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "保存失败");
  }
}

async function removeBook(id) {
  try {
    await ElMessageBox.confirm("确定删除该图书吗？", "提示", { type: "warning" });
    await client.delete(`/books/${id}`);
    ElMessage.success("删除成功");
    loadBooks();
  } catch (error) {
    if (error !== "cancel") {
      ElMessage.error(error?.response?.data?.message || "删除失败");
    }
  }
}

async function adjustStock(id, delta) {
  try {
    await client.post(`/books/${id}/stock-adjust`, { delta });
    ElMessage.success(`库存已${delta > 0 ? "增加" : "减少"}`);
    loadBooks();
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "库存调整失败");
  }
}

async function borrow(bookId) {
  try {
    const { data: myBorrowings } = await client.get("/borrowings", {
      params: {
        library_id: auth.currentLibraryId || undefined,
      },
    });
    const activeCount = (Array.isArray(myBorrowings) ? myBorrowings : []).filter((x) =>
      ["borrowed", "overdue"].includes(x.status)
    ).length;
    const remainingCount = Math.max(0, Number(maxBorrowCount.value || 0) - activeCount);
    await ElMessageBox.confirm(
      `借阅规则：借期 ${borrowDays.value} 天；逾期每日扣 ${finePointsPerDay.value} 分；每人同时最多可借 ${maxBorrowCount.value} 本；当前你还可以借 ${remainingCount} 本。`,
      "借阅规则确认",
      {
        confirmButtonText: "我已知晓，继续",
        cancelButtonText: "取消",
        type: "info",
      }
    );
    const { data } = await client.post("/borrowings/borrow", { book_id: bookId });
    ElMessage.success(data.message);
    loadBooks();
  } catch (error) {
    if (error === "cancel" || error === "close") {
      return;
    }
    ElMessage.error(error?.response?.data?.message || "借阅失败");
  }
}

function getCoverUrl(path) {
  return toAbsoluteUrl(path);
}

function onCoverSelected(uploadFile) {
  // Element Plus: on-change(file) -> file.raw 是原始 File
  coverFile.value = uploadFile.raw || null;
  if (coverFile.value) {
    coverPreviewUrl.value = URL.createObjectURL(coverFile.value);
  } else {
    coverPreviewUrl.value = "";
  }
}

function clearCover() {
  coverFile.value = null;
  coverPreviewUrl.value = "";
}

function resetSearch() {
  keyword.value = "";
  isbnKeyword.value = "";
  categoryKeyword.value = "";
  minAvailable.value = 0;
  onlyAvailable.value = false;
  loadBooks().catch(() => {});
}

onMounted(() => {
  loadCategoryOptions().catch(() => {});
  loadRuleConfig().catch(() => {});
  loadBooks().catch(() => ElMessage.error("加载图书失败"));
});

watch(
  () => auth.currentLibraryId,
  () => {
    loadRuleConfig().catch(() => {});
    loadBooks().catch(() => {});
  }
);
</script>

<style scoped>
.cover-placeholder {
  width: 42px;
  height: 60px;
  border-radius: 4px;
  background: linear-gradient(145deg, #ffe3ef 0%, #ffd0e3 100%);
  color: #9d4a73;
  font-size: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.cover-preview-placeholder {
  width: 84px;
  height: 120px;
  border-radius: 8px;
  border: 1px dashed #f1d5e3;
  background: #fff7fb;
  color: #9d4a73;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 13px;
}

:deep(.book-dialog .el-dialog__body) {
  padding-top: 12px;
}

.book-form :deep(.el-form-item) {
  margin-bottom: 18px;
}
</style>
