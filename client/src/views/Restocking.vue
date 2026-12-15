<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div class="card budget-card">
      <label class="budget-label" for="budget-slider">
        {{ t('restocking.budget') }}: <strong>{{ formatUsd(budget) }}</strong>
      </label>
      <input
        id="budget-slider"
        v-model.number="budget"
        type="range"
        min="0"
        max="100000"
        step="1000"
        class="budget-slider"
      />
      <div class="budget-scale"><span>$0</span><span>$100,000</span></div>
    </div>

    <div v-if="loading && !result" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else-if="result">
      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ formatUsd(result.budget) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.totalCost') }}</div>
          <div class="stat-value">{{ formatUsd(result.total_cost) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ formatUsd(result.remaining_budget) }}</div>
        </div>
      </div>

      <div v-if="confirmation" class="card confirmation">
        <strong>{{ t('restocking.confirmTitle') }}</strong>
        <span>{{ t('restocking.orderId') }}: {{ confirmation.id }}</span>
        <span>{{ t('restocking.expectedDelivery') }}: {{ formatDate(confirmation.expected_delivery) }}</span>
        <router-link to="/orders">{{ t('restocking.viewOrders') }}</router-link>
      </div>
      <div v-if="submitError" class="error">{{ submitError }}</div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommended') }} ({{ result.lines.length }})</h3>
          <button class="place-btn" :disabled="!canSubmit" @click="submitOrder">
            {{ submitting ? t('restocking.submitting') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="result.lines.length === 0" class="loading">{{ t('restocking.empty') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.sku') }}</th>
                <th>{{ t('restocking.name') }}</th>
                <th>{{ t('restocking.category') }}</th>
                <th>{{ t('restocking.trend') }}</th>
                <th>{{ t('restocking.gap') }}</th>
                <th>{{ t('restocking.quantity') }}</th>
                <th>{{ t('restocking.unitCost') }}</th>
                <th>{{ t('restocking.lineTotal') }}</th>
                <th>{{ t('restocking.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="line in result.lines" :key="line.item_sku">
                <td><strong>{{ line.item_sku }}</strong></td>
                <td>{{ line.item_name }}</td>
                <td>{{ line.category }}</td>
                <td>{{ line.trend }}</td>
                <td>{{ line.demand_gap }}</td>
                <td>
                  {{ line.quantity }}
                  <span v-if="isPartial(line)" class="badge warning">{{ t('restocking.partial') }}</span>
                </td>
                <td>{{ formatUsd(line.unit_cost) }}</td>
                <td>{{ formatUsd(line.line_total) }}</td>
                <td>{{ line.lead_time_days }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentLocale } = useI18n()

    const budget = ref(25000)
    const result = ref(null)
    const loading = ref(true)
    const error = ref(null)
    const submitting = ref(false)
    const submitError = ref(null)
    const confirmation = ref(null)

    let debounceTimer = null
    // Monotonic counter so a slow earlier response can't overwrite a newer one
    let requestSeq = 0

    const loadRecommendations = async () => {
      const seq = ++requestSeq
      try {
        loading.value = true
        error.value = null
        const data = await api.getRestockRecommendations(budget.value)
        if (seq === requestSeq) result.value = data
      } catch (err) {
        if (seq === requestSeq) {
          error.value = t('restocking.loadFailed')
          console.error('Load error:', err)
        }
      } finally {
        if (seq === requestSeq) loading.value = false
      }
    }

    // Debounce while the slider is dragged
    watch(budget, () => {
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(loadRecommendations, 250)
    })

    const canSubmit = computed(() =>
      !submitting.value && !loading.value && !!result.value && result.value.lines.length > 0
    )

    const submitOrder = async () => {
      if (!canSubmit.value) return
      submitting.value = true
      submitError.value = null
      confirmation.value = null
      try {
        // Server recomputes lines from the budget; we only send the budget
        confirmation.value = await api.placeRestockOrder(result.value.budget)
      } catch (err) {
        const detail = err.response && err.response.data && err.response.data.detail
        submitError.value = typeof detail === 'string' ? detail : t('restocking.placeFailed')
        console.error('Order error:', err)
      } finally {
        submitting.value = false
      }
    }

    // A line is partial when we can't cover the whole demand gap
    const isPartial = (line) => line.quantity < line.demand_gap

    const formatUsd = (v) =>
      Number(v).toLocaleString('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 })

    const formatDate = (s) => {
      const d = new Date(s)
      if (isNaN(d.getTime())) return '-'
      return d.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
        year: 'numeric', month: 'short', day: 'numeric'
      })
    }

    onMounted(loadRecommendations)
    onBeforeUnmount(() => clearTimeout(debounceTimer))

    return {
      t, budget, result, loading, error, submitting, submitError, confirmation,
      canSubmit, submitOrder, isPartial, formatUsd, formatDate
    }
  }
}
</script>

<style scoped>
.budget-card {
  padding: var(--space-5) var(--space-6);
  margin-bottom: var(--space-6);
}

.budget-label {
  display: block;
  margin-bottom: var(--space-3);
  color: var(--color-text);
}

.budget-slider {
  width: 100%;
}

.budget-scale {
  display: flex;
  justify-content: space-between;
  font-size: var(--text-sm);
  color: var(--color-text-muted);
}

.place-btn {
  background: var(--color-text);
  color: white;
  border: none;
  border-radius: var(--radius-sm);
  padding: var(--space-2) var(--space-4);
  font-weight: 500;
  cursor: pointer;
}

.place-btn:disabled {
  background: var(--color-border);
  cursor: not-allowed;
}

.confirmation {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-6);
  align-items: center;
  padding: var(--space-4) var(--space-6);
  margin-bottom: var(--space-6);
  border-color: #22c55e;
  color: var(--color-text);
}

.confirmation a {
  color: var(--color-primary);
  font-weight: 500;
}
</style>
