<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="isOpen && backlogItem" class="modal-overlay" @click="close">
        <div class="modal-container" @click.stop>
          <div class="modal-header">
            <h3 class="modal-title">
              {{ mode === 'create' ? 'Create Purchase Order' : 'Purchase Order' }}
            </h3>
            <button class="close-button" @click="close" aria-label="Close">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <path d="M15 5L5 15M5 5L15 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
            </button>
          </div>

          <div class="modal-body">
            <div class="item-header">
              <h4 class="item-name">{{ translateProductName(backlogItem.item_name) }}</h4>
              <div class="item-sku">SKU: {{ backlogItem.item_sku }}</div>
              <div class="item-shortage">Shortage: {{ shortage }} units</div>
            </div>

            <!-- Create mode -->
            <form v-if="mode === 'create'" id="po-form" class="po-form" @submit.prevent="submit">
              <div class="form-field">
                <label class="info-label" for="po-supplier">Supplier Name</label>
                <input id="po-supplier" v-model.trim="form.supplier_name" type="text" class="form-input" required />
              </div>

              <div class="form-row">
                <div class="form-field">
                  <label class="info-label" for="po-quantity">Quantity</label>
                  <input id="po-quantity" v-model.number="form.quantity" type="number" min="1" step="1" class="form-input" required />
                </div>
                <div class="form-field">
                  <label class="info-label" for="po-cost">Unit Cost</label>
                  <input id="po-cost" v-model.number="form.unit_cost" type="number" min="0" step="0.01" class="form-input" required />
                </div>
              </div>

              <div class="form-field">
                <label class="info-label" for="po-date">Expected Delivery Date</label>
                <input id="po-date" v-model="form.expected_delivery_date" type="date" class="form-input" required />
              </div>

              <div class="form-field">
                <label class="info-label" for="po-notes">Notes (optional)</label>
                <textarea id="po-notes" v-model="form.notes" rows="3" class="form-input"></textarea>
              </div>

              <div v-if="submitError" class="error-text" role="alert">{{ submitError }}</div>
            </form>

            <!-- View mode -->
            <template v-else>
              <div v-if="loading" class="state-text">Loading purchase order...</div>
              <div v-else-if="loadError" class="error-text" role="alert">{{ loadError }}</div>
              <div v-else-if="purchaseOrder" class="info-grid">
                <div v-for="field in viewFields" :key="field.label" class="info-item">
                  <div class="info-label">{{ field.label }}</div>
                  <div class="info-value" :class="{ mono: field.mono }">{{ field.value }}</div>
                </div>
              </div>
            </template>
          </div>

          <div class="modal-footer">
            <button class="btn-secondary" type="button" @click="close">
              {{ mode === 'create' ? 'Cancel' : 'Close' }}
            </button>
            <button
              v-if="mode === 'create'"
              class="btn-primary"
              type="submit"
              form="po-form"
              :disabled="submitting"
            >
              {{ submitting ? 'Creating...' : 'Create Purchase Order' }}
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script>
import { ref, reactive, computed, watch } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'

export default {
  name: 'PurchaseOrderModal',
  props: {
    isOpen: { type: Boolean, default: false },
    backlogItem: { type: Object, default: null },
    mode: { type: String, default: 'create' }
  },
  emits: ['close', 'po-created'],
  setup(props, { emit }) {
    const { translateProductName } = useI18n()

    const form = reactive({
      supplier_name: '',
      quantity: 1,
      unit_cost: 0,
      expected_delivery_date: '',
      notes: ''
    })
    const submitting = ref(false)
    const submitError = ref(null)
    const loading = ref(false)
    const loadError = ref(null)
    const purchaseOrder = ref(null)

    const shortage = computed(() => {
      if (!props.backlogItem) return 0
      return Math.abs(props.backlogItem.quantity_needed - props.backlogItem.quantity_available)
    })

    const resetForm = () => {
      form.supplier_name = ''
      form.quantity = shortage.value || 1
      form.unit_cost = 0
      form.expected_delivery_date = ''
      form.notes = ''
      submitError.value = null
      submitting.value = false
    }

    const loadPurchaseOrder = async () => {
      loading.value = true
      loadError.value = null
      purchaseOrder.value = null
      try {
        purchaseOrder.value = await api.getPurchaseOrderByBacklogItem(props.backlogItem.id)
      } catch (err) {
        loadError.value = err.response?.data?.detail || 'Failed to load purchase order'
        console.error('Purchase order load error:', err)
      } finally {
        loading.value = false
      }
    }

    // Reset/load every time the modal opens
    watch(
      () => props.isOpen,
      (open) => {
        if (!open || !props.backlogItem) return
        if (props.mode === 'view') loadPurchaseOrder()
        else resetForm()
      },
      { immediate: true }
    )

    const submit = async () => {
      if (submitting.value) return
      submitting.value = true
      submitError.value = null
      try {
        const created = await api.createPurchaseOrder({
          backlog_item_id: props.backlogItem.id,
          supplier_name: form.supplier_name,
          quantity: form.quantity,
          unit_cost: form.unit_cost,
          expected_delivery_date: form.expected_delivery_date,
          notes: form.notes || null
        })
        emit('po-created', created)
      } catch (err) {
        const detail = err.response?.data?.detail
        submitError.value = typeof detail === 'string' ? detail : 'Failed to create purchase order'
        console.error('Purchase order create error:', err)
      } finally {
        submitting.value = false
      }
    }

    const close = () => emit('close')

    const formatDate = (value) => {
      if (!value) return 'N/A'
      const date = new Date(value)
      if (isNaN(date.getTime())) return 'N/A'
      return date.toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' })
    }

    const formatMoney = (value) => {
      const n = Number(value)
      if (!isFinite(n)) return 'N/A'
      return n.toLocaleString('en-US', { style: 'currency', currency: 'USD' })
    }

    const viewFields = computed(() => {
      const po = purchaseOrder.value
      if (!po) return []
      const total = po.total_cost ?? Number(po.quantity) * Number(po.unit_cost)
      return [
        { label: 'PO ID', value: po.id, mono: true },
        { label: 'Supplier', value: po.supplier_name },
        { label: 'Quantity', value: `${po.quantity} units` },
        { label: 'Unit Cost', value: formatMoney(po.unit_cost) },
        { label: 'Total', value: formatMoney(total) },
        { label: 'Expected Delivery', value: formatDate(po.expected_delivery_date) },
        { label: 'Status', value: po.status || 'N/A' },
        { label: 'Created', value: formatDate(po.created_at || po.created_date) },
        { label: 'Notes', value: po.notes || 'None' }
      ]
    })

    return {
      form,
      submitting,
      submitError,
      loading,
      loadError,
      purchaseOrder,
      shortage,
      viewFields,
      submit,
      close,
      translateProductName
    }
  }
}
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: var(--color-overlay);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  padding: var(--space-4);
}

