import { ref } from 'vue'

const STORAGE_KEY = 'sidebar-collapsed'

// Safe localStorage read; storage can be unavailable (private mode, blocked)
const readCollapsed = () => {
  try {
    return localStorage.getItem(STORAGE_KEY) === 'true'
  } catch (err) {
    return false
  }
}

// Module-level state so every consumer shares one sidebar
const collapsed = ref(readCollapsed())
const mobileOpen = ref(false)

export function useSidebar() {
  const toggleCollapsed = () => {
    collapsed.value = !collapsed.value
    try {
      localStorage.setItem(STORAGE_KEY, String(collapsed.value))
    } catch (err) {
      // Persistence is best-effort
    }
  }

  const openMobile = () => { mobileOpen.value = true }
  const closeMobile = () => { mobileOpen.value = false }

  return { collapsed, mobileOpen, toggleCollapsed, openMobile, closeMobile }
}
