<template>
  <svg
    class="nav-icon"
    viewBox="0 0 24 24"
    width="20"
    height="20"
    fill="none"
    stroke="currentColor"
    stroke-width="1.75"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    focusable="false"
  >
    <template v-if="name === 'overview'">
      <rect x="3" y="3" width="7" height="9" rx="1" />
      <rect x="14" y="3" width="7" height="5" rx="1" />
      <rect x="14" y="12" width="7" height="9" rx="1" />
      <rect x="3" y="16" width="7" height="5" rx="1" />
    </template>
    <template v-else-if="name === 'inventory'">
      <path d="M21 8l-9-5-9 5 9 5 9-5z" />
      <path d="M3 8v8l9 5 9-5V8" />
      <path d="M12 13v8" />
    </template>
    <template v-else-if="name === 'orders'">
      <path d="M9 4h6a1 1 0 011 1v1H8V5a1 1 0 011-1z" />
      <path d="M8 6H6a1 1 0 00-1 1v13a1 1 0 001 1h12a1 1 0 001-1V7a1 1 0 00-1-1h-2" />
      <path d="M9 12h6M9 16h4" />
    </template>
    <template v-else-if="name === 'finance'">
      <path d="M3 3v18h18" />
      <path d="M7 15l4-4 3 3 5-6" />
    </template>
    <template v-else-if="name === 'demand'">
      <path d="M3 17l6-6 4 4 8-8" />
      <path d="M15 7h6v6" />
    </template>
    <template v-else-if="name === 'restocking'">
      <path d="M21 12a9 9 0 01-15.5 6.2L3 16" />
      <path d="M3 12A9 9 0 0118.5 5.8L21 8" />
      <path d="M21 3v5h-5M3 21v-5h5" />
    </template>
    <template v-else-if="name === 'reports'">
      <path d="M14 3H7a1 1 0 00-1 1v16a1 1 0 001 1h10a1 1 0 001-1V7l-4-4z" />
      <path d="M14 3v4h4" />
      <path d="M9 13h6M9 17h6" />
    </template>
    <template v-else-if="name === 'menu'">
      <path d="M4 6h16M4 12h16M4 18h16" />
    </template>
    <template v-else-if="name === 'close'">
      <path d="M6 6l12 12M18 6L6 18" />
    </template>
    <template v-else-if="name === 'chevron-left'">
      <path d="M15 6l-6 6 6 6" />
    </template>
    <template v-else-if="name === 'chevron-right'">
      <path d="M9 6l6 6-6 6" />
    </template>
  </svg>
</template>

<script>
export default {
  name: 'NavIcon',
  props: {
    name: { type: String, required: true }
  },
  setup() {
    return {}
  }
}
</script>

<style scoped>
.nav-icon {
  flex-shrink: 0;
}
</style>
