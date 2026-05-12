const { createApp } = Vue;

createApp({
  data() {
    return {
      apiBase: 'http://127.0.0.1:5000/api',
      auth: { name: '', email: '', password: '', role: 'member' },
      eventForm: { title: '', category: '', venue: '', starts_at: '', description: '' },
      registrationForm: { event_id: '' },
      events: [],
      registrations: [],
      me: {},
      token: localStorage.getItem('civicconnect_token') || '',
      message: 'Ready',
      messageType: 'muted',
      editEventId: null,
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
    storeAuth(data) { this.token = data.access_token; localStorage.setItem('civicconnect_token', this.token); this.me = data.user; this.bootstrap(); },
    async bootstrap() { await Promise.all([this.loadMe(), this.loadEvents(), this.loadRegistrations()]); },
    async loadMe() { const { data } = await axios.get(`${this.apiBase}/me`, { headers: this.headers() }); this.me = data.user; },
    async loadEvents() { const { data } = await axios.get(`${this.apiBase}/events`, { headers: this.headers() }); this.events = data.events; },
    async loadRegistrations() { const { data } = await axios.get(`${this.apiBase}/registrations`, { headers: this.headers() }); this.registrations = data.registrations; },
    async saveEvent() {
      try {
        if (this.editEventId) {
          await axios.put(`${this.apiBase}/events/${this.editEventId}`, this.eventForm, { headers: this.headers() });
          this.setMessage('Event updated', 'success');
        } else {
          await axios.post(`${this.apiBase}/events`, this.eventForm, { headers: this.headers() });
          this.setMessage('Event created', 'success');
        }
        this.eventForm = { title: '', category: '', venue: '', starts_at: '', description: '' };
        this.editEventId = null;
        await this.loadEvents();
      } catch (error) { this.setMessage(error.response?.data?.message || 'Could not save event', 'error'); }
    },
    editEvent(item) { this.editEventId = item.id; this.eventForm = { ...item }; },
    async deleteEvent(id) { await axios.delete(`${this.apiBase}/events/${id}`, { headers: this.headers() }); await this.loadEvents(); },
    async registerEvent() {
      try { await axios.post(`${this.apiBase}/registrations`, { event_id: this.registrationForm.event_id }, { headers: this.headers() }); this.setMessage('Registered successfully', 'success'); await this.loadRegistrations(); }
      catch (error) { this.setMessage(error.response?.data?.message || 'Could not register', 'error'); }
    },
    async cancelRegistration(id) { await axios.delete(`${this.apiBase}/registrations/${id}`, { headers: this.headers() }); await this.loadRegistrations(); },
    logout() { this.token = ''; this.me = {}; this.events = []; this.registrations = []; localStorage.removeItem('civicconnect_token'); },
  },
}).mount('#app');
