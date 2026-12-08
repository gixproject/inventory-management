import { ref } from 'vue'

const STORAGE_KEY = 'theme'

// Resolve initial theme: saved choice wins, otherwise follow the OS preference.
export function getInitialTheme() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    if (saved === 'dark' || saved === 'light') return saved
  } catch (e) {
    // localStorage unavailable (private mode etc.); fall through to OS preference
  }
  return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

export function applyTheme(value) {
  document.documentElement.setAttribute('data-theme', value)
}

// Module-level ref so every caller shares one theme state
const theme = ref(getInitialTheme())

export function useTheme() {
  const toggleTheme = () => {
    theme.value = theme.value === 'dark' ? 'light' : 'dark'
    applyTheme(theme.value)
    try {
      localStorage.setItem(STORAGE_KEY, theme.value)
    } catch (e) {
      // Persisting is best-effort only
    }
  }
  return { theme, toggleTheme }
}
