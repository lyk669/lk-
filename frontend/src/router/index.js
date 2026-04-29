import { createRouter, createWebHistory } from "vue-router";
import { useAuthStore } from "../stores/auth";
import LoginView from "../views/LoginView.vue";
import RegisterView from "../views/RegisterView.vue";
import DashboardView from "../views/DashboardView.vue";
import BooksView from "../views/BooksView.vue";
import BorrowingsView from "../views/BorrowingsView.vue";
import CategoriesView from "../views/CategoriesView.vue";
import LibrariesView from "../views/LibrariesView.vue";
import AnnouncementsView from "../views/AnnouncementsView.vue";
import UsersView from "../views/UsersView.vue";
import SettingsView from "../views/SettingsView.vue";
import ProfileView from "../views/ProfileView.vue";
import ReservationsView from "../views/ReservationsView.vue";
import { recordRoute } from "../utils/navigationHistory";

const routes = [
  { path: "/login", component: LoginView },
  { path: "/register", component: RegisterView },
  { path: "/", redirect: "/dashboard" },
  { path: "/dashboard", component: DashboardView, meta: { requiresAuth: true } },
  { path: "/books", component: BooksView, meta: { requiresAuth: true } },
  { path: "/borrowings", component: BorrowingsView, meta: { requiresAuth: true } },
  { path: "/categories", component: CategoriesView, meta: { requiresAuth: true } },
  { path: "/libraries", component: LibrariesView, meta: { requiresAuth: true } },
  { path: "/announcements", component: AnnouncementsView, meta: { requiresAuth: true } },
  { path: "/users", component: UsersView, meta: { requiresAuth: true } },
  { path: "/reservations", component: ReservationsView, meta: { requiresAuth: true } },
  { path: "/settings", component: SettingsView, meta: { requiresAuth: true } },
  { path: "/profile", component: ProfileView, meta: { requiresAuth: true } },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

router.beforeEach((to) => {
  const auth = useAuthStore();
  if (to.meta.requiresAuth && !auth.isLoggedIn) {
    return "/login";
  }
  if (to.path === "/login" && auth.isLoggedIn) {
    return "/dashboard";
  }
  if (to.path === "/register" && auth.isLoggedIn) {
    return "/dashboard";
  }
});

router.afterEach((to) => {
  recordRoute(to.fullPath);
});

export default router;
