<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <!-- Success Confirmation -->
      <div v-if="successMessage" class="success-confirmation">
        <h3>{{ t('restocking.success') }}</h3>
        <p>{{ successMessage }}</p>
        <router-link to="/orders" class="view-orders-link">{{ t('restocking.viewOrders') }}</router-link>
      </div>

      <!-- Budget Slider -->
      <div class="card budget-card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.budgetLabel') }}</h3>
        </div>
        <div class="budget-controls">
          <div class="budget-display">
            {{ formatCurrency(budget, currentCurrency) }}
          </div>
          <input
            type="range"
            v-model.number="budget"
            :min="0"
            :max="sliderMax"
            :step="100"
            class="budget-slider"
            @input="onBudgetChange"
          />
          <div class="budget-range-labels">
            <span>{{ formatCurrency(0, currentCurrency) }}</span>
            <span>{{ formatCurrency(sliderMax, currentCurrency) }}</span>
          </div>
        </div>
      </div>

      <!-- Stats -->
      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.stats.budget') }}</div>
          <div class="stat-value">{{ formatCurrency(recommendations.budget || 0, currentCurrency) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.stats.totalCost') }}</div>
          <div class="stat-value">{{ formatCurrency(recommendations.total_cost || 0, currentCurrency) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.stats.remaining') }}</div>
          <div class="stat-value">{{ formatCurrency(recommendations.remaining || 0, currentCurrency) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.stats.items') }}</div>
          <div class="stat-value">{{ recommendations.items ? recommendations.items.length : 0 }}</div>
        </div>
      </div>

      <!-- Recommendations Table -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendations') }}</h3>
          <button
            class="place-order-btn"
            @click="placeOrder"
            :disabled="!hasItems || submitting"
          >
            {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="!hasItems" class="empty-state">
          {{ successMessage ? t('restocking.orderPlacedHint') : t('restocking.noItems') }}
        </div>

        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.name') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineTotal') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in recommendations.items" :key="item.sku">
                <td><strong>{{ item.sku }}</strong></td>
                <td>{{ item.name }}</td>
                <td>{{ item.quantity }}</td>
                <td>{{ formatCurrencyWithDecimals(item.unit_cost, currentCurrency, 2) }}</td>
                <td><strong>{{ formatCurrencyWithDecimals(item.line_total, currentCurrency, 2) }}</strong></td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- Order Error -->
        <div v-if="orderError" class="error order-error">
          <strong>{{ t('restocking.errorTitle') }}:</strong> {{ orderError }}
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, currentLocale } = useI18n()

    const loading = ref(true)
    const error = ref(null)
    const recommendations = ref({})
    const budget = ref(1000)
    const sliderMax = ref(1000)
    const submitting = ref(false)
    const orderError = ref(null)
    const successMessage = ref(null)

    // Track request ID to ignore stale responses
    let requestId = 0
    let debounceTimer = null

    const hasItems = computed(() => {
      return recommendations.value.items && recommendations.value.items.length > 0
    })

    const loadRecommendations = async (budgetValue) => {
      // Increment request ID for this fetch
      const currentRequestId = ++requestId

      try {
        const data = await api.getRestockRecommendations(budgetValue)

        // Ignore stale responses
        if (currentRequestId !== requestId) {
          return
        }

        recommendations.value = data

        // Set slider max on first load
        if (data.max_budget && sliderMax.value < data.max_budget) {
          sliderMax.value = Math.ceil(data.max_budget / 100) * 100
        }
      } catch (err) {
        // Only show error if this is the latest request
        if (currentRequestId === requestId) {
          error.value = 'Failed to load recommendations: ' + err.message
        }
      } finally {
        // Only stop loading if this is the latest request
        if (currentRequestId === requestId) {
          loading.value = false
        }
      }
    }

    // Debounced budget change handler
    const onBudgetChange = () => {
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(() => {
        loadRecommendations(budget.value)
      }, 250)
    }

    const placeOrder = async () => {
      if (!hasItems.value || submitting.value) return

      submitting.value = true
      orderError.value = null
      successMessage.value = null

      try {
        const payload = {
          budget: recommendations.value.budget,
          items: recommendations.value.items.map(item => ({
            sku: item.sku,
            quantity: item.quantity
          }))
        }

        const result = await api.placeRestockOrder(payload)

        // Format expected delivery date
        const deliveryDate = new Date(result.expected_delivery)
        let formattedDate = result.expected_delivery

        // Validate date before formatting
        if (!isNaN(deliveryDate.getTime())) {
          const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
          formattedDate = deliveryDate.toLocaleDateString(locale, {
            year: 'numeric',
            month: 'short',
            day: 'numeric'
          })
        }

        successMessage.value = t('restocking.successMessage', {
          orderNumber: result.order_number,
          date: formattedDate
        })

        // Clear recommendations after a successful order so the same order cannot be submitted twice;
        // moving the slider fetches a fresh set.
        recommendations.value = { items: [], total_cost: 0, remaining: budget.value, budget: budget.value }
      } catch (err) {
        // Extract error detail from response
        if (err.response && err.response.data && err.response.data.detail) {
          orderError.value = err.response.data.detail
        } else {
          orderError.value = err.message || 'Failed to place order'
        }
      } finally {
        submitting.value = false
      }
    }

    onMounted(() => {
      loadRecommendations(budget.value)
    })

    return {
      t,
      currentCurrency,
      formatCurrency,
      formatCurrencyWithDecimals,
      loading,
      error,
      recommendations,
      budget,
      sliderMax,
      hasItems,
      submitting,
      orderError,
      successMessage,
      onBudgetChange,
      placeOrder
    }
  }
}
</script>

<style scoped>
.budget-card {
  margin-bottom: 1.5rem;
}

.budget-controls {
  padding: 1rem 0;
}

.budget-display {
  font-size: 2rem;
  font-weight: 700;
  color: var(--color-text);
  text-align: center;
  margin-bottom: 1.5rem;
}

.budget-slider {
  width: 100%;
  height: 8px;
  border-radius: 4px;
  background: var(--color-border);
  outline: none;
  -webkit-appearance: none;
  appearance: none;
  cursor: pointer;
}

.budget-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: var(--color-accent);
  cursor: pointer;
  transition: background 0.2s;
}

.budget-slider::-webkit-slider-thumb:hover {
  background: var(--color-accent-strong);
}

.budget-slider::-moz-range-thumb {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: var(--color-accent);
  cursor: pointer;
  border: none;
  transition: background 0.2s;
}

.budget-slider::-moz-range-thumb:hover {
  background: var(--color-accent-strong);
}

.budget-range-labels {
  display: flex;
  justify-content: space-between;
  margin-top: 0.5rem;
  font-size: 0.875rem;
  color: var(--color-muted);
}

.place-order-btn {
  background: var(--color-accent);
  color: var(--color-on-accent);
  border: none;
  padding: 0.5rem 1.5rem;
  border-radius: 6px;
  font-size: 0.938rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
}

.place-order-btn:hover:not(:disabled) {
  background: var(--color-accent-strong);
}

.place-order-btn:disabled {
  background: var(--color-border-strong);
  cursor: not-allowed;
}

.empty-state {
  text-align: center;
  padding: 3rem;
  color: var(--color-muted);
  font-size: 0.938rem;
}

.order-error {
  margin-top: 1rem;
}

.success-confirmation {
  background: #d1fae5;
  border: 1px solid #059669;
  border-radius: 10px;
  padding: 1.5rem;
  margin-bottom: 1.5rem;
}

.success-confirmation h3 {
  color: #065f46;
  font-size: 1.25rem;
  font-weight: 700;
  margin-bottom: 0.5rem;
}

.success-confirmation p {
  color: #047857;
  margin-bottom: 1rem;
}

.view-orders-link {
  display: inline-block;
  background: #059669;
  color: white;
  padding: 0.5rem 1.5rem;
  border-radius: 6px;
  text-decoration: none;
  font-weight: 600;
  transition: background 0.2s;
}

.view-orders-link:hover {
  background: #047857;
}
</style>
