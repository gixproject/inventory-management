<template>
  <div class="app" :class="{ 'sidebar-collapsed': isCollapsed }">
    <aside class="sidebar">
      <div class="brand-block">
        <div class="brand-content">
          <h1 class="brand-title">{{ t('nav.companyName') }}</h1>
          <span class="brand-subtitle">{{ t('nav.subtitle') }}</span>
        </div>
        <div class="brand-compact">CC</div>
      </div>

      <nav class="nav-list">
        <router-link
          v-for="item in navItems"
          :key="item.path"
          :to="item.path"
          :class="{ active: item.path === '/' ? $route.path === '/' : $route.path === item.path }"
          :aria-label="t(item.labelKey)"
          :title="isCollapsed ? t(item.labelKey) : undefined"
          class="nav-item"
        >
          <span class="nav-icon" v-html="item.icon"></span>
          <span class="nav-label">{{ t(item.labelKey) }}</span>
        </router-link>
      </nav>

      <div class="sidebar-footer">
        <!-- Toggle button only visible on larger screens; matchMedia forces collapse below 1024px -->
        <button
          v-if="!isForcedCollapsed"
          class="collapse-toggle"
          @click="toggleSidebar"
          :aria-label="isCollapsed ? t('nav.expandSidebar') : t('nav.collapseSidebar')"
          :aria-expanded="!isCollapsed"
        >
          <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
            <path
              :d="isCollapsed ? 'M7 15L12 10L7 5' : 'M13 15L8 10L13 5'"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
          </svg>
        </button>
        <button
          class="theme-toggle"
          @click="toggleTheme"
          :aria-pressed="theme === 'dark'"
          :aria-label="t('nav.toggleTheme')"
          :title="isCollapsed ? t('nav.toggleTheme') : undefined"
        >
          <!-- Moon icon in light mode, sun icon in dark mode -->
          <svg v-if="theme === 'dark'" width="20" height="20" viewBox="0 0 20 20" fill="none">
            <circle cx="10" cy="10" r="3.5" stroke="currentColor" stroke-width="1.5"/>
            <path d="M10 2V4M10 16V18M2 10H4M16 10H18M4.3 4.3L5.7 5.7M14.3 14.3L15.7 15.7M4.3 15.7L5.7 14.3M14.3 5.7L15.7 4.3" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
          </svg>
          <svg v-else width="20" height="20" viewBox="0 0 20 20" fill="none">
            <path d="M16.5 12.5A7 7 0 0 1 7.5 3.5a7 7 0 1 0 9 9Z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>
          </svg>
          <span class="theme-label">{{ theme === 'dark' ? t('nav.lightMode') : t('nav.darkMode') }}</span>
        </button>
        <LanguageSwitcher :compact="isCollapsed" />
        <ProfileMenu
          :compact="isCollapsed"
          @show-profile-details="showProfileDetails = true"
          @show-tasks="showTasks = true"
        />
      </div>
    </aside>

    <div class="main-column">
      <FilterBar />
      <main class="main-content">
        <router-view />
      </main>
    </div>

    <ProfileDetailsModal
      :is-open="showProfileDetails"
      @close="showProfileDetails = false"
    />

    <TasksModal
      :is-open="showTasks"
      :tasks="tasks"
      @close="showTasks = false"
      @add-task="addTask"
      @delete-task="deleteTask"
      @toggle-task="toggleTask"
    />
  </div>
</template>

<script>
import { ref, onMounted, onUnmounted, computed } from 'vue'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import { useTheme } from './composables/useTheme'
import FilterBar from './components/FilterBar.vue'
import ProfileMenu from './components/ProfileMenu.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'

