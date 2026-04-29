<template>
  <AppLayout>
    <div class="page-card">
      <div class="dashboard-header">
        <h2 style="margin: 0">系统门户</h2>
        <span v-if="auth.isAdmin" class="scope-tip">
          统计范围：{{ auth.currentLibrary?.name || "全部馆区" }}
        </span>
      </div>
      <el-alert
        :title="auth.isAdmin ? '当前是管理员端' : '当前是学生端'"
        type="success"
        :closable="false"
        style="margin-bottom: 14px"
      />
      <el-row v-if="auth.isAdmin" :gutter="14" style="margin-bottom: 14px">
        <el-col :span="6"><el-card class="stat-card">图书总数：{{ stats.total_books }}</el-card></el-col>
        <el-col :span="6"><el-card class="stat-card">学生总数：{{ stats.total_users }}</el-card></el-col>
        <el-col :span="6"><el-card class="stat-card">在借数量：{{ stats.active_borrowings }}</el-card></el-col>
        <el-col :span="6"><el-card class="stat-card">逾期数量：{{ stats.overdue_count }}</el-card></el-col>
      </el-row>
      <el-row v-if="auth.isAdmin" :gutter="14" style="margin-bottom: 14px">
        <el-col :span="12">
          <el-card class="summary-card">
            <template #header>待处理提醒</template>
            <div class="queue-row">
              <span>预约队列（待处理）：{{ stats.waiting_reservations }}</span>
              <el-button link type="primary" @click="$router.push('/reservations')">查看详情</el-button>
            </div>
          </el-card>
        </el-col>
        <el-col :span="12">
          <el-card class="summary-card">
            <template #header>借阅榜 TOP5</template>
            <div v-if="!stats.top_books?.length" style="color: #999">暂无数据</div>
            <div v-for="(item, idx) in stats.top_books || []" :key="item.book_id" class="rank-item">
              <span>{{ idx + 1 }}. {{ item.title }}</span>
              <span>({{ item.borrow_count }} 次)</span>
            </div>
          </el-card>
        </el-col>
      </el-row>
      <el-row :gutter="14">
        <el-col :span="8"><el-card class="portal-card" @click="$router.push('/libraries')">图书馆管理/查询</el-card></el-col>
        <el-col :span="8"><el-card class="portal-card" @click="$router.push('/categories')">图书类型管理/查询</el-card></el-col>
        <el-col :span="8"><el-card class="portal-card" @click="$router.push('/books')">图书管理/查询</el-card></el-col>
      </el-row>
      <el-row :gutter="14" style="margin-top: 14px">
        <el-col :span="8"><el-card class="portal-card" @click="$router.push('/borrowings')">图书借阅</el-card></el-col>
        <el-col :span="8"><el-card class="portal-card" @click="$router.push('/announcements')">发布/查询公告</el-card></el-col>
        <el-col :span="8"><el-card class="portal-card">登录注册（学生可在登录页注册）</el-card></el-col>
      </el-row>
    </div>
  </AppLayout>
</template>

<script setup>
import { onMounted, reactive, watch } from "vue";
import AppLayout from "../components/AppLayout.vue";
import client from "../api/client";
import { useAuthStore } from "../stores/auth";

const auth = useAuthStore();
const stats = reactive({
  total_books: 0,
  total_users: 0,
  active_borrowings: 0,
  overdue_count: 0,
  waiting_reservations: 0,
  top_books: [],
});

async function loadStats() {
  if (!auth.isAdmin) return;
  try {
    const { data } = await client.get("/dashboard/stats", {
      params: { library_id: auth.currentLibraryId || undefined },
    });
    Object.assign(stats, data || {});
  } catch {
    // ignore dashboard stats failure
  }
}

onMounted(() => {
  loadStats().catch(() => {});
});

watch(
  () => auth.currentLibraryId,
  () => {
    loadStats().catch(() => {});
  }
);
</script>

<style scoped>
.dashboard-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.scope-tip {
  font-size: 12px;
  color: #777;
}

.stat-card {
  font-weight: 600;
}

.summary-card {
  min-height: 140px;
}

.queue-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.rank-item {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  line-height: 1.8;
}

.portal-card {
  cursor: pointer;
  text-align: center;
  font-size: 17px;
  font-weight: 600;
}
.portal-card:hover {
  background: #f5f9ff;
}
</style>
