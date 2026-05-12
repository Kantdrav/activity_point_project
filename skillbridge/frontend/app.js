const { createApp } = Vue;

createApp({
  data() {
    return {
      apiBase: 'http://127.0.0.1:5000/api',
      auth: { name: '', email: '', password: '' },
      form: { company: '', role: '', status: 'Applied', deadline: '', notes: '' },
      applications: [],
      me: {},
      token: localStorage.getItem('skillbridge_token') || '',
      message: 'Ready',
      messageType: 'muted',
      editId: null,
    };
  },
  computed: {
    isAuthed() {
      return Boolean(this.token);
    },
  },
  mounted() {
    if (this.token) {
      this.bootstrap();
    }
  },
  methods: {
    headers() {
      return { Authorization: `Bearer ${this.token}` };
    },
    setMessage(message, type = 'muted') {
      this.message = message;
      this.messageType = type;
    },
    async register() {
      try {
        const { data } = await axios.post(`${this.apiBase}/auth/register`, this.auth);
        this.storeAuth(data);
        this.setMessage('Account created', 'success');
      } catch (error) {
        this.setMessage(error.response?.data?.message || 'Registration failed', 'error');
      }
    },
    async login() {
      try {
        const { data } = await axios.post(`${this.apiBase}/auth/login`, {
          email: this.auth.email,
          password: this.auth.password,
        });
        this.storeAuth(data);
        this.setMessage('Logged in', 'success');
      } catch (error) {
        this.setMessage(error.response?.data?.message || 'Login failed', 'error');
      }
    },
    storeAuth(data) {
      this.token = data.access_token;
      localStorage.setItem('skillbridge_token', this.token);
      this.me = data.user;
      this.loadApplications();
    },
    async bootstrap() {
      await this.loadMe();
      await this.loadApplications();
    },
    async loadMe() {
      const { data } = await axios.get(`${this.apiBase}/me`, { headers: this.headers() });
      this.me = data.user;
    },
    async loadApplications() {
      const { data } = await axios.get(`${this.apiBase}/applications`, { headers: this.headers() });
      this.applications = data.applications;
    },
    async saveApplication() {
      const payload = { ...this.form };
      try {
        if (this.editId) {
          await axios.put(`${this.apiBase}/applications/${this.editId}`, payload, { headers: this.headers() });
          this.setMessage('Application updated', 'success');
        } else {
          await axios.post(`${this.apiBase}/applications`, payload, { headers: this.headers() });
          this.setMessage('Application added', 'success');
        }
        this.resetForm();
        await this.loadApplications();
      } catch (error) {
        this.setMessage(error.response?.data?.message || 'Could not save application', 'error');
      }
    },
    startEdit(item) {
      this.editId = item.id;
      this.form = { ...item };
    },
    async removeApplication(id) {
      await axios.delete(`${this.apiBase}/applications/${id}`, { headers: this.headers() });
      await this.loadApplications();
    },
    resetForm() {
      this.editId = null;
      this.form = { company: '', role: '', status: 'Applied', deadline: '', notes: '' };
    },
    logout() {
      this.token = '';
      this.me = {};
      this.applications = [];
      localStorage.removeItem('skillbridge_token');
      this.setMessage('Logged out', 'muted');
    },
    statusCount(status) {
      return this.applications.filter((item) => item.status === status).length;
    },
  },
}).mount('#app');