.modal-container {
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-md);
  max-width: 600px;
  width: 100%;
  max-height: 90vh;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--space-6);
  border-bottom: 1px solid var(--color-border);
}

.modal-title {
  font-size: var(--text-xl);
  font-weight: 600;
  color: var(--color-text);
  letter-spacing: -0.025em;
}

.close-button {
  background: none;
  border: none;
  color: var(--color-text-muted);
  cursor: pointer;
  padding: var(--space-2);
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--radius-sm);
  transition: all 0.15s ease;
}

.close-button:hover {
  background: var(--color-hover);
  color: var(--color-text);
}

.modal-body {
  flex: 1;
  overflow-y: auto;
  padding: var(--space-8);
}

.item-header {
  padding-bottom: var(--space-5);
  border-bottom: 1px solid var(--color-border);
  margin-bottom: var(--space-6);
}

.item-name {
  font-size: var(--text-2xl);
  font-weight: 600;
  color: var(--color-text);
  margin: 0 0 var(--space-2) 0;
}

.item-sku {
  font-size: var(--text-base);
  color: var(--color-text-muted);
  font-family: 'Monaco', 'Courier New', monospace;
}

.item-shortage {
  margin-top: var(--space-2);
  font-size: var(--text-base);
  color: var(--color-danger);
  font-weight: 500;
}

.po-form {
  display: flex;
  flex-direction: column;
  gap: var(--space-5);
}

.form-row {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: var(--space-4);
}

.form-field {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.form-input {
  padding: var(--space-3);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  font-size: var(--text-base);
  font-family: inherit;
  color: var(--color-text);
  background: var(--color-surface);
}

.form-input:focus {
  outline: none;
  border-color: var(--color-primary);
}

textarea.form-input {
  resize: vertical;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: var(--space-6);
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.info-label {
  font-size: var(--text-sm);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--color-text-muted);
}

.info-value {
  font-size: var(--text-base);
  color: var(--color-text);
  font-weight: 500;
  overflow-wrap: anywhere;
}

.info-value.mono {
  font-family: 'Monaco', 'Courier New', monospace;
  color: var(--color-primary);
}

.state-text {
  color: var(--color-text-muted);
  font-size: var(--text-base);
}

.error-text {
  color: var(--color-danger-strong);
  background: var(--color-danger-soft);
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-md);
  font-size: var(--text-base);
}

.modal-footer {
  padding: var(--space-6);
  border-top: 1px solid var(--color-border);
  display: flex;
  justify-content: flex-end;
  gap: var(--space-3);
}

.btn-secondary,
.btn-primary {
  padding: var(--space-3) var(--space-5);
  border-radius: var(--radius-md);
  font-weight: 500;
  font-size: var(--text-base);
  cursor: pointer;
  transition: all 0.15s ease;
  font-family: inherit;
}

.btn-secondary {
  background: var(--color-hover);
  border: 1px solid var(--color-border);
  color: var(--color-text);
}

.btn-secondary:hover {
  background: var(--color-border);
}

.btn-primary {
  background: var(--color-text);
  border: 1px solid var(--color-text);
  color: #fff;
}

.btn-primary:hover:not(:disabled) {
  opacity: 0.9;
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* Modal transition animations */
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s ease;
}

.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}

.modal-enter-active .modal-container,
.modal-leave-active .modal-container {
  transition: transform 0.2s ease;
}

.modal-enter-from .modal-container,
.modal-leave-to .modal-container {
  transform: scale(0.95);
}
</style>