export default {
  name: 'App',
  components: {
    FilterBar,
    ProfileMenu,
    ProfileDetailsModal,
    TasksModal,
    LanguageSwitcher
  },
  setup() {
    const { currentUser } = useAuth()
    const { t } = useI18n()
    const { theme, toggleTheme } = useTheme()
    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const apiTasks = ref([])

    // Sidebar collapse state
    // isForcedCollapsed: viewport < 1024px forces icons-only mode
    // isUserCollapsed: user preference from localStorage (only applies when viewport >= 1024px)
    const isForcedCollapsed = ref(false)
    const isUserCollapsed = ref(false)

    // Computed: collapsed state applies when forced OR when user toggled it (and not forced)
    const isCollapsed = computed(() => isForcedCollapsed.value || isUserCollapsed.value)

    // Navigation items with inline SVG icons
    const navItems = [
      {
        path: '/',
        labelKey: 'nav.overview',
        icon: '<svg width="20" height="20" viewBox="0 0 20 20" fill="none"><path d="M3 10L10 3L17 10M5 8V17H8V13H12V17H15V8" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>'
      },
      {
        path: '/inventory',
        labelKey: 'nav.inventory',
        icon: '<svg width="20" height="20" viewBox="0 0 20 20" fill="none"><rect x="3" y="3" width="6" height="6" stroke="currentColor" stroke-width="1.5"/><rect x="11" y="3" width="6" height="6" stroke="currentColor" stroke-width="1.5"/><rect x="3" y="11" width="6" height="6" stroke="currentColor" stroke-width="1.5"/><rect x="11" y="11" width="6" height="6" stroke="currentColor" stroke-width="1.5"/></svg>'
      },
      {
        path: '/orders',
        labelKey: 'nav.orders',
        icon: '<svg width="20" height="20" viewBox="0 0 20 20" fill="none"><path d="M6 2L4 4H16L14 2H6Z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/><rect x="3" y="4" width="14" height="14" rx="1" stroke="currentColor" stroke-width="1.5"/><path d="M7 9L9 11L13 7" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>'
      },
      {
        path: '/spending',
        labelKey: 'nav.finance',
        icon: '<svg width="20" height="20" viewBox="0 0 20 20" fill="none"><path d="M3 10L6 7L9 10L13 6L17 10" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M17 7V10H14" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/><rect x="2" y="13" width="16" height="5" stroke="currentColor" stroke-width="1.5"/></svg>'
      },
      {
        path: '/demand',
        labelKey: 'nav.demandForecast',
        icon: '<svg width="20" height="20" viewBox="0 0 20 20" fill="none"><path d="M3 15L7 11L10 14L17 7" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/><circle cx="3" cy="15" r="1.5" fill="currentColor"/><circle cx="7" cy="11" r="1.5" fill="currentColor"/><circle cx="10" cy="14" r="1.5" fill="currentColor"/><circle cx="17" cy="7" r="1.5" fill="currentColor"/></svg>'
      },
      {
        path: '/restocking',
        labelKey: 'nav.restocking',
        icon: '<svg width="20" height="20" viewBox="0 0 20 20" fill="none"><path d="M17 10C17 6.13401 13.866 3 10 3C6.13401 3 3 6.13401 3 10C3 13.866 6.13401 17 10 17" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/><path d="M13 14L17 10L13 6" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M10 7V10L12 12" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>'
      },
      {
        path: '/reports',
        labelKey: 'nav.reports',
        icon: '<svg width="20" height="20" viewBox="0 0 20 20" fill="none"><rect x="3" y="3" width="14" height="14" rx="1.5" stroke="currentColor" stroke-width="1.5"/><path d="M7 7H13M7 10H13M7 13H10" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>'
      }
    ]

    // Load saved collapse preference from localStorage (safely)
    const loadCollapsePreference = () => {
      try {
        const saved = localStorage.getItem('sidebarCollapsed')
        if (saved === 'true') {
          isUserCollapsed.value = true
        } else {
          isUserCollapsed.value = false
        }
      } catch (err) {
        // localStorage may not be available; default to expanded
        isUserCollapsed.value = false
      }
    }

    // Save collapse preference to localStorage
    const saveCollapsePreference = () => {
      try {
        localStorage.setItem('sidebarCollapsed', isUserCollapsed.value.toString())
      } catch (err) {
        // Ignore storage errors
      }
    }

    // Toggle sidebar (user action, only effective when not forced)
    const toggleSidebar = () => {
      isUserCollapsed.value = !isUserCollapsed.value
      saveCollapsePreference()
    }

    // matchMedia listener: force collapse below 1024px
    let mediaQuery = null
    const handleMediaChange = (e) => {
      isForcedCollapsed.value = e.matches
    }

    // Merge mock tasks from currentUser with API tasks
    const tasks = computed(() => {
      return [...currentUser.value.tasks, ...apiTasks.value]
    })

    const loadTasks = async () => {
      try {
        apiTasks.value = await api.getTasks()
      } catch (err) {
        console.error('Failed to load tasks:', err)
      }
    }

    const addTask = async (taskData) => {
      try {
        const newTask = await api.createTask(taskData)
        // Add new task to the beginning of the array
        apiTasks.value.unshift(newTask)
      } catch (err) {
        console.error('Failed to add task:', err)
      }
    }

    const deleteTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const isMockTask = currentUser.value.tasks.some(t => t.id === taskId)

        if (isMockTask) {
          // Remove from mock tasks
          const index = currentUser.value.tasks.findIndex(t => t.id === taskId)
          if (index !== -1) {
            currentUser.value.tasks.splice(index, 1)
          }
        } else {
          // Remove from API tasks
          await api.deleteTask(taskId)
          apiTasks.value = apiTasks.value.filter(t => t.id !== taskId)
        }
      } catch (err) {
        console.error('Failed to delete task:', err)
      }
    }

    const toggleTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const mockTask = currentUser.value.tasks.find(t => t.id === taskId)

        if (mockTask) {
          // Toggle mock task status
          mockTask.status = mockTask.status === 'pending' ? 'completed' : 'pending'
        } else {
          // Toggle API task
          const updatedTask = await api.toggleTask(taskId)
          const index = apiTasks.value.findIndex(t => t.id === taskId)
          if (index !== -1) {
            apiTasks.value[index] = updatedTask
          }
        }
      } catch (err) {
        console.error('Failed to toggle task:', err)
      }
    }

    onMounted(() => {
      loadTasks()
      loadCollapsePreference()

      // Set up matchMedia listener for viewport width
      mediaQuery = window.matchMedia('(max-width: 1023px)')
      isForcedCollapsed.value = mediaQuery.matches
      mediaQuery.addEventListener('change', handleMediaChange)
    })

    onUnmounted(() => {
      // Clean up matchMedia listener
      if (mediaQuery) {
        mediaQuery.removeEventListener('change', handleMediaChange)
      }
    })

    return {
      t,
      showProfileDetails,
      showTasks,
      tasks,
      addTask,
      deleteTask,
      toggleTask,
      navItems,
      isCollapsed,
      isForcedCollapsed,
      toggleSidebar,
      theme,
      toggleTheme
    }
  }
}
</script>

