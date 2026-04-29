<template>
  <AppLayout>
    <div class="page-card">
      <h3 style="margin-top: 0">个人信息</h3>
      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-width="100px"
        style="max-width: 520px"
        v-loading="loading"
      >
        <el-form-item label="学号/账号">
          <el-input v-model="form.username" disabled />
        </el-form-item>
        <el-form-item label="姓名" prop="full_name">
          <el-input v-model="form.full_name" />
        </el-form-item>
        <el-form-item label="联系方式" prop="phone">
          <el-input v-model="form.phone" placeholder="请输入手机号或其他联系方式" />
        </el-form-item>
        <el-form-item label="信誉分">
          <el-tag type="warning">{{ auth.user?.credit_score ?? 0 }}</el-tag>
        </el-form-item>
      </el-form>
      <div style="display: flex; gap: 10px">
        <el-button type="primary" :loading="savingProfile" @click="saveProfile">保存资料</el-button>
        <el-button :disabled="saving || loading" @click="loadProfile">重置</el-button>
      </div>

      <el-divider />
      <h3 style="margin-top: 0">修改密码</h3>
      <el-form :model="passwordForm" :rules="passwordRules" ref="passwordFormRef" label-width="100px" style="max-width: 520px">
        <el-form-item label="新密码" prop="password">
          <el-input v-model="passwordForm.password" type="password" show-password placeholder="请输入新密码（至少6位）" />
        </el-form-item>
        <el-form-item label="确认密码" prop="confirmPassword">
          <el-input v-model="passwordForm.confirmPassword" type="password" show-password placeholder="请再次输入新密码" />
        </el-form-item>
      </el-form>
      <el-button type="primary" :loading="savingPassword" @click="savePassword">修改密码</el-button>
    </div>
  </AppLayout>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from "vue";
import { ElMessage } from "element-plus";
import AppLayout from "../components/AppLayout.vue";
import client from "../api/client";
import { useAuthStore } from "../stores/auth";

const auth = useAuthStore();
const formRef = ref();
const passwordFormRef = ref();
const loading = ref(false);
const savingProfile = ref(false);
const savingPassword = ref(false);
const saving = computed(() => savingProfile.value || savingPassword.value);
const form = reactive({
  username: "",
  full_name: "",
  phone: "",
});
const passwordForm = reactive({
  password: "",
  confirmPassword: "",
});
const rules = {
  full_name: [{ required: true, message: "姓名不能为空", trigger: "blur" }],
  phone: [{ max: 30, message: "联系方式不超过30字符", trigger: "blur" }],
};
const passwordRules = {
  password: [
    {
      validator: (_, value, callback) => {
        if (!value) return callback();
        if (String(value).length < 6) {
          return callback(new Error("新密码至少6位"));
        }
        return callback();
      },
      trigger: "blur",
    },
  ],
  confirmPassword: [
    {
      validator: (_, value, callback) => {
        if (!value) return callback(new Error("请确认新密码"));
        if (value !== passwordForm.password) return callback(new Error("两次输入密码不一致"));
        return callback();
      },
      trigger: "blur",
    },
  ],
};

async function loadProfile() {
  loading.value = true;
  try {
    await auth.refreshProfile();
    form.username = auth.user?.username || "";
    form.full_name = auth.user?.full_name || "";
    form.phone = auth.user?.phone || "";
    passwordForm.password = "";
    passwordForm.confirmPassword = "";
  } finally {
    loading.value = false;
  }
}

async function saveProfile() {
  const valid = await formRef.value?.validate().catch(() => false);
  if (!valid) return;
  savingProfile.value = true;
  try {
    await client.put("/auth/profile", {
      full_name: form.full_name.trim(),
      phone: (form.phone || "").trim(),
    });
    await auth.refreshProfile();
    ElMessage.success("个人资料已更新");
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "保存失败");
  } finally {
    savingProfile.value = false;
  }
}

async function savePassword() {
  const valid = await passwordFormRef.value?.validate().catch(() => false);
  if (!valid) return;
  savingPassword.value = true;
  try {
    await client.put("/auth/profile", {
      password: passwordForm.password,
    });
    passwordForm.password = "";
    passwordForm.confirmPassword = "";
    ElMessage.success("密码修改成功");
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || "密码修改失败");
  } finally {
    savingPassword.value = false;
  }
}

onMounted(() => loadProfile());
</script>
