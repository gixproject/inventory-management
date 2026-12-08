<template>
  <div class="reports">
    <div class="page-header">
      <h2>{{ t('reports.title') }}</h2>
      <p>{{ t('reports.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('reports.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else-if="orders.length === 0" class="loading">{{ t('reports.noData') }}</div>
    <div v-else>
      <!-- Quarterly Performance -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('reports.quarterlyTitle') }}</h3>
        </div>
        <div class="table-container">
          <table class="reports-table">
            <thead>
              <tr>
                <th>{{ t('reports.table.quarter') }}</th>
                <th>{{ t('reports.table.totalOrders') }}</th>
                <th>{{ t('reports.table.totalRevenue') }}</th>
                <th>{{ t('reports.table.avgOrderValue') }}</th>
                <th>{{ t('reports.table.fulfillmentRate') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="q in quarterlyData" :key="q.key">
                <td><strong>{{ formatQuarter(q) }}</strong></td>
                <td>{{ q.total_orders }}</td>
                <td>{{ formatCurrency(q.total_revenue, currentCurrency) }}</td>
                <td>{{ formatCurrencyWithDecimals(q.avg_order_value, currentCurrency, 2) }}</td>
                <td>
                  <span :class="getFulfillmentClass(q.fulfillment_rate)">
                    {{ q.fulfillment_rate }}%
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Monthly Trends Chart -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('reports.monthlyTrendTitle') }}</h3>
        </div>
        <div class="chart-container">
          <div class="bar-chart">
            <div v-for="month in monthlyRows" :key="month.month" class="bar-wrapper">
              <div class="bar-container">
                <div
                  class="bar"
                  :style="{ height: month.barHeight + 'px' }"
                  :title="formatCurrency(month.revenue, currentCurrency)"
                ></div>
              </div>
              <div class="bar-label">{{ formatMonth(month) }}</div>
            </div>
          </div>
        </div>
      </div>

      <!-- Month-over-Month Comparison -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('reports.momTitle') }}</h3>
        </div>
        <div class="table-container">
          <table class="reports-table">
            <thead>
              <tr>
                <th>{{ t('reports.table.month') }}</th>
                <th>{{ t('reports.table.orders') }}</th>
                <th>{{ t('reports.table.revenue') }}</th>
                <th>{{ t('reports.table.change') }}</th>
                <th>{{ t('reports.table.growthRate') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="month in monthlyRows" :key="month.month">
                <td><strong>{{ formatMonth(month) }}</strong></td>
                <td>{{ month.order_count }}</td>
                <td>{{ formatCurrency(month.revenue, currentCurrency) }}</td>
                <td>
                  <span v-if="month.change !== null" :class="getChangeClass(month.change)">
                    {{ formatChange(month.change) }}
                  </span>
                  <span v-else>-</span>
                </td>
                <td>
                  <span v-if="month.change !== null" :class="getChangeClass(month.change)">
                    {{ formatGrowthRate(month.growthRate) }}
                  </span>
                  <span v-else>-</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Summary Stats -->
      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-label">{{ t('reports.stats.totalRevenue') }}</div>
          <div class="stat-value">{{ formatCurrency(totalRevenue, currentCurrency) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('reports.stats.avgMonthlyRevenue') }}</div>
          <div class="stat-value">{{ formatCurrency(avgMonthlyRevenue, currentCurrency) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('reports.stats.totalOrders') }}</div>
          <div class="stat-value">{{ totalOrders.toLocaleString() }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('reports.stats.bestQuarter') }}</div>
          <div class="stat-value">{{ bestQuarter ? formatQuarter(bestQuarter) : '-' }}</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted } from 'vue'
import { api } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

// Max bar height in px; must match .bar-container height below
const MAX_BAR_HEIGHT = 200
const MONTH_KEYS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']