<style>
:root {
  --sidebar-width: 240px;
  --sidebar-collapsed-width: 64px;
  --space-1: 0.25rem;
  --space-2: 0.5rem;
  --space-3: 0.75rem;
  --space-4: 1rem;
  --space-6: 1.5rem;
  --space-8: 2rem;
  --radius-sm: 6px;
  --radius-md: 10px;
  --color-text: #0f172a;
  --color-muted: #64748b;
  --color-border: #e2e8f0;
  --color-bg: #f8fafc;
  --color-surface: #ffffff;
  --color-accent: #2563eb;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.06);
  --z-sidebar: 100;
  --z-filterbar: 90;
  --z-dropdown: 1000;
  --z-modal: 2000;
  --color-text-secondary: #475569;
  --color-border-strong: #cbd5e1;
  --color-surface-alt: #f1f5f9;
  --color-accent-soft: #eff6ff;
  /* Accent shades. Light values are the original blues so light mode is unchanged;
     dark mode swaps them for orange. */
  --color-accent-bright: #3b82f6;   /* chart bars, primary button fills */
  --color-accent-strong: #1e40af;   /* accent text on a soft accent background */
  --color-accent-soft-strong: #dbeafe;
  --color-on-accent: #ffffff;       /* text/icons on accent fills */
  /* Pale status tints used behind highlight boxes */
  --tint-blue: #eff6ff;
  --tint-red: #fef2f2;
  --tint-green: #f0fdf4;
  --tint-yellow: #fffbeb;
  --tint-purple: #f5f3ff;
  color-scheme: light;
}

/* Dark theme: navy surfaces with an orange accent. Only token overrides;
   components consume the tokens */
