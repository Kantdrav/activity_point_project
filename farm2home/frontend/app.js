const { createApp } = Vue;

createApp({
  data() {
    return {
      apiBase: 'http://127.0.0.1:5000/api',
      auth: { name: '', email: '', password: '', role: 'buyer' },
      productForm: { name: '', category: '', price: 0, stock: 0, description: '' },
      orderForm: { product_id: '', quantity: 1 },
      products: [],
      orders: [],
      me: {},
      token: localStorage.getItem('farm2home_token') || '',
      message: 'Ready',
      messageType: 'muted',
      editProductId: null,
    };
  },
  computed: { isAuthed() { return Boolean(this.token); } },
  mounted() { if (this.token) this.bootstrap(); },
  methods: {
    headers() { return { Authorization: `Bearer ${this.token}` }; },
    setMessage(message, type = 'muted') { this.message = message; this.messageType = type; },
    async register() {
      try { const { data } = await axios.post(`${this.apiBase}/auth/register`, this.auth); this.storeAuth(data); this.setMessage('Account created', 'success'); }
      catch (error) { this.setMessage(error.response?.data?.message || 'Registration failed', 'error'); }
    },
    async login() {
      try { const { data } = await axios.post(`${this.apiBase}/auth/login`, { email: this.auth.email, password: this.auth.password }); this.storeAuth(data); this.setMessage('Logged in', 'success'); }
      catch (error) { this.setMessage(error.response?.data?.message || 'Login failed', 'error'); }
    },
    storeAuth(data) { this.token = data.access_token; localStorage.setItem('farm2home_token', this.token); this.me = data.user; this.bootstrap(); },
    async bootstrap() { await Promise.all([this.loadMe(), this.loadProducts(), this.loadOrders()]); },
    async loadMe() { const { data } = await axios.get(`${this.apiBase}/me`, { headers: this.headers() }); this.me = data.user; },
    async loadProducts() { const { data } = await axios.get(`${this.apiBase}/products`, { headers: this.headers() }); this.products = data.products; },
    async loadOrders() { const { data } = await axios.get(`${this.apiBase}/orders`, { headers: this.headers() }); this.orders = data.orders; },
    async saveProduct() {
      try {
        if (this.editProductId) {
          await axios.put(`${this.apiBase}/products/${this.editProductId}`, this.productForm, { headers: this.headers() });
          this.setMessage('Product updated', 'success');
        } else {
          await axios.post(`${this.apiBase}/products`, this.productForm, { headers: this.headers() });
          this.setMessage('Product created', 'success');
        }
        this.productForm = { name: '', category: '', price: 0, stock: 0, description: '' };
        this.editProductId = null;
        await this.loadProducts();
      } catch (error) { this.setMessage(error.response?.data?.message || 'Could not save product', 'error'); }
    },
    editProduct(item) { this.editProductId = item.id; this.productForm = { ...item }; },
    async deleteProduct(id) { await axios.delete(`${this.apiBase}/products/${id}`, { headers: this.headers() }); await this.loadProducts(); },
    async placeOrder() {
      try { await axios.post(`${this.apiBase}/orders`, this.orderForm, { headers: this.headers() }); this.setMessage('Order placed', 'success'); await Promise.all([this.loadOrders(), this.loadProducts()]); }
      catch (error) { this.setMessage(error.response?.data?.message || 'Could not place order', 'error'); }
    },
    logout() { this.token = ''; this.me = {}; this.products = []; this.orders = []; localStorage.removeItem('farm2home_token'); },
  },
}).mount('#app');