export default {
  name: 'Reports',
  setup() {
    // Composables are called once at the top of setup(), never inside handlers
    const { t, currentCurrency } = useI18n()
    const {
      selectedPeriod,
      selectedLocation,
      selectedCategory,
      selectedStatus,
      getCurrentFilters
    } = useFilters()

    const loading = ref(true)
    const error = ref(null)
    // Raw data: filtered orders. All report figures are derived from this in computeds.
    const orders = ref([])

    // Incremented per request so a slow, stale response cannot overwrite newer data
    // when filters change quickly.
    let requestId = 0

    // The /api/reports/* endpoints accept no filter params, so reports are built
    // client-side from /api/orders, which honours all four global filters.
    const loadData = async () => {
      const current = ++requestId
      loading.value = true
      error.value = null
      try {
        const data = await api.getOrders(getCurrentFilters())
        if (current !== requestId) return
        orders.value = Array.isArray(data) ? data : []
      } catch (err) {
        if (current !== requestId) return
        console.error('Failed to load reports:', err)
        error.value = t('reports.loadError')
      } finally {
        if (current === requestId) loading.value = false
      }
    }

    // Orders with a valid order_date, annotated with year/month.
    // Invalid dates are skipped instead of producing NaN buckets.
    const datedOrders = computed(() => {
      const result = []
      for (const order of orders.value) {
        const date = new Date(order.order_date)
        if (isNaN(date.getTime())) continue
        result.push({
          order,
          year: date.getFullYear(),
          monthIndex: date.getMonth()
        })
      }
      return result
    })

    const quarterlyData = computed(() => {
      const buckets = {}
      for (const { order, year, monthIndex } of datedOrders.value) {
        const quarter = Math.floor(monthIndex / 3) + 1
        const key = `${year}-Q${quarter}`
        if (!buckets[key]) {
          buckets[key] = { key, year, quarter, total_orders: 0, total_revenue: 0, delivered_orders: 0 }
        }
        const b = buckets[key]
        b.total_orders += 1
        b.total_revenue += Number(order.total_value) || 0
        if (order.status === 'Delivered') b.delivered_orders += 1
      }
      return Object.values(buckets)
        .sort((a, b) => a.key.localeCompare(b.key))
        .map(b => ({
          ...b,
          avg_order_value: b.total_orders ? b.total_revenue / b.total_orders : 0,
          fulfillment_rate: b.total_orders
            ? Math.round((b.delivered_orders / b.total_orders) * 1000) / 10
            : 0
        }))
    })

    const monthlyData = computed(() => {
      const buckets = {}
      for (const { order, year, monthIndex } of datedOrders.value) {
        // Zero-padded YYYY-MM key sorts chronologically as a string
        const key = `${year}-${String(monthIndex + 1).padStart(2, '0')}`
        if (!buckets[key]) {
          buckets[key] = { month: key, year, monthIndex, order_count: 0, revenue: 0 }
        }
        buckets[key].order_count += 1
        buckets[key].revenue += Number(order.total_value) || 0
      }
      return Object.values(buckets).sort((a, b) => a.month.localeCompare(b.month))
    })

    const maxMonthlyRevenue = computed(() =>
      monthlyData.value.reduce((max, m) => Math.max(max, m.revenue), 0)
    )

    // Precompute change vs previous month and bar height so the template
    // does no index lookups or per-render loops.
    const monthlyRows = computed(() => {
      const max = maxMonthlyRevenue.value
      return monthlyData.value.map((m, i, arr) => {
        const prev = i > 0 ? arr[i - 1].revenue : null
        return {
          ...m,
          barHeight: max > 0 ? (m.revenue / max) * MAX_BAR_HEIGHT : 0,
          change: prev === null ? null : m.revenue - prev,
          // null growth rate = previous month had zero revenue (division undefined)
          growthRate: prev === null || prev === 0 ? null : ((m.revenue - prev) / prev) * 100
        }
      })
    })

    const totalRevenue = computed(() =>
      monthlyData.value.reduce((sum, m) => sum + m.revenue, 0)
    )
    const totalOrders = computed(() =>
      monthlyData.value.reduce((sum, m) => sum + m.order_count, 0)
    )
    const avgMonthlyRevenue = computed(() =>
      monthlyData.value.length ? totalRevenue.value / monthlyData.value.length : 0
    )
    const bestQuarter = computed(() => {
      let best = null
      for (const q of quarterlyData.value) {
        if (!best || q.total_revenue > best.total_revenue) best = q
      }
      return best
    })

    const formatQuarter = (q) => t('reports.quarterLabel', { quarter: q.quarter, year: q.year })

    // Month/year order differs per locale ("Jan 2025" vs "2025年1月"), so the
    // ordering lives in the locale template rather than here.
    const formatMonth = (m) => t('reports.monthLabel', {
      month: t(`months.${MONTH_KEYS[m.monthIndex]}`),
      year: m.year
    })

    const formatChange = (change) => {
      if (change > 0) return '+' + formatCurrency(change, currentCurrency.value)
      if (change < 0) return '-' + formatCurrency(Math.abs(change), currentCurrency.value)
      return formatCurrency(0, currentCurrency.value)
    }

    const formatGrowthRate = (rate) => {
      if (rate === null) return t('reports.notApplicable')
      return (rate > 0 ? '+' : '') + rate.toFixed(1) + '%'
    }

    const getChangeClass = (change) => {
      if (change > 0) return 'positive-change'
      if (change < 0) return 'negative-change'
      return ''
    }

    const getFulfillmentClass = (rate) => {
      if (rate >= 90) return 'badge success'
      if (rate >= 75) return 'badge warning'
      return 'badge danger'
    }

    // Reload whenever any global filter changes. The watcher is created in setup()
    // so Vue stops it automatically on unmount (no leak).
    watch([selectedPeriod, selectedLocation, selectedCategory, selectedStatus], loadData)

    onMounted(loadData)

    return {
      t,
      currentCurrency,
      loading,
      error,
      orders,
      quarterlyData,
      monthlyRows,
      totalRevenue,
      avgMonthlyRevenue,
      totalOrders,
      bestQuarter,
      formatCurrency,
      formatCurrencyWithDecimals,
      formatQuarter,
      formatMonth,
      formatChange,
      formatGrowthRate,
      getChangeClass,
      getFulfillmentClass
    }
  }
}
</script>