[data-theme="dark"] {
  --color-text: #e6edf7;
  --color-muted: #9fb0cc;
  --color-text-secondary: #c3cfe2;
  --color-border: #24365a;
  --color-border-strong: #33497a;
  --color-bg: #0b1426;
  --color-surface: #13203a;
  --color-surface-alt: #1a2a4a;
  --color-accent-soft: rgba(249, 115, 22, 0.14);
  --color-accent-bright: #f97316;
  --color-accent-strong: #fdba74;
  --color-accent-soft-strong: rgba(249, 115, 22, 0.24);
  /* Navy on orange: white on #f97316 fails contrast */
  --color-on-accent: #0b1426;
  --tint-blue: rgba(59, 130, 246, 0.14);
  --tint-red: rgba(239, 68, 68, 0.14);
  --tint-green: rgba(34, 197, 94, 0.14);
  --tint-yellow: rgba(245, 158, 11, 0.14);
  --tint-purple: rgba(139, 92, 246, 0.14);
  --color-accent: #f97316;
  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.4);
  color-scheme: dark;
}

/* Sidebar theme toggle; mirrors .collapse-toggle look */
.theme-toggle {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  width: 100%;
  padding: var(--space-2);
  background: var(--color-bg);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  color: var(--color-muted);
  cursor: pointer;
  font-family: inherit;
  font-size: 0.875rem;
  transition: all 0.15s ease;
}

.theme-toggle:hover {
  background: var(--color-surface);
  border-color: var(--color-muted);
  color: var(--color-text);
}

.app.sidebar-collapsed .theme-toggle {
  justify-content: center;
}

.app.sidebar-collapsed .theme-label {
  display: none;
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
  background: var(--color-bg);
  color: var(--color-text);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

.app {
  display: grid;
  grid-template-columns: var(--sidebar-width) 1fr;
  min-height: 100vh;
  transition: grid-template-columns 0.2s ease;
}

@media (prefers-reduced-motion: reduce) {
  .app {
    transition: none;
  }
}

.app.sidebar-collapsed {
  grid-template-columns: var(--sidebar-collapsed-width) 1fr;
}

/* Sidebar */
.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
  display: flex;
  flex-direction: column;
  z-index: var(--z-sidebar);
}

/* Brand block */
.brand-block {
  padding: var(--space-6);
  border-bottom: 1px solid var(--color-border);
  flex-shrink: 0;
}

.brand-content {
  display: block;
}

.sidebar-collapsed .brand-content {
  display: none;
}

.brand-title {
  font-size: 1.125rem;
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
  margin-bottom: var(--space-1);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.brand-subtitle {
  font-size: 0.75rem;
  color: var(--color-muted);
  font-weight: 400;
  display: block;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.brand-compact {
  display: none;
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--color-text);
  text-align: center;
}

.sidebar-collapsed .brand-compact {
  display: block;
}

/* Nav list - only this element has scroll, not the entire sidebar */
.nav-list {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  padding: var(--space-4);
  overflow-y: auto;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-3) var(--space-4);
  color: var(--color-muted);
  text-decoration: none;
  font-weight: 500;
  font-size: 0.875rem;
  border-radius: var(--radius-sm);
  transition: all 0.15s ease;
  white-space: nowrap;
}

.nav-item:hover {
  color: var(--color-text);
  background: var(--color-bg);
}

.nav-item.active {
  color: var(--color-accent);
  background: var(--color-accent-soft);
}

.nav-icon {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
}

