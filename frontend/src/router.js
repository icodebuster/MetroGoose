import { createRouter, createWebHistory } from 'vue-router'
import { auth, load } from '@/stores/auth'

/**
 * Routes. Every page inside the shell is lazy-loaded.
 * meta.title is the document title and the top bar title; meta.nav names the sidebar item to light up (lib/nav.js).
 * To add a page: create src/pages/<area>/<Name>Page.vue, add a child route here, and add a sidebar item in lib/nav.js if it needs one.
 */
const page = (path, name, file, title, nav, extra = {}) => ({ path, name, component: file, meta: { title, nav, ...extra } })

const routes = [
  { path: '/login', name: 'login', component: () => import('@/pages/LoginPage.vue'), meta: { title: 'Sign in', public: true } },
  {
    path: '/',
    component: () => import('@/components/app/AppShell.vue'),
    children: [
      // Money
      page('', 'overview', () => import('@/pages/money/OverviewPage.vue'), 'Overview', 'overview'),
      page('income', 'income', () => import('@/pages/money/IncomePage.vue'), 'Income', 'income'),
      page('expenses', 'expenses', () => import('@/pages/money/ExpensesPage.vue'), 'Expenses', 'expenses'),
      page('expenses/categories/:id', 'expense-category', () => import('@/pages/money/ExpenseCategoryPage.vue'), 'Expense category', 'expenses'),
      page('merchants/:id', 'merchant', () => import('@/pages/money/MerchantPage.vue'), 'Merchant', 'expenses'),
      page('transactions', 'transactions', () => import('@/pages/money/TransactionsPage.vue'), 'Transactions', 'transactions'),
      page('accounts', 'accounts', () => import('@/pages/money/AccountsPage.vue'), 'Accounts', 'accounts'),
      // Planning
      page('run-rate', 'run-rate', () => import('@/pages/planning/RunRatePage.vue'), 'Run-rate', 'run-rate'),
      page('bills', 'bills', () => import('@/pages/planning/BillsPage.vue'), 'Bills and projections', 'bills'),
      page('estimator', 'estimator', () => import('@/pages/planning/EstimatorPage.vue'), 'Cost estimator', 'estimator'),
      page('savings', 'savings', () => import('@/pages/planning/SavingsPage.vue'), 'Savings and one-time costs', 'savings'),
      // Coles spending
      page('spending', 'spending-overview', () => import('@/pages/spending/SpendingOverviewPage.vue'), 'Coles spending', 'spending-overview'),
      page('spending/invoices', 'spending-invoices', () => import('@/pages/spending/InvoicesPage.vue'), 'Invoices', 'spending-invoices'),
      page('spending/invoices/:id', 'spending-invoice', () => import('@/pages/spending/InvoiceDetailPage.vue'), 'Invoice', 'spending-invoices'),
      page('spending/products', 'spending-products', () => import('@/pages/spending/ProductsPage.vue'), 'Products', 'spending-products'),
      page('spending/categories', 'spending-categories', () => import('@/pages/spending/SpendingCategoriesPage.vue'), 'Categories', 'spending-categories'),
      // Data
      page('import', 'import', () => import('@/pages/data/ImportPage.vue'), 'Import', 'import'),
      page('review', 'review', () => import('@/pages/data/ReviewPage.vue'), 'Review', 'review'),
      // Settings
      { path: 'settings', redirect: '/settings/categories' },
      page('settings/categories', 'settings-categories', () => import('@/pages/settings/CategoriesPage.vue'), 'Categories and rules', 'settings-categories'),
      page('settings/household', 'settings-household', () => import('@/pages/settings/HouseholdPage.vue'), 'Household', 'settings-household'),
      page(':pathMatch(.*)*', 'not-found', () => import('@/pages/NotFoundPage.vue'), 'Page not found', null),
    ],
  },
]

export const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: (to, from, saved) => saved || (to.path === from.path ? undefined : { top: 0 }),
})

/** Only same-site paths are followed after sign-in. */
export const safeNext = (next) => (typeof next === 'string' && next.startsWith('/') && !next.startsWith('//') && !next.startsWith('/login') ? next : '/')

// Every route except sign-in needs a user. The first navigation waits for the session check.
router.beforeEach(async (to) => {
  if (!auth.ready) await load()
  if (to.meta.public) return auth.user && to.name === 'login' ? safeNext(to.query.next) : true
  if (!auth.user) return { name: 'login', query: to.fullPath && to.fullPath !== '/' ? { next: to.fullPath } : {} }
  return true
})

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} - MetroGoose` : 'MetroGoose'
})
