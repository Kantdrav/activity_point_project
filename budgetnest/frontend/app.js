const { createApp } = Vue;

createApp({
  data() {
    return {
      apiBase: 'http://127.0.0.1:5000/api',
      auth: { name: '', email: '', password: '' },
      transaction: { title: '', category: '', amount: 0, kind: 'Expense', transaction_date: '' },
      budget: { category: '', limit_amount: 0, month: '' },
      transactions: [],
      budgets: [],
      me: {},
      token: localStorage.getItem('budgetnest_token') || '',
      message: 'Ready',
      messageType: 'muted',
      editTransactionId: null,
      editBudgetId: null,
    };
  },
  computed: {
    isAuthed() { return Boolean(this.token); },
    totalIncome() { return this.transactions.filter((item) => item.kind === 'Income').reduce((sum, item) => sum + Number(item.amount), 0).toFixed(2); },
    totalExpense() { return this.transactions.filter((item) => item.kind === 'Expense').reduce((sum, item) => sum + Number(item.amount), 0).toFixed(2); },
    netBalance() { return (Number(this.totalIncome) - Number(this.totalExpense)).toFixed(2); },
  },
  mounted() { if (this.token) this.bootstrap(); },
  methods: {
    headers() { return { Authorization: `Bearer ${this.token}` }; },
    setMessage(message, type = 'muted') { this.message = message; this.messageType = type; },
    async register() {
      try {
        const { data } = await axios.post(`${this.apiBase}/auth/register`, this.auth);
        this.storeAuth(data);
        this.setMessage('Account created', 'success');
      } catch (error) { this.setMessage(error.response?.data?.message || 'Registration failed', 'error'); }
    },
    async login() {
      try {
        const { data } = await axios.post(`${this.apiBase}/auth/login`, { email: this.auth.email, password: this.auth.password });
        this.storeAuth(data);
        this.setMessage('Logged in', 'success');
      } catch (error) { this.setMessage(error.response?.data?.message || 'Login failed', 'error'); }
    },
    storeAuth(data) {
      this.token = data.access_token;
      localStorage.setItem('budgetnest_token', this.token);
      this.me = data.user;
      this.bootstrap();
    },
    async bootstrap() { await Promise.all([this.loadMe(), this.loadTransactions(), this.loadBudgets()]); },
    async loadMe() { const { data } = await axios.get(`${this.apiBase}/me`, { headers: this.headers() }); this.me = data.user; },
    async loadTransactions() { const { data } = await axios.get(`${this.apiBase}/transactions`, { headers: this.headers() }); this.transactions = data.transactions; },
    async loadBudgets() { const { data } = await axios.get(`${this.apiBase}/budgets`, { headers: this.headers() }); this.budgets = data.budgets; },
    async saveTransaction() {
      try {
        if (this.editTransactionId) {
          await axios.put(`${this.apiBase}/transactions/${this.editTransactionId}`, this.transaction, { headers: this.headers() });
          this.setMessage('Transaction updated', 'success');
        } else {
          await axios.post(`${this.apiBase}/transactions`, this.transaction, { headers: this.headers() });
          this.setMessage('Transaction saved', 'success');
        }
        this.transaction = { title: '', category: '', amount: 0, kind: 'Expense', transaction_date: '' };
        this.editTransactionId = null;
        await this.loadTransactions();
      } catch (error) { this.setMessage(error.response?.data?.message || 'Could not save transaction', 'error'); }
    },
    editTransaction(item) { this.editTransactionId = item.id; this.transaction = { ...item }; },
    async deleteTransaction(id) { await axios.delete(`${this.apiBase}/transactions/${id}`, { headers: this.headers() }); await this.loadTransactions(); },
    async saveBudget() {
      try {
        if (this.editBudgetId) {
          await axios.put(`${this.apiBase}/budgets/${this.editBudgetId}`, this.budget, { headers: this.headers() });
          this.setMessage('Budget updated', 'success');
        } else {
          await axios.post(`${this.apiBase}/budgets`, this.budget, { headers: this.headers() });
          this.setMessage('Budget saved', 'success');
        }
        this.budget = { category: '', limit_amount: 0, month: '' };
        this.editBudgetId = null;
        await this.loadBudgets();
      } catch (error) { this.setMessage(error.response?.data?.message || 'Could not save budget', 'error'); }
    },
    editBudget(item) { this.editBudgetId = item.id; this.budget = { ...item }; },
    async deleteBudget(id) { await axios.delete(`${this.apiBase}/budgets/${id}`, { headers: this.headers() }); await this.loadBudgets(); },
    logout() { this.token = ''; this.me = {}; this.transactions = []; this.budgets = []; localStorage.removeItem('budgetnest_token'); },
  },
}).mount('#app');