.nav-label {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sidebar-collapsed .nav-label {
  /* Labels hidden visually but accessible */
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border-width: 0;
}

.sidebar-collapsed .nav-item {
  justify-content: center;
  padding: var(--space-3);
}

/* Sidebar footer */
.sidebar-footer {
  padding: var(--space-4);
  border-top: 1px solid var(--color-border);
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  flex-shrink: 0;
}

.collapse-toggle {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  padding: var(--space-2);
  background: var(--color-bg);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  color: var(--color-muted);
  cursor: pointer;
  transition: all 0.15s ease;
  font-family: inherit;
}

.collapse-toggle:hover {
  background: var(--color-surface);
  border-color: var(--color-muted);
  color: var(--color-text);
}

.collapse-toggle:focus-visible {
  outline: 2px solid var(--color-accent);
  outline-offset: 2px;
}

/* Main column */
.main-column {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.main-content {
  flex: 1;
  max-width: 1600px;
  width: 100%;
  margin: 0 auto;
  padding: var(--space-6) var(--space-8);
}

/* Global focus styles */
*:focus-visible {
  outline: 2px solid var(--color-accent);
  outline-offset: 2px;
}

/* Page headers */
.page-header {
  margin-bottom: var(--space-6);
}

.page-header h2 {
  font-size: 1.875rem;
  font-weight: 700;
  color: var(--color-text);
  margin-bottom: var(--space-2);
  letter-spacing: -0.025em;
}

.page-header p {
  color: var(--color-muted);
  font-size: 0.938rem;
}

/* Stats grid */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: var(--space-6);
  margin-bottom: var(--space-6);
}

.stat-card {
  background: var(--color-surface);
  padding: var(--space-6);
  border-radius: var(--radius-md);
  border: 1px solid var(--color-border);
  box-shadow: var(--shadow-sm);
  transition: all 0.2s ease;
}

.stat-card:hover {
  border-color: var(--color-border-strong);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06);
}

.stat-label {
  color: var(--color-muted);
  font-size: 0.875rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: var(--space-3);
}

.stat-value {
  font-size: 2.25rem;
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
  font-variant-numeric: tabular-nums;
}

.stat-card.warning .stat-value {
  color: #ea580c;
}

.stat-card.success .stat-value {
  color: #059669;
}

.stat-card.danger .stat-value {
  color: #dc2626;
}

.stat-card.info .stat-value {
  color: var(--color-accent);
}

/* Cards */
.card {
  background: var(--color-surface);
  border-radius: var(--radius-md);
  padding: var(--space-6);
  border: 1px solid var(--color-border);
  box-shadow: var(--shadow-sm);
  margin-bottom: var(--space-6);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--space-4);
  padding-bottom: var(--space-4);
  border-bottom: 1px solid var(--color-border);
}

.card-title {
  font-size: 1.125rem;
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
}

/* Tables */
.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  background: var(--color-bg);
  border-top: 1px solid var(--color-border);
  border-bottom: 1px solid var(--color-border);
}

th {
  text-align: left;
  padding: var(--space-2) var(--space-3);
  font-weight: 600;
  color: var(--color-text-secondary);
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

td {
  padding: var(--space-2) var(--space-3);
  border-top: 1px solid var(--color-surface-alt);
  color: var(--color-text-secondary);
  font-size: 0.875rem;
}

/* Tabular nums for money columns */
td[align="right"],
th[align="right"] {
  font-variant-numeric: tabular-nums;
}

tbody tr {
  transition: background-color 0.15s ease;
}

tbody tr:hover {
  background: var(--color-bg);
}

/* Badges */
.badge {
  display: inline-block;
  padding: var(--space-1) var(--space-3);
  border-radius: var(--radius-sm);
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

.badge.success {
  background: #d1fae5;
  color: #065f46;
}

.badge.warning {
  background: #fed7aa;
  color: #92400e;
}

.badge.danger {
  background: #fecaca;
  color: #991b1b;
}

.badge.info {
  background: #dbeafe;
  color: #1e40af;
}

.badge.increasing {
  background: #d1fae5;
  color: #065f46;
}

.badge.decreasing {
  background: #fecaca;
  color: #991b1b;
}

.badge.stable {
  background: #e0e7ff;
  color: #3730a3;
}

.badge.high {
  background: #fecaca;
  color: #991b1b;
}

.badge.medium {
  background: #fed7aa;
  color: #92400e;
}

.badge.low {
  background: #dbeafe;
  color: #1e40af;
}

/* Loading and error states */
.loading {
  text-align: center;
  padding: var(--space-8);
  color: var(--color-muted);
  font-size: 0.938rem;
}

.error {
  background: var(--tint-red);
  border: 1px solid #fecaca;
  color: #991b1b;
  padding: var(--space-4);
  border-radius: var(--radius-sm);
  margin: var(--space-4) 0;
  font-size: 0.938rem;
}
</style>