<style scoped>
.reports {
  padding: 0;
}

.card {
  background: var(--color-surface);
  border-radius: 12px;
  padding: 1.5rem;
  margin-bottom: 1.5rem;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.card-header {
  margin-bottom: 1.5rem;
}

.card-title {
  font-size: 1.25rem;
  font-weight: 600;
  color: var(--color-text);
  margin: 0;
}

.reports-table {
  width: 100%;
  border-collapse: collapse;
}

.reports-table th {
  background: var(--color-bg);
  padding: 0.75rem;
  text-align: left;
  font-weight: 600;
  color: var(--color-muted);
  border-bottom: 2px solid var(--color-border);
}

.reports-table td {
  padding: 0.75rem;
  border-bottom: 1px solid var(--color-border);
}

.reports-table tr:hover {
  background: var(--color-bg);
}

.chart-container {
  padding: 2rem 1rem;
  min-height: 300px;
}

.bar-chart {
  display: flex;
  align-items: flex-end;
  justify-content: space-around;
  height: 250px;
  gap: 0.5rem;
}

.bar-wrapper {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1;
  max-width: 80px;
}

.bar-container {
  height: 200px;
  display: flex;
  align-items: flex-end;
  width: 100%;
}

.bar {
  width: 100%;
  background: linear-gradient(to top, var(--color-accent-bright), #60a5fa);
  border-radius: 4px 4px 0 0;
  transition: all 0.3s;
  cursor: pointer;
}

.bar:hover {
  background: linear-gradient(to top, var(--color-accent), var(--color-accent-bright));
}

/* #60a5fa has no token; swap the light-blue gradient top for the pale accent in dark mode */
[data-theme="dark"] .bar {
  background: linear-gradient(to top, var(--color-accent-bright), var(--color-accent-strong));
}

[data-theme="dark"] .bar:hover {
  background: var(--color-accent);
}

.bar-label {
  margin-top: 0.5rem;
  font-size: 0.75rem;
  color: var(--color-muted);
  text-align: center;
  transform: rotate(-45deg);
  white-space: nowrap;
  margin-top: 1.5rem;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 1rem;
  margin-top: 1.5rem;
}

.stat-card {
  background: var(--color-surface);
  border-radius: 12px;
  padding: 1.5rem;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  border-left: 4px solid var(--color-accent-bright);
}

.stat-label {
  font-size: 0.875rem;
  color: var(--color-muted);
  margin-bottom: 0.5rem;
}

.stat-value {
  font-size: 1.875rem;
  font-weight: 700;
  color: var(--color-text);
}

.badge {
  padding: 0.25rem 0.75rem;
  border-radius: 9999px;
  font-size: 0.875rem;
  font-weight: 500;
}

.badge.success {
  background: #dcfce7;
  color: #166534;
}

.badge.warning {
  background: #fef3c7;
  color: #92400e;
}

.badge.danger {
  background: #fee2e2;
  color: #991b1b;
}

.positive-change {
  color: #16a34a;
  font-weight: 600;
}

.negative-change {
  color: #dc2626;
  font-weight: 600;
}

.loading {
  text-align: center;
  padding: 3rem;
  color: var(--color-muted);
}

.error {
  background: #fee2e2;
  color: #991b1b;
  padding: 1rem;
  border-radius: 8px;
  margin: 1rem 0;
}
</style>
