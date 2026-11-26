/**
 * Sidebar navigation, grouped. A route's meta.nav names the item to light up (detail pages point at their list).
 * `badge` names a live count shown beside the item (see COUNTS in components/app/AppSidebar.vue).
 */
export const NAV = [
  { key: 'money', heading: 'Money', items: [
    { key: 'overview', label: 'Overview', icon: 'home', to: '/' },
    { key: 'income', label: 'Income', icon: 'trending', to: '/income' },
    { key: 'expenses', label: 'Expenses', icon: 'pie', to: '/expenses' },
    { key: 'transactions', label: 'Transactions', icon: 'list', to: '/transactions' },
    { key: 'accounts', label: 'Accounts', icon: 'building', to: '/accounts' },
  ] },
  { key: 'planning', heading: 'Planning', items: [
    { key: 'run-rate', label: 'Run-rate', icon: 'gauge', to: '/run-rate' },
    { key: 'bills', label: 'Bills and projections', icon: 'calendar-check', to: '/bills' },
    { key: 'estimator', label: 'Cost estimator', icon: 'calculator', to: '/estimator' },
    { key: 'savings', label: 'Savings and one-time costs', icon: 'dollar', to: '/savings' },
  ] },
  { key: 'spending', heading: 'Coles spending', items: [
    { key: 'spending-overview', label: 'Overview', icon: 'bar-chart', to: '/spending' },
    { key: 'spending-invoices', label: 'Invoices', icon: 'quote', to: '/spending/invoices' },
    { key: 'spending-products', label: 'Products', icon: 'package', to: '/spending/products' },
    { key: 'spending-categories', label: 'Categories', icon: 'layers', to: '/spending/categories' },
  ] },
  { key: 'data', heading: 'Data', items: [
    { key: 'import', label: 'Import', icon: 'upload', to: '/import' },
    { key: 'review', label: 'Review', icon: 'list-checks', to: '/review', badge: 'review', hot: true },
  ] },
  { key: 'settings', heading: 'Settings', items: [
    { key: 'settings-categories', label: 'Categories and rules', icon: 'tag', to: '/settings/categories' },
    { key: 'settings-household', label: 'Household', icon: 'users', to: '/settings/household' },
  ] },
]

/** Group heading of a nav key ("Money"), for the top bar. */
export const navGroupOf = (key) => NAV.find((g) => g.items.some((i) => i.key === key))?.heading || ''

/** Settings secondary navigation, used by the kit's <SettingsLayout active="...">. */
export const SETTINGS_NAV = [
  { heading: 'Settings', items: [
    { key: 'settings-categories', label: 'Categories and rules', icon: 'tag', to: '/settings/categories' },
    { key: 'settings-household', label: 'Household', icon: 'users', to: '/settings/household' },
  ] },
]
